"""
FastAPI application.

Endpoints:
    GET  /api/health                  version and status
    GET  /api/metrics                 categories and metric metadata
    GET  /api/references              available reference datasets with descriptions
    GET  /api/reference/{result_id}   reference distribution (histogram) of a result;
                                      query: dataset, gui_type (desktop or mobile)
    POST /api/evaluate                evaluate and return the full report (JSON)
    WS   /ws                          evaluate and stream preview and results

WebSocket protocol: the client sends one ``execute`` message (see
:class:`ExecuteRequest`). The server answers with ``preview``, an optional
``segments`` message, one ``result`` message per metric, and ``done``, or
with an ``error`` message, and then closes the connection.

Replaces the Tornado/MongoDB server of AIM 2. Metric execution runs in worker
threads, so one evaluation no longer blocks all other connections, and the
number of concurrent evaluations is bounded.
"""

import asyncio
import json
import logging
import threading
import time
import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal, cast
from urllib.parse import urlsplit

import pydantic
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, model_validator
from starlette.concurrency import run_in_threadpool

from uim import __version__, reference, registry
from uim.api import MetricResult, applicable, resolve_reference, run_metric
from uim.common import image_utils
from uim.common.constants import GUIType
from uim.config import Settings, get_settings
from uim.environment import environment
from uim.exceptions import (
    CaptureError,
    MissingDependencyError,
    UIMError,
    UnknownMetricError,
    ValidationError,
)

log = logging.getLogger(__name__)


# ----------------------------------------------------------------------------
# Messages
# ----------------------------------------------------------------------------


class ExecuteRequest(BaseModel):
    """Evaluation request (WebSocket message and POST /api/evaluate body)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    type: Literal["execute"] = "execute"
    input: Literal["url", "image"]
    url: str | None = None
    data: str | None = None
    filename: str | None = None
    metrics: dict[str, bool] | list[str]
    gui_type: Literal["desktop", "mobile"] = "desktop"
    reference: str | None = None

    @model_validator(mode="after")
    def _check(self) -> "ExecuteRequest":
        if self.input == "url":
            if not self.url:
                raise ValueError("URL input requires 'url'")
            if self.data is not None:
                raise ValueError("URL input must not include image data")
        else:
            if not self.data:
                raise ValueError("Image input requires 'data' (a data URL)")
            if self.data.startswith("data:") and not self.data.startswith(
                ("data:image/png;base64,", "data:image/jpeg;base64,", "data:image/webp;base64,")
            ):
                raise ValueError("Image data must be a PNG, JPEG, or WebP data URL")
        if not self.metric_ids:
            raise ValueError("Select at least one metric")
        for metric_id in self.metric_ids:
            try:
                registry.get_metric(metric_id)
            except UnknownMetricError as err:
                raise ValueError(str(err)) from None
        return self

    @property
    def metric_ids(self) -> list[str]:
        if isinstance(self.metrics, dict):
            return [k for k, v in self.metrics.items() if v]
        return list(self.metrics)


def error_message(code: str, message: str, details: list[Any] | None = None) -> dict[str, Any]:
    return {"type": "error", "code": code, "message": message, "details": details}


def _validation_details(err: pydantic.ValidationError) -> tuple[str, list[dict[str, Any]]]:
    details: list[dict[str, Any]] = [
        {"loc": [str(p) for p in e["loc"]], "msg": e["msg"]}
        for e in err.errors(include_url=False, include_context=False, include_input=False)
    ]
    first = details[0]["msg"].removeprefix("Value error, ") if details else "Invalid request"
    return first, details


# ----------------------------------------------------------------------------
# Evaluation steps (blocking; executed in worker threads)
# ----------------------------------------------------------------------------


def _prepare_input(req: ExecuteRequest, settings: Settings) -> tuple[str, dict | None, str | None]:
    """Return the normalized image, the DOM snapshot (URL input only), and the URL."""
    gt = GUIType.parse(req.gui_type)
    if req.input == "url":
        from uim.capture import capture

        needs_dom = any(registry.get_metric(m).dom_required for m in req.metric_ids)
        captured = capture(
            cast(str, req.url),
            gt,
            collect_dom=needs_dom,
            browser_channel=settings.browser_channel,
            allow_private=settings.allow_private_urls,
            timeout_ms=settings.capture_timeout_ms,
            tooltip_probes=settings.tooltip_probes,
        )
        image, dom, url = captured.image, captured.dom, captured.final_url
    else:
        payload = image_utils.strip_data_url(req.data or "")
        if len(payload) * 3 // 4 > settings.max_upload_bytes:
            raise ValidationError(
                f"Image is larger than {settings.max_upload_bytes // (1024 * 1024)} MB"
            )
        image, dom, url = image_utils.load_image(payload), None, req.url
    return image_utils.crop_image(image, gui_type=gt), dom, url


def _store(settings: Settings, session: str, name: str, content: str | bytes) -> None:
    if settings.store_dir is None:
        return
    folder = Path(settings.store_dir) / session
    folder.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        (folder / name).write_bytes(content)
    else:
        (folder / name).write_text(content, encoding="utf-8")


# ----------------------------------------------------------------------------
# Application
# ----------------------------------------------------------------------------


def _same_origin(origin: str, host: str | None) -> bool:
    """True if the page that opens the WebSocket was served by this server."""
    return host is not None and urlsplit(origin).netloc.lower() == host.lower()


def _warm_up() -> None:
    """Import the metrics and create the OCR engine (5 to 8 s) before the first request."""
    for spec in registry.list_metrics():
        try:
            spec.load()
        except Exception as err:  # metrics of uninstalled extras
            log.debug("Metric %s not loaded: %s", spec.id, err)
    try:
        from uim.segmentation.model import get_ocr_engine

        get_ocr_engine()
        log.info("OCR engine ready")
    except Exception as err:  # the segmentation extra is optional
        log.info("OCR warm-up skipped: %s", err)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        if settings.warm_up:
            threading.Thread(target=_warm_up, name="uim-warm-up", daemon=True).start()
        yield

    app = FastAPI(
        lifespan=lifespan,
        title="User Interface Metrics (UIM)",
        version=__version__,
        description="Computational evaluation of graphical user interfaces.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )
    semaphore = asyncio.Semaphore(settings.max_concurrent_evaluations)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.get("/api/metrics")
    def metrics() -> dict[str, Any]:
        return {
            "version": __version__,
            "categories": registry.categories(),
            "metrics": {s.id: s.metadata for s in registry.list_metrics()},
        }

    @app.get("/api/references")
    def references() -> dict[str, Any]:
        return {
            "defaults": {g: reference.default_dataset(g) for g in reference.DEFAULT_DATASETS},
            "datasets": [
                {"name": name, "description": reference.describe(name)}
                for name in reference.available_datasets()
            ],
        }

    @app.get("/api/reference/{result_id}")
    def reference_distribution(
        result_id: str,
        dataset: str | None = None,
        gui_type: Literal["desktop", "mobile"] = "desktop",
    ) -> dict[str, Any]:
        dataset = dataset or reference.default_dataset(gui_type)
        hist = None if dataset is None else reference.histogram(result_id, dataset=dataset)
        if hist is None:
            raise HTTPException(404, f"No reference distribution for {result_id}")
        return hist

    @app.post("/api/evaluate")
    async def evaluate_endpoint(
        req: ExecuteRequest, include_images: bool = False
    ) -> dict[str, Any]:
        import uim

        async with semaphore:
            try:
                image, dom, url = await run_in_threadpool(_prepare_input, req, settings)
                report = await run_in_threadpool(
                    lambda: uim.evaluate(
                        image,
                        url=url,
                        dom=dom,
                        metrics=req.metric_ids,
                        gui_type=req.gui_type,
                        normalize=False,
                        reference=req.reference,
                    )
                )
            except (ValidationError, CaptureError) as err:
                raise HTTPException(422, str(err)) from err
            except MissingDependencyError as err:
                raise HTTPException(501, str(err)) from err
        return report.to_dict(include_images=include_images)

    @app.websocket("/ws")
    async def websocket_endpoint(ws: WebSocket) -> None:
        origin = ws.headers.get("origin")
        if (
            origin is not None
            and origin not in settings.allowed_origins
            and not _same_origin(origin, ws.headers.get("host"))
        ):
            await ws.close(code=1008, reason="Origin not allowed")
            return
        await ws.accept()
        session = uuid.uuid4().hex
        try:
            await _run_session(ws, session)
        except WebSocketDisconnect:
            log.info("Client disconnected (session %s)", session)
        except Exception as err:
            log.exception("Evaluation failed (session %s)", session)
            try:
                await ws.send_json(error_message("internal", f"Internal server error: {err}"))
            except (WebSocketDisconnect, RuntimeError):
                pass
        finally:
            try:
                await ws.close()
            except RuntimeError:
                pass  # already closed

    async def _run_session(ws: WebSocket, session: str) -> None:
        started = time.perf_counter()
        try:
            req = ExecuteRequest.model_validate_json(await ws.receive_text())
        except pydantic.ValidationError as err:
            message, details = _validation_details(err)
            await ws.send_json(error_message("validation", message, details))
            return
        gt = GUIType.parse(req.gui_type)
        try:
            dataset = resolve_reference(req.reference, gt)
        except ValidationError as err:
            await ws.send_json(error_message("validation", str(err)))
            return
        async with semaphore:
            try:
                image, dom, url = await run_in_threadpool(_prepare_input, req, settings)
            except ValidationError as err:
                await ws.send_json(error_message("validation", str(err)))
                return
            except (CaptureError, MissingDependencyError) as err:
                await ws.send_json(error_message("capture", str(err)))
                return
            _store(settings, session, "input.png", image_utils.b64decode_strict(image))
            await ws.send_json({"type": "preview", "image": image, "reference_dataset": dataset})

            specs = [registry.get_metric(m) for m in req.metric_ids]
            results: list[MetricResult] = []
            runnable = []
            for spec in specs:
                reason = applicable(spec, gt, dom is not None)
                if reason is None:
                    runnable.append(spec)
                else:
                    skipped = MetricResult(spec.id, spec.name, error=reason, skipped=True)
                    results.append(skipped)
                    await ws.send_json({"type": "result", **skipped.to_dict()})

            segments = None
            if any(s.segmentation_required for s in runnable):
                try:
                    from uim.segmentation import segment

                    segments = await run_in_threadpool(segment, image, gt)
                    await ws.send_json({"type": "segments", "image": segments.get("img_b64")})
                except Exception as err:  # metrics that need segments report the failure
                    log.exception("Segmentation failed")
                    await ws.send_json(error_message("internal", f"Segmentation failed: {err}"))
                    return

            for spec in runnable:
                mr = await run_in_threadpool(
                    run_metric, spec, image, gt, segments, url, dom, False, dataset
                )
                results.append(mr)
                await ws.send_json({"type": "result", **mr.to_dict(include_images=True)})

        duration = round(time.perf_counter() - started, 4)
        _store(
            settings,
            session,
            "results.json",
            json.dumps(
                {
                    "uim_version": __version__,
                    "environment": environment(),
                    "input": req.input,
                    "url": url,
                    "filename": req.filename,
                    "gui_type": req.gui_type,
                    "reference_dataset": dataset,
                    "duration": duration,
                    "metrics": [r.to_dict() for r in results],
                },
                indent=2,
            ),
        )
        await ws.send_json({"type": "done", "duration": duration})

    @app.exception_handler(UIMError)
    async def _uim_error(_request: Any, err: UIMError) -> Any:
        from fastapi.responses import JSONResponse

        return JSONResponse({"detail": str(err)}, status_code=422)

    if settings.frontend_dir is not None and Path(settings.frontend_dir).is_dir():
        app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")

    return app

"""
Command-line interface.

    uim metrics                      list metrics
    uim evaluate shot.png -m m1,m4   evaluate a screenshot
    uim evaluate https://example.org --gui-type mobile -o report.json
    uim capture https://example.org -o shots/ --dom
    uim rules --domain medical       list domain standards rules
    uim check page_dom.json --domain medical --param medical.brackets:scope=.med
    uim batch shots/ -o results/ --jobs 4 --plot
    uim serve                        start the web application
    uim download-models              fetch deep learning weights
"""

import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Annotated

import typer

from uim import __version__

if TYPE_CHECKING:
    from uim.standards import StandardsReport

app = typer.Typer(
    name="uim",
    help="User Interface Metrics: computational evaluation of graphical user interfaces.",
    no_args_is_help=True,
    add_completion=False,
)

MetricsOpt = Annotated[
    str | None,
    typer.Option("--metrics", "-m", help="Comma-separated metric ids, or 'all' (default)."),
]
GuiTypeOpt = Annotated[
    str, typer.Option("--gui-type", "-g", help="desktop (1280x800) or mobile (390x844).")
]
ReferenceOpt = Annotated[
    str | None,
    typer.Option(
        "--reference",
        help="Reference dataset for percentiles (default: by GUI type, see docs/usage.md).",
    ),
]
CommercialOpt = Annotated[
    bool,
    typer.Option(
        "--commercial-only",
        help="Use only metrics whose licenses allow commercial use (see 'uim metrics').",
    ),
]
ChannelOpt = Annotated[
    str | None,
    typer.Option(help="Playwright browser channel, e.g. 'chrome' for an installed Chrome."),
]
ProbesOpt = Annotated[
    int,
    typer.Option(
        help="Icon-only controls without a static tooltip that are hovered per page to detect "
        "tooltips (0 disables)."
    ),
]


StandardsOpt = Annotated[
    Path | None,
    typer.Option(
        "--standards",
        help="TOML or JSON file that selects domain standards rules (see 'uim rules').",
    ),
]

_STATUS_COLORS = {
    "pass": typer.colors.GREEN,
    "fail": typer.colors.RED,
    "review": typer.colors.YELLOW,
    "error": typer.colors.RED,
}


def _parse_param(text: str) -> tuple[str, str, object]:
    """RULE:KEY=VALUE, where VALUE is JSON if it parses as JSON and a string otherwise."""
    rule, sep, rest = text.partition(":")
    key, eq, raw = rest.partition("=")
    if not (sep and eq and rule.strip() and key.strip()):
        raise typer.BadParameter(f"expected RULE:KEY=VALUE, got {text!r}", param_hint="--param")
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        value = raw
    return rule.strip(), key.strip(), value


def _print_standards(report: "StandardsReport", limit: int) -> None:
    width = max((len(k) for k in report.results), default=4)
    for rule_id, r in report.results.items():
        status = f"{r.status:<14}"
        typer.secho(f"{status}{rule_id:<{width}}", fg=_STATUS_COLORS.get(r.status), nl=False)
        if r.status in ("fail", "review"):
            typer.echo(f"  {r.violation_count} of {r.checked} checked")
        elif r.message:
            typer.echo(f"  {r.message}")
        else:
            typer.echo(f"  {r.checked} checked")
        for v in r.violations[:limit]:
            text = f' "{v.text}"' if v.text else ""
            typer.echo(f"    {v.locator}{text}: {v.detail}")
        if r.violation_count > limit:
            typer.echo(f"    ... {r.violation_count - limit} more (see the JSON report)")
    s = report.summary()
    typer.echo(
        f"Standards: {s['fail']} failed, {s['review']} to review, {s['pass']} passed, "
        f"{s['not_applicable']} not applicable, {s['error']} errors"
    )


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def _fmt(value: object) -> str:
    if isinstance(value, float):
        return f"{value:.4g}"
    return str(value)


@app.callback()
def _main(verbose: Annotated[bool, typer.Option("--verbose", "-v")] = False) -> None:
    _setup_logging(verbose)


@app.command()
def version() -> None:
    """Print the UIM version."""
    typer.echo(__version__)


@app.command()
def metrics(
    category: Annotated[str | None, typer.Option(help="Filter by category.")] = None,
    gui_type: Annotated[str | None, typer.Option("--gui-type", "-g")] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Print metadata as JSON.")] = False,
    commercial_only: CommercialOpt = False,
) -> None:
    """List available metrics. Metrics marked 'no commercial use' have restricted licenses."""
    from uim import registry

    specs = registry.list_metrics(
        category=category, gui_type=gui_type, commercial_only=commercial_only
    )
    if as_json:
        typer.echo(json.dumps({s.id: s.metadata for s in specs}, indent=2, ensure_ascii=False))
        return
    width = max((len(s.id) for s in specs), default=4)
    for s in specs:
        flags = []
        if s.segmentation_required:
            flags.append("segmentation")
        if s.dom_required:
            flags.append("URL/DOM")
        if not s.commercial_use:
            flags.append("no commercial use")
        extra = f"  [{', '.join(flags)}]" if flags else ""
        typer.echo(f"{s.id:>{width}}  {s.name}  ({s.category}){extra}")


@app.command()
def evaluate(
    source: Annotated[str, typer.Argument(help="Screenshot file or http(s) URL.")],
    metrics: MetricsOpt = None,
    gui_type: GuiTypeOpt = "desktop",
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Write a JSON report.")
    ] = None,
    images: Annotated[
        Path | None, typer.Option(help="Folder for the input image and image results.")
    ] = None,
    normalize: Annotated[
        bool, typer.Option(help="Scale and crop to the canonical viewport.")
    ] = True,
    dom: Annotated[
        Path | None,
        typer.Option(
            help="DOM snapshot (JSON from 'uim capture --dom') for a captured screenshot."
        ),
    ] = None,
    browser_channel: ChannelOpt = None,
    tooltip_probes: ProbesOpt = 10,
    commercial_only: CommercialOpt = False,
    reference: ReferenceOpt = None,
    standards: StandardsOpt = None,
) -> None:
    """Evaluate one screenshot or web page."""
    import uim.exceptions

    is_url = source.startswith(("http://", "https://"))
    try:
        report = uim.evaluate(
            None if is_url else Path(source),
            url=source if is_url else None,
            metrics=metrics,
            gui_type=gui_type,
            normalize=normalize,
            commercial_only=commercial_only,
            reference=reference,
            dom=json.loads(dom.read_text(encoding="utf-8")) if dom is not None else None,
            capture_options=(
                {"browser_channel": browser_channel, "tooltip_probes": tooltip_probes}
                if is_url
                else None
            ),
            standards=standards,
        )
    except uim.exceptions.UIMError as err:
        typer.secho(f"Error: {err}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from err

    for mr in report.metrics.values():
        if mr.error:
            typer.secho(f"{mr.metric_id:>4}  {mr.name}: {mr.error}", fg=typer.colors.YELLOW)
            continue
        for r in mr.results:
            if r.is_image:
                continue
            pct = f"  P{r.percentile:.0f}" if r.percentile is not None else ""
            judgment = f"  {r.label} ({r.judgment})" if r.judgment else ""
            typer.echo(f"{r.id:>7}  {r.name}: {_fmt(r.value)}{pct}{judgment}")
    typer.echo(f"Evaluated {len(report.metrics)} metrics in {report.duration:.1f} s")
    if report.standards is not None:
        _print_standards(report.standards, limit=5)
    if output is not None:
        output.write_text(
            json.dumps(report.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
        typer.echo(f"Report written to {output}")
    if images is not None:
        paths = report.save_images(images)
        typer.echo(f"{len(paths)} images written to {images}")


@app.command()
def capture(
    urls: Annotated[list[str], typer.Argument(help="URLs, or a text file with one URL per line.")],
    output_dir: Annotated[Path, typer.Option("--output-dir", "-o")] = Path("screenshots"),
    gui_type: GuiTypeOpt = "desktop",
    full_page: Annotated[bool, typer.Option(help="Also save a full-page screenshot.")] = False,
    dom: Annotated[bool, typer.Option(help="Save the DOM snapshot as JSON.")] = False,
    standards: Annotated[
        bool,
        typer.Option(
            "--standards",
            help="Add the inputs of the domain standards checks to the DOM snapshot "
            "(implies --dom).",
        ),
    ] = False,
    browser_channel: ChannelOpt = None,
    tooltip_probes: ProbesOpt = 10,
) -> None:
    """Capture screenshots of web pages (replaces the AIM screenshoter)."""
    from uim.capture import capture_many, url_slug
    from uim.common import image_utils
    from uim.exceptions import CaptureError

    if len(urls) == 1 and Path(urls[0]).is_file():
        urls = [u.strip() for u in Path(urls[0]).read_text().splitlines() if u.strip()]
    output_dir.mkdir(parents=True, exist_ok=True)
    failures = 0
    for url, result in zip(
        urls,
        capture_many(
            urls,
            gui_type,
            full_page=full_page,
            collect_dom=dom or standards,
            collect_standards=standards,
            browser_channel=browser_channel,
            tooltip_probes=tooltip_probes,
        ),
        strict=True,
    ):
        if isinstance(result, CaptureError):
            failures += 1
            typer.secho(f"Failed: {url}: {result}", fg=typer.colors.RED, err=True)
            continue
        stem = url_slug(url)
        image_utils.write_image(result.image, output_dir / f"{stem}.png")
        if result.full_page_image:
            image_utils.write_image(result.full_page_image, output_dir / f"{stem}_full.png")
        if result.dom is not None:
            (output_dir / f"{stem}_dom.json").write_text(json.dumps(result.dom), encoding="utf-8")
        note = ""
        if result.image_correction is not None:
            size = result.image_correction
            note = f" (fitted from {size['browser_width']} x {size['browser_height']} pixels)"
        typer.echo(f"Captured {url} -> {stem}.png{note}")
    if failures:
        raise typer.Exit(1)


@app.command()
def rules(
    domain: Annotated[
        list[str] | None, typer.Option("--domain", "-d", help="Show only these domains.")
    ] = None,
    as_json: Annotated[
        bool, typer.Option("--json", help="Print rules and sources as JSON.")
    ] = False,
    commercial_only: CommercialOpt = False,
) -> None:
    """List the domain standards rules and the clauses they implement."""
    from uim import standards as std
    from uim.exceptions import UIMError

    try:
        found = std.list_rules(domain or None, commercial_only=commercial_only)
    except UIMError as err:
        typer.secho(f"Error: {err}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from err
    if as_json:
        cited = {c.source for r in found for c in r.citations}
        data = {
            "rules": {r.id: r.to_dict() for r in found},
            "sources": {k: v.to_dict() for k, v in std.sources().items() if k in cited},
        }
        typer.echo(json.dumps(data, indent=2, ensure_ascii=False))
        return
    width = max((len(r.id) for r in found), default=4)
    for r in found:
        flags = [f for f, on in (("advisory", r.advisory), ("needs scope", r.requires_scope)) if on]
        extra = f"  [{', '.join(flags)}]" if flags else ""
        clauses = "; ".join(f"{c.source} {c.clause}" for c in r.citations)
        typer.echo(f"{r.id:<{width}}  {r.title}{extra}")
        typer.echo(f"{'':<{width}}  {clauses}")


@app.command()
def check(
    source: Annotated[
        str,
        typer.Argument(help="DOM snapshot (JSON from 'uim capture --standards') or http(s) URL."),
    ],
    config: Annotated[
        Path | None, typer.Option("--config", "-c", help="TOML or JSON configuration file.")
    ] = None,
    domain: Annotated[
        list[str] | None, typer.Option("--domain", "-d", help="Run all rules of a domain.")
    ] = None,
    rule: Annotated[list[str] | None, typer.Option("--rule", "-r", help="Run a rule.")] = None,
    param: Annotated[
        list[str] | None,
        typer.Option(
            "--param",
            "-p",
            help="Rule parameter as RULE:KEY=VALUE; VALUE is read as JSON if possible, "
            "e.g. medical.brackets:scope=.medication-line",
        ),
    ] = None,
    viewing_distance: Annotated[
        float | None, typer.Option(help="Viewing distance in mm (default 711.2).")
    ] = None,
    ppi: Annotated[
        float | None,
        typer.Option(help="Screenshot pixels per inch on the display (default 96)."),
    ] = None,
    advisory: Annotated[
        bool, typer.Option(help="Run the advisory rules of the selected domains.")
    ] = True,
    commercial_only: CommercialOpt = False,
    gui_type: GuiTypeOpt = "desktop",
    browser_channel: ChannelOpt = None,
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Write a JSON report.")
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Print the report as JSON.")] = False,
    strict: Annotated[
        bool,
        typer.Option(help="Exit with status 2 if a rule that is not advisory finds violations."),
    ] = False,
    limit: Annotated[int, typer.Option(help="Violations printed per rule.")] = 10,
) -> None:
    """Check a page against domain standards rules (nothing runs unless selected)."""
    from uim import standards as std
    from uim.exceptions import UIMError

    params: dict[str, dict[str, object]] = {}
    for text in param or []:
        rule_id, key, value = _parse_param(text)
        params.setdefault(rule_id, {})[key] = value
    try:
        cfg = std.resolve_config(
            config,
            domains=domain or None,
            rules=rule or None,
            params=params or None,
            viewing={"distance_mm": viewing_distance, "pixel_density_ppi": ppi},
            include_advisory=None if advisory else False,
            commercial_only=commercial_only or None,
        )
        if not cfg.enabled:
            typer.secho(
                "No rules selected: use --domain, --rule, --param, or --config (see 'uim rules').",
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(1)
        if source.startswith(("http://", "https://")):
            from uim.capture import capture as capture_page

            dom = capture_page(
                source, gui_type, collect_standards=True, browser_channel=browser_channel
            ).dom
        else:
            dom = Path(source)
        report = std.check(dom, cfg)
    except UIMError as err:
        typer.secho(f"Error: {err}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from err
    data = json.dumps(report.to_dict(), indent=2, ensure_ascii=False)
    if as_json:
        typer.echo(data)
    else:
        _print_standards(report, limit)
    if output is not None:
        output.write_text(data, encoding="utf-8")
        if not as_json:
            typer.echo(f"Report written to {output}")
    if strict and report.failed:
        raise typer.Exit(2)


@app.command()
def consistency(
    sources: Annotated[
        list[str],
        typer.Argument(
            help="Two or more URLs or DOM snapshots (JSON from 'uim capture --dom'), "
            "or a text file with one URL per line."
        ),
    ],
    gui_type: GuiTypeOpt = "desktop",
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Write a JSON report.")
    ] = None,
    browser_channel: ChannelOpt = None,
) -> None:
    """Check the consistency of several pages of one interface."""
    from uim.capture import capture_many, url_slug
    from uim.consistency import compare
    from uim.exceptions import CaptureError

    if len(sources) == 1 and Path(sources[0]).is_file() and Path(sources[0]).suffix != ".json":
        sources = [u.strip() for u in Path(sources[0]).read_text().splitlines() if u.strip()]
    urls = [s for s in sources if s.startswith(("http://", "https://"))]
    captured = {}
    if urls:
        for url, result in zip(
            urls,
            capture_many(
                urls,
                gui_type,
                collect_dom=True,
                browser_channel=browser_channel,
                tooltip_probes=0,
            ),
            strict=True,
        ):
            if isinstance(result, CaptureError):
                typer.secho(f"Failed: {url}: {result}", fg=typer.colors.RED, err=True)
                continue
            captured[url] = result.dom
    doms, names = [], []
    for source in sources:
        if source in captured:
            doms.append(captured[source])
            names.append(url_slug(source))
        elif not source.startswith(("http://", "https://")):
            doms.append(json.loads(Path(source).read_text(encoding="utf-8")))
            names.append(Path(source).stem.removesuffix("_dom"))
    try:
        report = compare(doms, names)
    except ValueError as err:
        typer.secho(f"Error: {err}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from err
    colors = {"good": typer.colors.GREEN, "bad": typer.colors.RED, "normal": typer.colors.YELLOW}
    for check in report.checks:
        value = "n/a" if check.value is None else check.value
        typer.secho(f"{check.name}: {value}", fg=colors.get(check.judgment or ""))
        if check.details:
            typer.echo(f"    {check.details}")
    if output is not None:
        output.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")


@app.command()
def batch(
    input_dir: Annotated[Path, typer.Argument(help="Folder with screenshots.")],
    output_dir: Annotated[Path, typer.Option("--output-dir", "-o")] = Path("evaluation"),
    metrics: MetricsOpt = None,
    gui_type: GuiTypeOpt = "desktop",
    jobs: Annotated[int, typer.Option("--jobs", "-j", help="Worker processes.")] = 1,
    plot: Annotated[bool, typer.Option(help="Write one histogram per result.")] = False,
    normalize: Annotated[bool, typer.Option()] = True,
    commercial_only: CommercialOpt = False,
    reference: ReferenceOpt = None,
) -> None:
    """Evaluate a folder of screenshots (replaces the AIM evaluator)."""
    import uim
    from uim.evaluation import evaluate_directory

    try:
        df = evaluate_directory(
            input_dir,
            output_dir,
            metrics=None if metrics in (None, "all") else metrics.split(","),
            gui_type=gui_type,
            normalize=normalize,
            jobs=jobs,
            plot=plot,
            progress=lambda i, n, name: typer.echo(f"[{i}/{n}] {name}"),
            commercial_only=commercial_only,
            reference=reference,
        )
    except uim.exceptions.UIMError as err:
        typer.secho(f"Error: {err}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from err
    typer.echo(f"{len(df)} screenshots evaluated; results in {output_dir / 'results.csv'}")


@app.command()
def serve(
    host: Annotated[str | None, typer.Option(help="Default: UIM_HOST or 127.0.0.1.")] = None,
    port: Annotated[int | None, typer.Option(help="Default: UIM_PORT or 8888.")] = None,
    frontend_dir: Annotated[
        Path | None, typer.Option(help="Built frontend to serve (frontend/dist).")
    ] = None,
) -> None:
    """Start the web application (REST and WebSocket API)."""
    try:
        import uvicorn
    except ImportError as err:
        typer.secho(
            'Install the server extra: pip install "user-interface-metrics[server]"', err=True
        )
        raise typer.Exit(1) from err
    from uim.config import get_settings
    from uim.server.app import create_app

    settings = get_settings()
    if frontend_dir is not None:
        settings.frontend_dir = frontend_dir
    uvicorn.run(
        create_app(settings),
        host=host or settings.host,
        port=port or settings.port,
        ws_max_size=settings.max_upload_bytes * 2,
    )


@app.command("download-models")
def download_models() -> None:
    """Download and verify the weights of the deep learning metrics."""
    from uim import weights

    for name, spec in weights.WEIGHTS.items():
        typer.echo(f"{name}: {spec.size / 1e6:.0f} MB ({spec.used_by}) ...")
        path = weights.fetch(name)
        typer.echo(f"  {path}")


def main() -> None:
    app()

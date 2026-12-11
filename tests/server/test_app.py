"""
Tests for the FastAPI application (REST and WebSocket API).
"""

import base64

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from tests.common.constants import DATA_TESTS_INPUT_VALUES_DIR
from uim.config import Settings
from uim.server.app import create_app


@pytest.fixture()
def client(tmp_path):
    settings = Settings(store_dir=tmp_path, allowed_origins=["http://testserver"])
    return TestClient(create_app(settings))


def _data_url(name: str) -> str:
    raw = (DATA_TESTS_INPUT_VALUES_DIR / name).read_bytes()
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def test_health_and_metrics(client):
    assert client.get("/api/health").json()["status"] == "ok"
    data = client.get("/api/metrics").json()
    assert "m1" in data["metrics"]
    assert any("m1" in c["metrics"] for c in data["categories"])


def test_reference_histogram(client):
    hist = client.get("/api/reference/m4_0").json()
    assert hist["n"] > 400
    assert len(hist["counts"]) == len(hist["edges"]) - 1
    assert client.get("/api/reference/m9_0").status_code == 404


def test_reference_parameters_and_listing(client, tmp_path, monkeypatch):
    from uim import reference

    folder = tmp_path / "ref" / "fake-mobile"
    folder.mkdir(parents=True)
    (folder / "results.csv").write_text("filename,m4_0\na,0.1\nb,0.2\n")
    monkeypatch.setattr(reference, "_root", lambda: tmp_path / "ref")
    reference.reference_table.cache_clear()
    try:
        data = client.get("/api/references").json()
        assert [d["name"] for d in data["datasets"]] == ["fake-mobile"]
        assert data["datasets"][0]["description"]
        assert client.get("/api/reference/m4_0?dataset=fake-mobile").json()["n"] == 2
        assert client.get("/api/reference/m4_0?dataset=nope").status_code == 404
        assert client.get("/api/reference/m4_0").status_code == 404  # no desktop default here
        assert client.get("/api/reference/m4_0?gui_type=tablet").status_code == 422
    finally:
        reference.reference_table.cache_clear()


def test_evaluate_endpoint_unknown_reference(client):
    body = {
        "input": "image",
        "data": _data_url("aalto.fi_website.png"),
        "metrics": ["m1"],
        "reference": "nope",
    }
    res = client.post("/api/evaluate", json=body)
    assert res.status_code == 422
    assert "nope" in res.json()["detail"]


def test_websocket_image_flow(client, tmp_path):
    with client.websocket_connect("/ws", headers={"origin": "http://testserver"}) as ws:
        ws.send_json(
            {
                "type": "execute",
                "input": "image",
                "data": _data_url("aalto.fi_website.png"),
                "filename": "aalto.fi_website.png",
                "metrics": {"m1": True, "m2": True, "m3": False},
                "gui_type": "desktop",
            }
        )
        messages = []
        while True:
            msg = ws.receive_json()
            messages.append(msg)
            if msg["type"] in ("done", "error"):
                break
    types = [m["type"] for m in messages]
    assert types == ["preview", "result", "result", "done"]
    assert [m["metric"] for m in messages if m["type"] == "result"] == ["m1", "m2"]
    assert messages[1]["results"][0]["value"] > 0
    stored = list(tmp_path.glob("*/results.json"))
    assert len(stored) == 1


def test_websocket_rejects_small_image(client):
    import io

    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (200, 100), "white").save(buffer, format="PNG")
    data = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")
    with client.websocket_connect("/ws", headers={"origin": "http://testserver"}) as ws:
        ws.send_json({"type": "execute", "input": "image", "data": data, "metrics": ["m1"]})
        msg = ws.receive_json()
    assert msg["type"] == "error"
    assert msg["code"] == "validation"
    assert "too small" in msg["message"]


def test_websocket_validation_errors_are_reported(client):
    with client.websocket_connect("/ws", headers={"origin": "http://testserver"}) as ws:
        ws.send_json({"type": "execute", "input": "image", "metrics": ["m999"]})
        msg = ws.receive_json()
    assert msg["type"] == "error"
    assert msg["code"] == "validation"
    assert msg["details"]


def test_websocket_rejects_foreign_origin(client):
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws", headers={"origin": "https://evil.example"}) as ws:
            ws.receive_json()


def test_websocket_accepts_same_origin(tmp_path):
    # The served frontend runs on the server's own origin, whatever the port
    app = create_app(Settings(store_dir=tmp_path, allowed_origins=[]))
    with TestClient(app).websocket_connect("/ws", headers={"origin": "http://testserver"}) as ws:
        ws.send_json({"type": "ping"})


def test_post_evaluate(client):
    resp = client.post(
        "/api/evaluate",
        json={
            "input": "image",
            "data": _data_url("aalto.fi_website.png"),
            "metrics": ["m4", "m13"],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["metrics"]["m4"]["results"][0]["value"] == pytest.approx(0.036322265625)
    assert body["image"] is None

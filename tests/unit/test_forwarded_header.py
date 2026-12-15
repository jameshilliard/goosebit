import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient


def _middleware_class() -> Any:
    source = (
        Path(__file__).resolve().parents[2]
        / "plugins/goosebit_forwarded_header/goosebit_forwarded_header/middleware/forwarded_header.py"
    )
    spec = importlib.util.spec_from_file_location("forwarded_header_under_test", source)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.ForwardedHeaderMiddleware


async def _echo(scope: dict[str, Any], receive: Any, send: Any) -> None:
    headers = dict(scope["headers"])
    body = json.dumps(
        {
            "client": scope["client"][0],
            "scheme": scope["scheme"],
            "host": headers[b"host"].decode(),
        }
    ).encode()
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": body})


@pytest.mark.asyncio
async def test_forwarded_header_requires_trusted_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOSEBIT_FORWARDED_TRUSTED_PROXIES", "192.0.2.1")
    app = _middleware_class()(_echo)
    forwarded = {"Forwarded": "for=203.0.113.7;proto=https;host=forwarded.example"}

    async with AsyncClient(
        transport=ASGITransport(app=app, client=("198.51.100.5", 123)), base_url="http://test"
    ) as client:
        untrusted = await client.get("/", headers=forwarded)
    assert untrusted.json() == {"client": "198.51.100.5", "scheme": "http", "host": "test"}

    async with AsyncClient(
        transport=ASGITransport(app=app, client=("192.0.2.1", 123)), base_url="http://test"
    ) as client:
        trusted = await client.get("/", headers=forwarded)
        malformed = await client.get("/", headers={"Forwarded": "for=broken=value;proto=garbage;host=bad/path"})
    assert trusted.json() == {"client": "203.0.113.7", "scheme": "https", "host": "forwarded.example"}
    assert malformed.json() == {"client": "192.0.2.1", "scheme": "http", "host": "test"}

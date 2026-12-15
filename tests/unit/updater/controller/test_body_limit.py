from collections.abc import AsyncIterator
from typing import Any

import pytest
from httpx import AsyncClient

from goosebit.settings import config


@pytest.mark.asyncio
async def test_device_body_limit_rejects_content_length(async_client: AsyncClient, monkeypatch: Any) -> None:
    monkeypatch.setattr(config, "max_device_request_size", 100)
    response = await async_client.put(
        "/DEFAULT/controller/v1/oversized/configData",
        json={"data": {"sw_version": "x" * 200}},
    )
    assert response.status_code == 413


@pytest.mark.asyncio
async def test_device_body_limit_rejects_stream_without_content_length(
    async_client: AsyncClient, monkeypatch: Any
) -> None:
    monkeypatch.setattr(config, "max_device_request_size", 100)

    async def chunks() -> AsyncIterator[bytes]:
        yield b'{"data":{"sw_version":"'
        yield b"x" * 200
        yield b'"}}'

    response = await async_client.put(
        "/DEFAULT/controller/v1/oversized/configData",
        content=chunks(),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413

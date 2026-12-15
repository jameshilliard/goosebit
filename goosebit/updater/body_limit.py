"""Bound memory used to parse requests sent by untrusted devices."""

import re

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from goosebit.settings import config

DEVICE_ROUTE = re.compile(r"^/[^/]+/controller/v1/")


class DeviceBodyLimitMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope.get("method") not in ("POST", "PUT"):
            await self.app(scope, receive, send)
            return
        if not DEVICE_ROUTE.match(scope.get("path", "")):
            await self.app(scope, receive, send)
            return

        limit = config.max_device_request_size
        for name, raw_value in scope.get("headers", []):
            if name.lower() == b"content-length":
                try:
                    if int(raw_value) > limit:
                        await self._reject(send)
                        return
                except ValueError:
                    pass

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                continue
            body.extend(message.get("body", b""))
            if len(body) > limit:
                await self._reject(send)
                return
            if not message.get("more_body", False):
                break

        first = True

        async def replay() -> Message:
            nonlocal first
            if first:
                first = False
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)

    @staticmethod
    async def _reject(send: Send) -> None:
        body = b"Device request body too large"
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [(b"content-type", b"text/plain"), (b"content-length", str(len(body)).encode())],
            }
        )
        await send({"type": "http.response.body", "body": body})

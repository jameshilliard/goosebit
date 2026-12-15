import ipaddress
import os
import re

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Receive, Scope, Send


class ForwardedHeaderMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        configured = os.getenv("GOOSEBIT_FORWARDED_TRUSTED_PROXIES", "127.0.0.1/32,::1/128")
        self.trusted_proxies = tuple(
            ipaddress.ip_network(value.strip(), strict=False) for value in configured.split(",") if value.strip()
        )

    def _trusted(self, scope: Scope) -> bool:
        client = scope.get("client")
        if client is None:
            return False
        try:
            address = ipaddress.ip_address(client[0])
        except ValueError:
            return False
        return any(address in network for network in self.trusted_proxies)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket") and self._trusted(scope):
            headers = MutableHeaders(scope=scope)
            if (forwarded_raw := headers.get("forwarded")) is not None:
                # We are only interested in the values set by the first proxy
                forwarded = {}
                for pair in forwarded_raw.split(",", 1)[0].split(";"):
                    key, separator, value = pair.partition("=")
                    if separator:
                        forwarded[key.strip().lower()] = value.strip().strip('"')

                if (for_ := forwarded.get("for")) is not None:
                    # Ignore RFC 7239 obfuscated identifiers and malformed addresses.
                    if for_.startswith("["):
                        candidate = for_.split("]", 1)[0].lstrip("[")
                    elif for_.count(":") == 1 and "." in for_:
                        candidate = for_.rsplit(":", 1)[0]
                    else:
                        candidate = for_
                    try:
                        ipaddress.ip_address(candidate)
                    except ValueError:
                        pass
                    else:
                        scope["client"] = (candidate, 0)

                if (host := forwarded.get("host")) is not None:
                    if re.fullmatch(r"(?:[A-Za-z0-9.-]+|\[[0-9A-Fa-f:]+\])(?::[0-9]{1,5})?", host):
                        headers["host"] = host

                if (proto := forwarded.get("proto")) in ("http", "https"):
                    if scope["type"] == "websocket":
                        scope["scheme"] = proto.replace("http", "ws")
                    else:
                        scope["scheme"] = proto

        await self.app(scope, receive, send)

"""Small ASGI boundary for the same-origin demo."""

import asyncio
import logging
import os
from threading import Lock
from time import monotonic
from urllib.parse import urlsplit

from fastapi.responses import JSONResponse
from starlette.datastructures import MutableHeaders

log = logging.getLogger(__name__)


def limit(name: str, default: int, maximum: int) -> int:
    try:
        return max(1, min(maximum, int(os.getenv(name, str(default)))))
    except ValueError:
        return default


def allowed_origins(raw: str) -> list[str]:
    origins = []
    for origin in raw.split():
        parsed = urlsplit(origin)
        if (parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username
                or parsed.password or parsed.path or parsed.query or parsed.fragment or "*" in origin):
            raise ValueError("Invalid explicit CORS origin")
        origins.append(origin)
    return origins


class Guard:
    def __init__(self, app, *, public_demo=False, body_limit=8192, peer_limit=180, global_limit=1200):
        self.app = app
        self.public_demo = public_demo
        self.body_limit = body_limit
        self.peer_limit = peer_limit
        self.global_limit = global_limit
        self.lock = Lock()
        self.window = -1
        self.count = 0
        self.peers = {}

    def allow(self, peer: str) -> bool:
        with self.lock:
            window = int(monotonic() // 60)
            if window != self.window:
                self.window, self.count = window, 0
                self.peers.clear()
            if self.count >= self.global_limit or self.peers.get(peer, 0) >= self.peer_limit:
                return False
            self.count += 1
            self.peers[peer] = self.peers.get(peer, 0) + 1
            return True

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path, method = scope["path"], scope["method"]
        api = path.startswith("/api/")

        async def reply(status, detail, headers=None):
            await JSONResponse({"detail": detail}, status_code=status, headers=headers)(scope, receive, send_headers)

        started = False

        async def send_headers(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["Referrer-Policy"] = "no-referrer"
                headers["X-Frame-Options"] = "DENY"
                if api:
                    headers["Cache-Control"] = "no-store"
            await send(message)

        if api:
            if self.public_demo and (not path.startswith("/api/v1/") or path.rstrip("/").endswith("/extract")):
                await reply(404, "Route unavailable in public demo.")
                return
            if not self.allow((scope.get("client") or ("unknown",))[0]):
                await reply(429, "Too many requests. Try again shortly.", {"Retry-After": "60"})
                return
            if method in {"POST", "PATCH", "PUT"}:
                chunks = bytearray()
                try:
                    async with asyncio.timeout(10):
                        while True:
                            message = await receive()
                            if message["type"] == "http.disconnect":
                                return
                            body = message.get("body", b"")
                            if len(body) + len(chunks) > self.body_limit:
                                await reply(413, "Request is too large.")
                                return
                            chunks.extend(body)
                            if not message.get("more_body", False):
                                break
                except TimeoutError:
                    await reply(408, "Request body timed out.")
                    return
                downstream_receive = receive
                delivered = False

                async def buffered():
                    nonlocal delivered
                    if not delivered:
                        delivered = True
                        return {"type": "http.request", "body": bytes(chunks)}
                    return await downstream_receive()

                headers = dict(scope["headers"])
                if chunks and headers.get(b"content-type", b"").lower().split(b";")[0] != b"application/json":
                    await reply(415, "Use application/json.")
                    return
                receive_for_app = buffered
            else:
                receive_for_app = receive
        else:
            receive_for_app = receive

        try:
            await self.app(scope, receive_for_app, send_headers)
        except Exception:
            if started or not api:
                raise
            log.error("Unhandled API request failure")
            await reply(500, "Request failed.")

"""ASGI request-body limits applied before JSON model parsing."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class _BodyLimitExceeded(Exception):
    pass


class RequestBodyLimitMiddleware:
    """Reject declared or streamed HTTP request bodies above a fixed byte ceiling."""

    def __init__(self, app: ASGIApp, *, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {name.lower(): value for name, value in scope.get("headers", [])}
        declared = headers.get(b"content-length")
        if declared is not None:
            try:
                if int(declared) > self.max_bytes:
                    await self._reject(scope, receive, send)
                    return
            except ValueError:
                pass

        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise _BodyLimitExceeded
            return message

        try:
            await self.app(scope, limited_receive, send)
        except _BodyLimitExceeded:
            await self._reject(scope, receive, send)

    async def _reject(self, scope: Scope, receive: Receive, send: Send) -> None:
        path = str(scope.get("path", "/"))
        body: dict[str, Any] = {
            "type": "https://founderloop.local/problems/request-size-exceeded",
            "title": "Request size exceeded",
            "status": 413,
            "detail": f"The request body may not exceed {self.max_bytes} bytes.",
            "instance": path,
            "code": "REQUEST_SIZE_EXCEEDED",
            "request_id": str(uuid4()),
            "errors": [],
        }
        response = JSONResponse(body, status_code=413, media_type="application/problem+json")
        await response(scope, receive, send)

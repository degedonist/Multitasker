import json
from collections.abc import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.database import async_session_factory
from app.models.idempotency import IdempotencyKey


class IdempotencyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
            return await call_next(request)

        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            return await call_next(request)

        async with async_session_factory() as db:
            result = await db.execute(
                __import__("sqlalchemy").select(IdempotencyKey).where(IdempotencyKey.key == idempotency_key)
            )
            existing = result.scalar_one_or_none()

            if existing:
                return JSONResponse(
                    status_code=existing.response_status,
                    content=existing.response_body,
                )

            response = await call_next(request)

            if response.status_code < 500:
                body = b""
                async for chunk in response.body_iterator:
                    body += chunk

                try:
                    body_json = json.loads(body)
                except (json.JSONDecodeError, UnicodeDecodeError):
                    body_json = {"raw": body.decode(errors="replace")}

                new_key = IdempotencyKey(
                    key=idempotency_key,
                    response_status=response.status_code,
                    response_body=body_json,
                )
                db.add(new_key)
                await db.commit()

                return JSONResponse(status_code=response.status_code, content=body_json)

            return response

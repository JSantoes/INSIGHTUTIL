"""
InsightUtil — Middlewares de Segurança (OWASP Top 10)

- SecurityHeadersMiddleware: CSP, HSTS, X-Frame-Options, X-Content-Type-Options,
  Referrer-Policy, Permissions-Policy.
- RateLimitMiddleware: proteção contra força bruta e DoS (OWASP A04 / A07).
- RequestSizeLimitMiddleware: bloqueia payloads abusivos (> 2 MB em APIs JSON).
"""

import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

MAX_API_BODY_BYTES = 2 * 1024 * 1024  # 2 MB

CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com data:; "
    "img-src 'self' data: blob:; "
    "connect-src 'self' ws: wss: http: https:; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


def get_client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()[:64]
    if request.client and request.client.host:
        return str(request.client.host)[:64]
    return "unknown"


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Aplica cabeçalhos defensivos recomendados pela OWASP em todas as respostas HTTP."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=()",
        )
        response.headers.setdefault("Content-Security-Policy", CSP_POLICY)
        response.headers.setdefault("X-XSS-Protection", "0")

        proto = request.headers.get("x-forwarded-proto") or request.url.scheme
        if proto == "https":
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Impede ataques de exaustão de memória por requisições JSON gigantes."""

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit():
            if int(content_length) > MAX_API_BODY_BYTES:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Payload excede o limite máximo permitido (2 MB)."},
                )
        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiter deslizante por IP e categoria de rota.
    Protege login/cadastro contra brute-force (OWASP A07) e API contra flood (A04).
    """

    def __init__(self, app):
        super().__init__(app)
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def _rule_for(self, path: str, method: str) -> tuple[str, int, int] | None:
        if method == "OPTIONS":
            return None
        if path in ("/auth/login", "/auth/register", "/auth/signup-instancia"):
            return ("auth_strict", 25, 60)
        if path == "/api/v1/hosts/registrar":
            return ("agent_reg", 40, 60)
        if path.startswith("/api/v1/") or path.startswith("/auth/"):
            return ("api_general", 360, 60)
        return None

    async def dispatch(self, request: Request, call_next):
        rule = self._rule_for(request.url.path, request.method)
        if rule is None:
            return await call_next(request)

        bucket_name, max_req, window_sec = rule
        ip = get_client_ip(request)
        key = f"{bucket_name}:{ip}"
        now = time.monotonic()
        cutoff = now - window_sec

        dq = self._buckets[key]
        while dq and dq[0] < cutoff:
            dq.popleft()

        if len(dq) >= max_req:
            retry_after = max(1, int(window_sec - (now - dq[0])))
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(retry_after)},
                content={
                    "detail": (
                        "Muitas requisições em sequência. "
                        f"Aguarde {retry_after}s antes de tentar novamente."
                    )
                },
            )

        dq.append(now)
        # Limpeza periódica para evitar crescimento ilimitado em memória
        if len(self._buckets) > 5000:
            stale = [k for k, v in self._buckets.items() if not v or v[-1] < cutoff]
            for k in stale[:2000]:
                self._buckets.pop(k, None)

        return await call_next(request)

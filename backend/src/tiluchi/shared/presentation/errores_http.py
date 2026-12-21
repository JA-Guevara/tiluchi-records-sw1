"""Traducción uniforme de errores de dominio a respuestas HTTP {codigo, mensaje}."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from tiluchi.shared.domain.errores import (
    ConflictError,
    DomainError,
    ExternalGatewayError,
    ForbiddenError,
    NotFoundError,
    ServiceUnavailableError,
    TooManyRequestsError,
    UnauthorizedError,
    ValidationError,
)

_MAPA_ESTADOS: dict[type[DomainError], int] = {
    ValidationError: 422,
    UnauthorizedError: 401,
    ForbiddenError: 403,
    NotFoundError: 404,
    ConflictError: 409,
    TooManyRequestsError: 429,
    ExternalGatewayError: 502,
    ServiceUnavailableError: 503,
}


def codigo_http_para(error: DomainError) -> int:
    for tipo, estado in _MAPA_ESTADOS.items():
        if isinstance(error, tipo):
            return estado
    return 400


def registrar_manejadores_error(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def manejar_error_dominio(_request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=codigo_http_para(exc),
            content={"codigo": exc.code, "mensaje": exc.message},
        )

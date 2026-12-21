"""Excepciones de dominio independientes del protocolo HTTP."""


class DomainError(Exception):
    def __init__(self, message: str, code: str = "DOMAIN_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class ValidationError(DomainError):
    def __init__(self, message: str, code: str = "VALIDATION_ERROR") -> None:
        super().__init__(message, code=code)


class NotFoundError(DomainError):
    def __init__(self, message: str, code: str = "NOT_FOUND") -> None:
        super().__init__(message, code=code)


class ConflictError(DomainError):
    def __init__(self, message: str, code: str = "CONFLICT") -> None:
        super().__init__(message, code=code)


class UnauthorizedError(DomainError):
    def __init__(self, message: str, code: str = "UNAUTHORIZED") -> None:
        super().__init__(message, code=code)


class ForbiddenError(DomainError):
    def __init__(self, message: str, code: str = "FORBIDDEN") -> None:
        super().__init__(message, code=code)


class TooManyRequestsError(DomainError):
    def __init__(self, message: str, code: str = "TOO_MANY_REQUESTS") -> None:
        super().__init__(message, code=code)


class ServiceUnavailableError(DomainError):
    def __init__(self, message: str, code: str = "SERVICE_UNAVAILABLE") -> None:
        super().__init__(message, code=code)


class ExternalGatewayError(DomainError):
    def __init__(self, message: str, code: str = "EXTERNAL_GATEWAY_ERROR") -> None:
        super().__init__(message, code=code)

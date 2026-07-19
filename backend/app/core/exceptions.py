from typing import Any, Optional


class AppException(Exception):
    def __init__(self, message: str, status_code: int = 500, details: Optional[dict[str, Any]] = None):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class NotFoundException(AppException):
    def __init__(self, entity: str, entity_id: Optional[str | int] = None):
        message = f"{entity} not found"
        if entity_id:
            message = f"{entity} with id {entity_id} not found"
        super().__init__(message=message, status_code=404)


class UnauthorizedException(AppException):
    def __init__(self, message: str = "Not authenticated"):
        super().__init__(message=message, status_code=401)


class ForbiddenException(AppException):
    def __init__(self, message: str = "Forbidden"):
        super().__init__(message=message, status_code=403)


class BadRequestException(AppException):
    def __init__(self, message: str = "Bad request"):
        super().__init__(message=message, status_code=400)


class ConflictException(AppException):
    def __init__(self, message: str):
        super().__init__(message=message, status_code=409)


class ValidationException(AppException):
    def __init__(self, message: str, details: Optional[dict[str, Any]] = None):
        super().__init__(message=message, status_code=422, details=details)

class AppException(Exception):
    def __init__(self, status_code: int, message: str, campo: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.campo = campo


class BusinessException(AppException):
    def __init__(self, message: str, campo: str | None = None):
        super().__init__(400, message, campo)


class ResourceNotFoundException(AppException):
    def __init__(self, message: str, campo: str | None = "id"):
        super().__init__(404, message, campo)


class UnauthorizedException(AppException):
    def __init__(self, message: str, campo: str | None = "credenciales"):
        super().__init__(401, message, campo)


class ForbiddenException(AppException):
    def __init__(self, message: str = "No tiene permisos suficientes para realizar esta operación", campo: str | None = "autorizacion"):
        super().__init__(403, message, campo)

class DomainError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class ValidationError(DomainError):
    def __init__(self, message: str):
        super().__init__(message, status_code=400)


class UnauthorizedError(DomainError):
    def __init__(self, message: str):
        super().__init__(message, status_code=401)


class ForbiddenError(DomainError):
    def __init__(self, message: str):
        super().__init__(message, status_code=403)


class NotFoundError(DomainError):
    def __init__(self, message: str):
        super().__init__(message, status_code=404)


class ConflictError(DomainError):
    def __init__(self, message: str):
        super().__init__(message, status_code=409)

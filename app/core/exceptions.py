"""Domain/application exceptions mapped to HTTP status codes in ``app.main``.

Services raise these instead of ``HTTPException`` so the business layer stays
independent of the web framework (Dependency Inversion / Low Coupling).
"""


class AppError(Exception):
    status_code: int = 400

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class BadRequestError(AppError):
    status_code = 400


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    """Business-rule violation (HTTP 409)."""

    status_code = 409


class AuthenticationError(AppError):
    status_code = 401


class PermissionDeniedError(AppError):
    status_code = 403

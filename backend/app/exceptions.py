"""Домендік қателер. Route ішінде емес, service ішінде көтеріледі."""


class DomainError(Exception):
    status_code = 400

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class UnauthorizedError(DomainError):
    """401: токен жоқ / жарамсыз / мерзімі өткен, логин-пароль қате."""
    status_code = 401


class ForbiddenError(DomainError):
    """403: аутентификация бар, бірақ рұқсат жоқ."""
    status_code = 403


class NotFoundError(DomainError):
    status_code = 404


class ConflictError(DomainError):
    status_code = 409


class BusinessRuleError(DomainError):
    status_code = 422

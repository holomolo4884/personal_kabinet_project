"""Доменные ошибки. Код нужен фронту, чтобы показать точное сообщение у поля."""


class DomainError(Exception):
    code: str = "domain_error"
    field: str | None = None

    def __init__(self, message: str, *, code: str | None = None, field: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if field:
            self.field = field


class BirthDateError(DomainError):
    code = "birth_date_invalid"
    field = "birth_date"


class TimezoneError(DomainError):
    code = "timezone_invalid"
    field = "timezone"


class InterestError(DomainError):
    code = "interest_invalid"
    field = "interests"

"""Доменные ошибки. Код нужен фронту, чтобы показать точное сообщение у поля."""


class DomainError(Exception):
    code: str = "domain_error"
    field: str | None = None
    status_code: int = 422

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


class DayError(DomainError):
    code = "day_invalid"
    field = "date"


class HabitError(DomainError):
    code = "habit_invalid"
    field = "habit"


class NotFoundError(DomainError):
    code = "not_found"
    status_code = 404


class NewsError(DomainError):
    code = "news_error"
    field = "news"


class FunError(DomainError):
    code = "fun_invalid"
    field = "fun"

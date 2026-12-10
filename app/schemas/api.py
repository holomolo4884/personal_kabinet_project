from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

ResetScope = Literal["deltas", "learning", "all"]


class ProfilePatch(BaseModel):
    display_name: str | None = Field(default=None, max_length=60)
    birth_date: str | None = None
    timezone: str | None = None
    news_lang: Literal["ru", "en"] | None = None
    selected_date: date | None = None


class InterestsPut(BaseModel):
    tags: list[str] = Field(default_factory=list, max_length=16)


class LayoutPatch(BaseModel):
    tiles: list[dict]


class ResetIn(BaseModel):
    scope: ResetScope = "deltas"


class ZodiacOut(BaseModel):
    key: str
    name_ru: str
    emoji: str
    period_ru: str


class ProfileOut(BaseModel):
    display_name: str
    birth_date: date | None
    age: int | None
    zodiac: ZodiacOut | None
    days_until_birthday: int | None
    timezone: str
    news_lang: str
    selected_date: date
    today: date
    tiles: list[dict]


class InterestOut(BaseModel):
    tag: str
    label: str
    emoji: str
    priority: float
    delta: float
    effective: float


class ParamsOut(BaseModel):
    values: dict[str, float]
    ranges: dict[str, tuple[float, float, float, str]]


class SourceOut(BaseModel):
    id: str
    name: str
    lang: str
    tags: list[str]
    enabled: bool
    last_status: str
    last_error: str | None
    last_fetch_at: datetime | None


class MetaOut(BaseModel):
    app_name: str
    version: str
    news_mode: str
    schema_version: str
    disclaimers: dict[str, str]
    demo: bool


class BootstrapOut(BaseModel):
    profile: ProfileOut
    interests: list[InterestOut]
    params: ParamsOut
    sources: list[SourceOut]
    meta: MetaOut

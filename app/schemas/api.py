from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

# Алиас, чтобы поле с именем `date` (FunDrawIn) не затеняло тип `date`:
# Pydantic вычисляет аннотации в namespace класса, где `date` уже равно дефолту None.
Date = date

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


class DayCellOut(BaseModel):
    day: date
    scheduled: bool
    done: bool
    future: bool


class HabitDayOut(BaseModel):
    id: int
    title: str
    emoji: str
    color: str
    weekdays: list[int]
    schedule_label: str
    scheduled: bool
    done: bool
    streak: int
    best_streak: int
    completed_30: int
    scheduled_30: int
    rate_30: float
    recent: list[DayCellOut]


class DaySummaryOut(BaseModel):
    scheduled: int
    done: int
    rate: float


class DayOut(BaseModel):
    selected_date: date
    today: date
    is_future: bool
    habits: list[HabitDayOut]
    summary: DaySummaryOut


class HistoryCellOut(BaseModel):
    day: date
    scheduled: int
    done: int
    future: bool


class HabitStatsOut(BaseModel):
    id: int
    title: str
    emoji: str
    color: str
    completed: int
    scheduled: int
    rate: float
    best_streak: int


class HistoryOut(BaseModel):
    date_from: date
    date_to: date
    today: date
    cells: list[HistoryCellOut]
    habits: list[HabitStatsOut]


class HabitCreate(BaseModel):
    title: str = Field(max_length=200)
    emoji: str = "✅"
    color: str = "emerald"
    weekdays: list[int] = Field(default_factory=lambda: [0, 1, 2, 3, 4, 5, 6])


class HabitPatch(BaseModel):
    title: str | None = None
    emoji: str | None = None
    color: str | None = None
    weekdays: list[int] | None = None


class HabitLogPut(BaseModel):
    date: date
    done: bool = True


class ReorderIn(BaseModel):
    ids: list[int] = Field(default_factory=list)


class SignalIn(BaseModel):
    signal: Literal["interesting", "not_interesting"]


class TarotCardOut(BaseModel):
    index: int
    key: str
    name_ru: str
    emoji: str
    meaning: str


class HoroscopeOut(BaseModel):
    sign: ZodiacOut | None
    text: str


class FunDayOut(BaseModel):
    day: date
    is_future: bool
    horoscope: HoroscopeOut
    setup: str
    tarot_day: TarotCardOut | None
    tarot_free: TarotCardOut | None
    dice_face: int | None
    disclaimer: str


class FunDrawIn(BaseModel):
    kind: Literal["tarot_day", "tarot_free", "dice"]
    date: Date | None = None

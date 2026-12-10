"""Раскладка плиток по умолчанию. Хранится в профиле, меняется пользователем."""

from typing import TypedDict


class Tile(TypedDict):
    id: str
    title: str
    visible: bool
    span: int  # колонок в 12-колоночной сетке


DEFAULT_TILES: list[Tile] = [
    {"id": "profile", "title": "Профиль", "visible": True, "span": 4},
    {"id": "calendar", "title": "Календарь", "visible": True, "span": 4},
    {"id": "habits", "title": "Привычки", "visible": True, "span": 4},
    {"id": "news", "title": "Новости", "visible": True, "span": 8},
    {"id": "entertainment", "title": "Развлечения", "visible": True, "span": 4},
    {"id": "adaptation", "title": "Адаптация подборки", "visible": True, "span": 12},
]


def default_tiles() -> list[Tile]:
    return [
        Tile(id=t["id"], title=t["title"], visible=t["visible"], span=t["span"])
        for t in DEFAULT_TILES
    ]

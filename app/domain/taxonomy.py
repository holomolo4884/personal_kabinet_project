"""Справочник интересов: ключи для ранжирования и стеммы для матчинга.

YAML валидируется при загрузке. Битый файл — ошибка конфигурации, а не ввода
пользователя, поэтому поднимаем RuntimeError, а не DomainError (тот уходит в 422).
"""

from functools import lru_cache
from pathlib import Path
from typing import TypedDict

import yaml

from app.domain.errors import InterestError

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
MAX_INTERESTS = 8


class TaxonomyError(RuntimeError):
    """Повреждён data/taxonomy.yaml — ошибка данных проекта, не пользователя."""


class Topic(TypedDict):
    key: str
    label: str
    emoji: str
    keywords: list[str]


def _require_str(item: dict, field: str, where: str) -> str:
    value = item.get(field)
    if not isinstance(value, str) or not value.strip():
        raise TaxonomyError(f"{where}: поле '{field}' должно быть непустой строкой")
    return value.strip()


def _parse_topic(item: object, index: int) -> Topic:
    where = f"taxonomy.yaml topics[{index}]"
    if not isinstance(item, dict):
        raise TaxonomyError(f"{where}: ожидался объект")

    key = _require_str(item, "key", where)
    label = _require_str(item, "label", where)
    emoji = _require_str(item, "emoji", where)

    raw_keywords = item.get("keywords")
    if not isinstance(raw_keywords, list) or not raw_keywords:
        raise TaxonomyError(f"{where}: 'keywords' должен быть непустым списком")

    keywords: list[str] = []
    for stem in raw_keywords:
        if not isinstance(stem, str) or not stem.strip():
            raise TaxonomyError(f"{where}: стемма должна быть непустой строкой")
        keywords.append(stem.strip().lower())

    return Topic(key=key.lower(), label=label, emoji=emoji, keywords=keywords)


@lru_cache(maxsize=1)
def topics() -> dict[str, Topic]:
    path = DATA_DIR / "taxonomy.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    items = raw.get("topics") if isinstance(raw, dict) else None
    if not isinstance(items, list) or not items:
        raise TaxonomyError("taxonomy.yaml: ожидается непустой список 'topics'")

    result: dict[str, Topic] = {}
    for index, item in enumerate(items):
        topic = _parse_topic(item, index)
        if topic["key"] in result:
            raise TaxonomyError(f"taxonomy.yaml: дубликат темы '{topic['key']}'")
        result[topic["key"]] = topic
    return result


def validate_interests(tags: list[str]) -> list[str]:
    known = topics()
    cleaned: list[str] = []
    for tag in tags:
        norm = tag.strip().lower()
        if norm not in known:
            raise InterestError(f"Неизвестный интерес: {tag}")
        if norm not in cleaned:
            cleaned.append(norm)
    if len(cleaned) > MAX_INTERESTS:
        raise InterestError(f"Не больше {MAX_INTERESTS} интересов")
    return cleaned

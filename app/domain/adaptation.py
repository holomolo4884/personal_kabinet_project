"""Параметры адаптации: дефолты и границы. Значения вынесены на слайдеры в UI.

Приор (заявленные интересы) и дельта (обученное) хранятся РАЗДЕЛЬНО:
удаление интереса обнуляет приор, но сохраняет выученную дельту.
"""

from dataclasses import asdict, dataclass

DELTA_CLAMP = 1.5
WEIGHT_MIN, WEIGHT_MAX = 0.0, 3.0


@dataclass(frozen=True, slots=True)
class AdaptParams:
    eta: float = 1.0
    freshness_half_life_h: float = 24.0
    delta_half_life_days: float = 14.0
    source_weight: float = 0.6
    diversity_penalty: float = 0.35
    exploration_epsilon: float = 0.12

    def as_dict(self) -> dict[str, float]:
        return asdict(self)


# Поля слайдеров: (min, max, шаг, подпись)
PARAM_RANGES: dict[str, tuple[float, float, float, str]] = {
    "eta": (0.2, 2.0, 0.1, "Шаг обучения η"),
    "freshness_half_life_h": (6.0, 72.0, 1.0, "Полупериод свежести, ч"),
    "delta_half_life_days": (3.0, 60.0, 1.0, "Полупериод затухания оценок, дн"),
    "source_weight": (0.0, 1.5, 0.05, "Вес источника"),
    "diversity_penalty": (0.0, 1.0, 0.05, "Штраф однообразия"),
    "exploration_epsilon": (0.0, 0.3, 0.02, "Доля исследования ε"),
}

# Сигнал -> (дельта тега, дельта источника)
SIGNAL_DELTAS: dict[str, tuple[float, float]] = {
    "like": (0.15, 0.05),
    "dislike": (-0.25, -0.10),
    "click": (0.05, 0.02),
    "hide_source": (0.0, -0.50),
}


def effective_weight(priority: float, delta: float) -> float:
    return max(WEIGHT_MIN, min(WEIGHT_MAX, priority + delta))


def clamp_delta(value: float) -> float:
    return max(-DELTA_CLAMP, min(DELTA_CLAMP, value))


@dataclass(frozen=True)
class SignalConfig:
    """Настройки для типа сигнала."""

    name: str
    weight_delta: float  # как меняется вес интереса
    description: str


SIGNALS = {
    "interesting": SignalConfig(
        name="Интересно",
        weight_delta=0.15,
        description="Увеличивает вес совпадающих тегов",
    ),
    "not_interesting": SignalConfig(
        name="Не интересно",
        weight_delta=-0.25,
        description="Уменьшает вес совпадающих тегов",
    ),
    "hide": SignalConfig(
        name="Скрыть источник",
        weight_delta=-0.5,
        description="Сильно понижает вес источника",
    ),
}


def get_signal_config(signal_type: str) -> SignalConfig | None:
    """Возвращает конфигурацию сигнала или None, если неизвестный тип."""
    return SIGNALS.get(signal_type)

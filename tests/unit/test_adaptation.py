import pytest

from app.domain.adaptation import clamp_delta, effective_weight


@pytest.mark.parametrize(
    ("priority", "delta", "expected"),
    [(1.0, 0.0, 1.0), (1.0, 0.5, 1.5), (0.0, 0.4, 0.4), (0.0, -0.9, 0.0), (2.5, 1.4, 3.0)],
)
def test_effective_weight(priority: float, delta: float, expected: float) -> None:
    assert effective_weight(priority, delta) == pytest.approx(expected)


def test_delta_clamp() -> None:
    assert clamp_delta(9.0) == 1.5
    assert clamp_delta(-9.0) == -1.5
    assert clamp_delta(0.3) == 0.3

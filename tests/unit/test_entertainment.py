"""Юнит-тесты развлекательного домена: детерминизм, диапазоны, правила повторов."""

from datetime import date, timedelta

from app.domain import entertainment as fun
from app.domain.zodiac import SIGNS

DAY = date(2026, 12, 10)


class TestDailyTarot:
    def test_deterministic_for_sign_and_day(self) -> None:
        a = fun.daily_tarot_card("aries", DAY)
        b = fun.daily_tarot_card("aries", DAY)
        assert a.index == b.index
        assert a is b or a == b

    def test_all_signs_covered(self) -> None:
        for key in SIGNS:
            card = fun.daily_tarot_card(key, DAY)
            assert 0 <= card.index < len(fun.TAROT_CARDS)

    def test_different_day_can_differ(self) -> None:
        """Проверяем, что функция зависит от даты (не статична): 7 дней подряд — не все одинаковы."""
        indices = [
            fun.daily_tarot_card("aries", DAY + timedelta(days=i)).index
            for i in range(7)
        ]
        assert len(set(indices)) > 1


class TestRandomTarot:
    def test_index_in_range_and_seed_length(self) -> None:
        for _ in range(50):
            card, seed = fun.random_tarot_card()
            assert 0 <= card.index < len(fun.TAROT_CARDS)
            assert len(seed) == 16

    def test_free_and_daily_are_independent(self) -> None:
        """Свободный расклад не обязан совпадать с «картой дня» — проверяем только диапазон."""
        card, _ = fun.random_tarot_card()
        assert card in fun.TAROT_CARDS


class TestDice:
    def test_face_in_range(self) -> None:
        for _ in range(50):
            face, seed = fun.random_dice_roll()
            assert 1 <= face <= 6
            assert len(seed) == 16

    def test_die_face_mapping(self) -> None:
        assert [fun.die_face_by_value(v) for v in range(1, 7)] == list(fun.DIE_FACES)
        # Обёртка за пределами диапазона (защита от битых данных в БД).
        assert fun.die_face_by_value(99) in fun.DIE_FACES


class TestSetup:
    def test_stable_for_day(self) -> None:
        assert fun.setup_for(DAY) == fun.SETUP_TEXTS[DAY.toordinal() % len(fun.SETUP_TEXTS)]

    def test_changes_between_days(self) -> None:
        values = [fun.setup_for(DAY + timedelta(days=i)) for i in range(7)]
        assert len(set(values)) > 1


class TestHoroscope:
    def test_variant_rotates_with_day(self) -> None:
        variants = fun.HOROSCOPES["aries"]
        for i in range(4):
            day = DAY + timedelta(days=i)
            assert fun.horoscope_for("aries", day) == variants[day.toordinal() % 4]

    def test_all_signs_have_variants(self) -> None:
        for key in SIGNS:
            text = fun.horoscope_for(key, DAY)
            assert text

    def test_unknown_sign_returns_none(self) -> None:
        assert fun.horoscope_for("guest", DAY) is None
        assert fun.horoscope_for("nonexistent", DAY) is None


class TestCardByIndex:
    def test_wraps(self) -> None:
        assert fun.card_by_index(999).index == 999 % len(fun.TAROT_CARDS)

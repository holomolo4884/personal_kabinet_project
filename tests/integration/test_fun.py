"""Интеграционные тесты развлечений: правила повторов, привязка к дню, изоляция."""

from datetime import date, timedelta

from httpx import AsyncClient


async def _today(client: AsyncClient) -> date:
    boot = await client.get("/api/bootstrap")
    return date.fromisoformat(boot.json()["profile"]["today"])


async def test_fun_day_empty_before_action(client: AsyncClient) -> None:
    """Результаты появляются только после явного действия (требование задания)."""
    await client.get("/api/bootstrap")
    body = (await client.get("/api/fun/day")).json()
    assert body["tarot_day"] is None
    assert body["tarot_free"] is None
    assert body["dice_face"] is None
    assert body["setup"]  # установка дня — всегда
    assert body["horoscope"]["text"] == ""  # гость без даты рождения
    assert body["horoscope"]["sign"] is None
    assert body["disclaimer"]


async def test_tarot_day_is_deterministic(client: AsyncClient) -> None:
    today = (await _today(client)).isoformat()
    r1 = await client.post("/api/fun/draw", json={"kind": "tarot_day", "date": today})
    r2 = await client.post("/api/fun/draw", json={"kind": "tarot_day", "date": today})
    assert r1.status_code == 200
    assert r1.json()["tarot_day"]["index"] == r2.json()["tarot_day"]["index"]
    # Повторный GET даёт тот же результат.
    again = (await client.get(f"/api/fun/day?date={today}")).json()
    assert again["tarot_day"]["index"] == r1.json()["tarot_day"]["index"]


async def test_dice_roll_saved_and_replaced(client: AsyncClient) -> None:
    today = (await _today(client)).isoformat()
    r1 = await client.post("/api/fun/draw", json={"kind": "dice", "date": today})
    face1 = r1.json()["dice_face"]
    assert 1 <= face1 <= 6
    # Сохранено на день: GET возвращает тот же бросок.
    assert (await client.get(f"/api/fun/day?date={today}")).json()["dice_face"] == face1
    # Явное повторное действие заменяет результат.
    r2 = await client.post("/api/fun/draw", json={"kind": "dice", "date": today})
    assert 1 <= r2.json()["dice_face"] <= 6
    assert (await client.get(f"/api/fun/day?date={today}")).json()["dice_face"] == r2.json()[
        "dice_face"
    ]


async def test_free_tarot_draw(client: AsyncClient) -> None:
    today = (await _today(client)).isoformat()
    r = await client.post("/api/fun/draw", json={"kind": "tarot_free", "date": today})
    assert r.status_code == 200
    card = r.json()["tarot_free"]
    assert 0 <= card["index"] < 22
    assert card["name_ru"] and card["meaning"]


async def test_future_draw_rejected(client: AsyncClient) -> None:
    today = await _today(client)
    tomorrow = (today + timedelta(days=1)).isoformat()
    r = await client.post("/api/fun/draw", json={"kind": "dice", "date": tomorrow})
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "fun_day_future"
    # Сам день будущего посмотреть можно (is_future=True), но без результата.
    view = (await client.get(f"/api/fun/day?date={tomorrow}")).json()
    assert view["is_future"] is True
    assert view["dice_face"] is None


async def test_unknown_kind_rejected(client: AsyncClient) -> None:
    r = await client.post("/api/fun/draw", json={"kind": "astrology"})
    assert r.status_code == 422


async def test_results_are_bound_to_day(client: AsyncClient) -> None:
    """Смена выбранного дня показывает результаты этого дня (требование задания)."""
    today = await _today(client)
    yesterday = (today - timedelta(days=1)).isoformat()
    today_s = today.isoformat()

    await client.post("/api/fun/draw", json={"kind": "dice", "date": today_s})
    await client.post("/api/fun/draw", json={"kind": "dice", "date": yesterday})

    r_today = (await client.get(f"/api/fun/day?date={today_s}")).json()
    r_yest = (await client.get(f"/api/fun/day?date={yesterday}")).json()
    assert r_today["dice_face"] is not None
    assert r_yest["dice_face"] is not None


async def test_horoscope_after_birth_date(client: AsyncClient) -> None:
    await client.patch("/api/profile", json={"birth_date": "1995-03-25"})  # Овен
    today = (await _today(client)).isoformat()
    body = (await client.get(f"/api/fun/day?date={today}")).json()
    assert body["horoscope"]["sign"]["key"] == "aries"
    assert body["horoscope"]["text"]


async def test_fun_isolated_between_visitors(
    client: AsyncClient, other_client: AsyncClient
) -> None:
    today = (await _today(client)).isoformat()
    r = await client.post("/api/fun/draw", json={"kind": "tarot_day", "date": today})
    assert r.status_code == 200
    other = (await other_client.get(f"/api/fun/day?date={today}")).json()
    assert other["tarot_day"] is None

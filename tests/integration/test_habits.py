from datetime import date, timedelta

from fastapi import FastAPI
from httpx import AsyncClient


async def _today(client: AsyncClient) -> date:
    boot = await client.get("/api/bootstrap")
    return date.fromisoformat(boot.json()["profile"]["today"])


async def _create(client: AsyncClient, title: str = "Зарядка") -> int:
    r = await client.post("/api/habits", json={"title": title, "weekdays": [0, 1, 2, 3, 4, 5, 6]})
    assert r.status_code == 200
    return int(r.json()["id"])


async def test_create_and_see_in_day(client: AsyncClient) -> None:
    await _today(client)
    habit_id = await _create(client)
    day = (await client.get("/api/day")).json()
    assert [h["id"] for h in day["habits"]] == [habit_id]
    assert day["habits"][0]["done"] is False
    assert day["summary"]["scheduled"] == 1


async def test_mark_is_bound_to_selected_day(client: AsyncClient) -> None:
    """Ключевое требование: смена дня показывает свои отметки."""
    today = await _today(client)
    habit_id = await _create(client)
    yesterday = (today - timedelta(days=1)).isoformat()

    r = await client.put(
        f"/api/habits/{habit_id}/log", json={"date": today.isoformat(), "done": True}
    )
    assert r.status_code == 200
    assert r.json()["habits"][0]["done"] is True
    assert r.json()["habits"][0]["streak"] == 1

    await client.patch("/api/profile", json={"selected_date": yesterday})
    other = (await client.get("/api/day")).json()
    assert other["selected_date"] == yesterday
    assert other["habits"][0]["done"] is False

    await client.patch("/api/profile", json={"selected_date": today.isoformat()})
    back = (await client.get("/api/day")).json()
    assert back["habits"][0]["done"] is True


async def test_mark_survives_reload(client: AsyncClient) -> None:
    today = await _today(client)
    habit_id = await _create(client)
    await client.put(f"/api/habits/{habit_id}/log", json={"date": today.isoformat(), "done": True})
    again = (await client.get("/api/day")).json()
    assert again["habits"][0]["done"] is True


async def test_unmark(client: AsyncClient) -> None:
    today = await _today(client)
    habit_id = await _create(client)
    await client.put(f"/api/habits/{habit_id}/log", json={"date": today.isoformat(), "done": True})
    r = await client.put(
        f"/api/habits/{habit_id}/log", json={"date": today.isoformat(), "done": False}
    )
    assert r.json()["habits"][0]["done"] is False
    assert r.json()["habits"][0]["streak"] == 0


async def test_future_mark_rejected(client: AsyncClient) -> None:
    today = await _today(client)
    habit_id = await _create(client)
    tomorrow = (today + timedelta(days=1)).isoformat()
    r = await client.put(f"/api/habits/{habit_id}/log", json={"date": tomorrow, "done": True})
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "habit_log_future"


async def test_backfill_past_allowed(client: AsyncClient) -> None:
    today = await _today(client)
    habit_id = await _create(client)
    past = (today - timedelta(days=5)).isoformat()
    r = await client.put(f"/api/habits/{habit_id}/log", json={"date": past, "done": True})
    assert r.status_code == 200
    assert r.json()["habits"][0]["done"] is True


async def test_other_visitor_cannot_touch_habit(
    client: AsyncClient, other_client: AsyncClient
) -> None:
    today = await _today(client)
    habit_id = await _create(client)
    await other_client.get("/api/bootstrap")
    r = await other_client.put(
        f"/api/habits/{habit_id}/log", json={"date": today.isoformat(), "done": True}
    )
    assert r.status_code == 404
    assert (await other_client.delete(f"/api/habits/{habit_id}")).status_code == 404


async def test_delete_removes_habit_and_logs(client: AsyncClient, app: FastAPI) -> None:
    from sqlalchemy import func, select

    from app.models import HabitLog

    today = await _today(client)
    habit_id = await _create(client)
    await client.put(f"/api/habits/{habit_id}/log", json={"date": today.isoformat(), "done": True})

    assert (await client.delete(f"/api/habits/{habit_id}")).status_code == 200
    assert (await client.get("/api/day")).json()["habits"] == []

    db = app.state.db
    async for session in db.session():
        count = await session.scalar(
            select(func.count()).select_from(HabitLog).where(HabitLog.habit_id == habit_id)
        )
        assert count == 0  # каскад сработал
        break


async def test_history_cells_and_stats(client: AsyncClient) -> None:
    today = await _today(client)
    habit_id = await _create(client)
    await client.put(f"/api/habits/{habit_id}/log", json={"date": today.isoformat(), "done": True})
    start = (today - timedelta(days=29)).isoformat()
    r = await client.get(f"/api/history?date_from={start}&date_to={today.isoformat()}")
    assert r.status_code == 200
    body = r.json()
    assert len(body["cells"]) == 30
    assert body["cells"][-1]["done"] == 1
    assert body["habits"][0]["completed"] == 1


async def test_history_range_validated(client: AsyncClient) -> None:
    today = await _today(client)
    start = (today - timedelta(days=500)).isoformat()
    r = await client.get(f"/api/history?date_from={start}&date_to={today.isoformat()}")
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "history_range_long"


async def test_empty_title_rejected(client: AsyncClient) -> None:
    await _today(client)
    r = await client.post("/api/habits", json={"title": "   "})
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "habit_title_required"


async def test_reorder(client: AsyncClient) -> None:
    await _today(client)
    first = await _create(client, "Первая")
    second = await _create(client, "Вторая")
    await client.post("/api/habits/reorder", json={"ids": [second, first]})
    day = (await client.get("/api/day")).json()
    assert [h["id"] for h in day["habits"]] == [second, first]

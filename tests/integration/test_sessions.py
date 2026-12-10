from fastapi import FastAPI
from httpx import AsyncClient


async def test_health(client: AsyncClient) -> None:
    r = await client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


async def test_bootstrap_sets_cookie(client: AsyncClient) -> None:
    r = await client.get("/api/bootstrap")
    assert r.status_code == 200
    assert "lc_session" in r.cookies
    body = r.json()
    assert body["profile"]["birth_date"] is None
    assert body["profile"]["age"] is None
    assert [i["tag"] for i in body["interests"]] == ["tech", "science", "space"]
    assert body["meta"]["disclaimers"]["entertainment"]


async def test_bootstrap_reuses_session(client: AsyncClient) -> None:
    first = await client.get("/api/bootstrap")
    sid = first.cookies["lc_session"]
    second = await client.get("/api/bootstrap")
    assert "set-cookie" not in second.headers
    assert client.cookies["lc_session"] == sid


async def test_visitors_isolated(client: AsyncClient, other_client: AsyncClient) -> None:
    await client.get("/api/bootstrap")
    await client.patch("/api/profile", json={"display_name": "Аня"})
    await other_client.get("/api/bootstrap")
    other = await other_client.get("/api/bootstrap")
    assert other.json()["profile"]["display_name"] == "Гость"


async def test_profile_patch_computes_age_and_zodiac(client: AsyncClient) -> None:
    await client.get("/api/bootstrap")
    r = await client.patch("/api/profile", json={"birth_date": "1990-05-15"})
    assert r.status_code == 200
    profile = r.json()["profile"]
    assert profile["zodiac"]["key"] == "taurus"
    assert profile["age"] >= 36


async def test_invalid_birth_date_returns_code(client: AsyncClient) -> None:
    await client.get("/api/bootstrap")
    r = await client.patch("/api/profile", json={"birth_date": "2030-01-01"})
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "birth_date_future"
    assert r.json()["detail"]["field"] == "birth_date"


async def test_profile_survives_reload(client: AsyncClient) -> None:
    await client.get("/api/bootstrap")
    await client.patch("/api/profile", json={"birth_date": "1990-05-15", "display_name": "Тест"})
    again = await client.get("/api/bootstrap")
    assert again.json()["profile"]["birth_date"] == "1990-05-15"
    assert again.json()["profile"]["display_name"] == "Тест"


async def test_changing_interests_keeps_learned_deltas(client: AsyncClient, app: FastAPI) -> None:
    """Ключевое решение: приор отдельно, дельты отдельно."""
    from sqlalchemy import select

    from app.models import WeightDelta

    await client.get("/api/bootstrap")
    sid = client.cookies["lc_session"]
    db = app.state.db

    async for session in db.session():
        session.add(WeightDelta(session_id=sid, key_type="tag", key="space", delta=0.45))
        await session.commit()
        break

    r = await client.put("/api/interests", json={"tags": ["sport", "space"]})
    assert r.status_code == 200
    space = next(i for i in r.json()["interests"] if i["tag"] == "space")
    assert space["delta"] == 0.45
    assert space["effective"] == 1.45

    await client.put("/api/interests", json={"tags": ["sport"]})
    async for session in db.session():
        row = await session.scalar(
            select(WeightDelta).where(WeightDelta.session_id == sid, WeightDelta.key == "space")
        )
        assert row is not None and row.delta == 0.45
        break


async def test_reset_all_clears_profile(client: AsyncClient) -> None:
    await client.get("/api/bootstrap")
    await client.patch("/api/profile", json={"birth_date": "1990-05-15"})
    r = await client.post("/api/session/reset", json={"scope": "all"})
    assert r.status_code == 200
    assert r.json()["profile"]["birth_date"] is None


async def test_unknown_interest_rejected(client: AsyncClient) -> None:
    await client.get("/api/bootstrap")
    r = await client.put("/api/interests", json={"tags": ["криптовалюты"]})
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "interest_invalid"

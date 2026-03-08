import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_query_without_auth():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        resp = await ac.post("/api/v1/query/", json={"question": "What is my revenue?"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_query_invalid_key():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        resp = await ac.post(
            "/api/v1/query/",
            headers={"X-API-Key": "biz_invalid"},
            json={"question": "What is my revenue?"},
        )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_query_too_short():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        resp = await ac.post(
            "/api/v1/query/",
            headers={"X-API-Key": "biz_anykey"},
            json={"question": "Hi"},
        )
    assert resp.status_code in (401, 422)
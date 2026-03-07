from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def app_client(monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    from app import main

    monkeypatch.setattr(main, "initialize_db", lambda: None)

    async def fake_init_pg_db() -> None:
        return None

    async def fake_close_pg_db() -> None:
        return None

    monkeypatch.setattr(main, "init_pg_db", fake_init_pg_db)
    monkeypatch.setattr(main, "close_pg_db", fake_close_pg_db)
    monkeypatch.setattr(main, "close_db", lambda: None)

    with TestClient(main.app) as client:
        yield client

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import service
from app.db import Base, get_session
from app.main import app, get_clock

# A fixed "now": Monday 09:00. Tests book on Tuesday 2030-01-08.
NOW = datetime(2030, 1, 7, 9, 0)
DAY = "2030-01-08"


@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, expire_on_commit=False)
    with TestSession() as session:
        service.seed_rooms(session)

    def override():
        with TestSession() as session:
            yield session

    app.dependency_overrides[get_session] = override
    app.dependency_overrides[get_clock] = lambda: (lambda: NOW)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def book(client):
    def _book(start: str, end: str, room_id: int = 1, day: str = DAY, **extra):
        payload = {
            "room_id": room_id,
            "title": "Standup",
            "organizer": "Arsen",
            "starts_at": f"{day}T{start}",
            "ends_at": f"{day}T{end}",
            **extra,
        }
        return client.post("/api/bookings", json=payload)

    return _book

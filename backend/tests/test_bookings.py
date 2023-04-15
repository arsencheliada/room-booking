import pytest

from tests.conftest import DAY


def test_rooms_are_seeded(client):
    rooms = client.get("/api/rooms").json()
    assert len(rooms) == 5
    assert rooms[-1]["equipment"] == ["projector", "video", "microphone"]


def test_min_capacity_filter(client):
    names = [r["name"] for r in client.get("/api/rooms?min_capacity=10").json()]
    assert names == ["Odesa", "Dnipro"]


def test_create_booking(book):
    response = book("10:00", "11:00")
    assert response.status_code == 201
    assert response.json()["starts_at"] == f"{DAY}T10:00:00"


@pytest.mark.parametrize(
    ("start", "end"),
    [("10:00", "11:00"), ("10:30", "10:45"), ("09:30", "10:15"), ("10:45", "12:00"), ("09:00", "12:00")],
)
def test_overlaps_are_rejected(book, start, end):
    assert book("10:00", "11:00").status_code == 201
    response = book(start, end)
    assert response.status_code == 409
    assert "10:00–11:00" in response.json()["detail"]


def test_back_to_back_is_allowed(book):
    assert book("10:00", "11:00").status_code == 201
    assert book("11:00", "12:00").status_code == 201
    assert book("09:00", "10:00").status_code == 201


def test_same_time_other_room_is_allowed(book):
    assert book("10:00", "11:00", room_id=1).status_code == 201
    assert book("10:00", "11:00", room_id=2).status_code == 201


@pytest.mark.parametrize(
    ("start", "end", "day", "message"),
    [
        ("11:00", "10:00", DAY, "End must be after start"),
        ("08:00", "08:30", "2030-01-07", "past"),
        ("07:00", "08:30", DAY, "between"),
        ("19:00", "20:30", DAY, "between"),
        ("10:10", "11:00", DAY, "grid"),
        ("09:00", "14:00", DAY, "at most 4 hours"),
        ("10:00", "11:00", "2030-01-12", "weekends"),
    ],
)
def test_rules(book, start, end, day, message):
    response = book(start, end, day=day)
    assert response.status_code == 422
    assert message in response.json()["detail"]


def test_timezone_offsets_are_rejected(book):
    assert book("10:00+02:00", "11:00+02:00").status_code == 422


def test_unknown_room(book):
    assert book("10:00", "11:00", room_id=999).status_code == 404


def test_free_rooms_filter(client, book):
    book("10:00", "11:00", room_id=1)
    free = client.get(f"/api/rooms?free_from={DAY}T10:30&free_to={DAY}T11:30").json()
    assert 1 not in [room["id"] for room in free]
    assert len(free) == 4


def test_day_listing_and_cancel(client, book):
    booking_id = book("10:00", "11:00").json()["id"]
    book("10:00", "11:00", day="2030-01-09")
    assert [b["id"] for b in client.get(f"/api/bookings?day={DAY}").json()] == [booking_id]
    assert client.delete(f"/api/bookings/{booking_id}").status_code == 204
    assert client.get(f"/api/bookings?day={DAY}").json() == []
    assert book("10:00", "11:00").status_code == 201

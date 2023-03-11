from datetime import date, datetime, time, timedelta

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from .models import Booking, Room
from .rules import check_booking_window
from .schemas import BookingCreate

SEED_ROOMS = [
    ("Kyiv", 4, 1, "tv"),
    ("Lviv", 8, 1, "tv,whiteboard"),
    ("Odesa", 12, 2, "projector,whiteboard,video"),
    ("Kharkiv", 2, 2, ""),
    ("Dnipro", 20, 3, "projector,video,microphone"),
]


class RoomNotFoundError(Exception):
    pass


class BookingConflictError(Exception):
    def __init__(self, conflicting: Booking) -> None:
        super().__init__("Room is already booked")
        self.conflicting = conflicting


def seed_rooms(session: Session) -> None:
    if session.scalar(select(Room.id).limit(1)) is None:
        session.add_all(Room(name=n, capacity=c, floor=f, equipment=e) for n, c, f, e in SEED_ROOMS)
        session.commit()


def _overlapping(starts_at: datetime, ends_at: datetime) -> Select:
    # Two intervals [a, b) and [c, d) overlap when a < d and c < b. Touching edges do not count.
    return select(Booking).where(Booking.starts_at < ends_at, Booking.ends_at > starts_at)


def list_rooms(
    session: Session, min_capacity: int = 0, free_from: datetime | None = None, free_to: datetime | None = None
) -> list[Room]:
    query = select(Room).where(Room.capacity >= min_capacity).order_by(Room.capacity, Room.name)
    if free_from and free_to:
        busy = _overlapping(free_from, free_to).with_only_columns(Booking.room_id)
        query = query.where(Room.id.not_in(busy))
    return list(session.scalars(query))


def bookings_for_day(session: Session, day: date, room_id: int | None = None) -> list[Booking]:
    start = datetime.combine(day, time.min)
    query = _overlapping(start, start + timedelta(days=1)).order_by(Booking.starts_at)
    if room_id is not None:
        query = query.where(Booking.room_id == room_id)
    return list(session.scalars(query))


def create_booking(session: Session, data: BookingCreate, now: datetime) -> Booking:
    check_booking_window(data.starts_at, data.ends_at, now)
    # Lock the room row (Postgres) so two concurrent requests cannot both pass the overlap check.
    room = session.scalar(select(Room).where(Room.id == data.room_id).with_for_update())
    if room is None:
        raise RoomNotFoundError(data.room_id)
    conflict = session.scalar(_overlapping(data.starts_at, data.ends_at).where(Booking.room_id == room.id))
    if conflict is not None:
        raise BookingConflictError(conflict)
    booking = Booking(**data.model_dump())
    session.add(booking)
    session.commit()
    return booking

import os
from collections.abc import Callable
from datetime import date, datetime

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from . import service
from .db import Base, SessionLocal, engine, get_session
from .models import Booking
from .rules import CLOSE_AT, MAX_DURATION, OPEN_AT, SLOT_MINUTES, RuleViolation
from .schemas import BookingCreate, BookingOut, RoomOut

Base.metadata.create_all(engine)
with SessionLocal() as _session:
    service.seed_rooms(_session)

app = FastAPI(title="Room Booking", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_clock() -> Callable[[], datetime]:
    return datetime.now


@app.get("/api/rules")
def rules() -> dict:
    return {
        "open_at": OPEN_AT.strftime("%H:%M"),
        "close_at": CLOSE_AT.strftime("%H:%M"),
        "slot_minutes": SLOT_MINUTES,
        "max_hours": MAX_DURATION.seconds // 3600,
    }


@app.get("/api/rooms", response_model=list[RoomOut])
def list_rooms(
    min_capacity: int = Query(0, ge=0),
    free_from: datetime | None = None,
    free_to: datetime | None = None,
    session: Session = Depends(get_session),
):
    return service.list_rooms(session, min_capacity, free_from, free_to)


@app.get("/api/bookings", response_model=list[BookingOut])
def list_bookings(day: date, room_id: int | None = None, session: Session = Depends(get_session)):
    return service.bookings_for_day(session, day, room_id)


@app.post("/api/bookings", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    data: BookingCreate,
    session: Session = Depends(get_session),
    clock: Callable[[], datetime] = Depends(get_clock),
):
    try:
        return service.create_booking(session, data, now=clock())
    except RuleViolation as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error))
    except service.RoomNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Room not found")
    except service.BookingConflictError as error:
        c = error.conflicting
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Room is taken {c.starts_at:%H:%M}–{c.ends_at:%H:%M} by {c.organizer} ({c.title}).",
        )


@app.delete("/api/bookings/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_booking(booking_id: int, session: Session = Depends(get_session)):
    booking = session.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    session.delete(booking)
    session.commit()

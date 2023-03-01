from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RoomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    capacity: int
    floor: int
    equipment: list[str]

    @field_validator("equipment", mode="before")
    @classmethod
    def split(cls, value):
        return [item for item in value.split(",") if item] if isinstance(value, str) else value


class BookingCreate(BaseModel):
    room_id: int
    title: str = Field(min_length=1, max_length=200)
    organizer: str = Field(min_length=1, max_length=100)
    starts_at: datetime
    ends_at: datetime

    @field_validator("starts_at", "ends_at")
    @classmethod
    def naive_local(cls, value: datetime) -> datetime:
        # The API speaks office-local time; reject offsets instead of silently converting them.
        if value.tzinfo is not None:
            raise ValueError("Send local office time without a timezone offset.")
        return value


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: int
    title: str
    organizer: str
    starts_at: datetime
    ends_at: datetime

"""Booking rules in one place, so the API and the UI hints stay consistent."""

from datetime import datetime, time, timedelta

OPEN_AT = time(8, 0)
CLOSE_AT = time(20, 0)
SLOT_MINUTES = 15
MAX_DURATION = timedelta(hours=4)


class RuleViolation(ValueError):
    pass


def check_booking_window(starts_at: datetime, ends_at: datetime, now: datetime) -> None:
    if ends_at <= starts_at:
        raise RuleViolation("End must be after start.")
    if starts_at < now:
        raise RuleViolation("Cannot book in the past.")
    if starts_at.date() != ends_at.date():
        raise RuleViolation("A booking must start and end on the same day.")
    if starts_at.weekday() >= 5:
        raise RuleViolation("The office is closed on weekends.")
    if starts_at.time() < OPEN_AT or ends_at.time() > CLOSE_AT:
        raise RuleViolation(f"Bookings are allowed between {OPEN_AT:%H:%M} and {CLOSE_AT:%H:%M}.")
    for moment in (starts_at, ends_at):
        if moment.minute % SLOT_MINUTES or moment.second or moment.microsecond:
            raise RuleViolation(f"Times must be on a {SLOT_MINUTES}-minute grid.")
    if ends_at - starts_at > MAX_DURATION:
        raise RuleViolation(f"A booking can last at most {MAX_DURATION.seconds // 3600} hours.")

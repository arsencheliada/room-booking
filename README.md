# Room Booking

Book meeting rooms on a day timeline. The interesting part is the rules: no double booking, office hours, a 15-minute grid and safe handling of concurrent requests.

**Stack:** FastAPI · SQLAlchemy 2 · PostgreSQL (SQLite locally) · React 19 + TypeScript + Vite · Docker Compose · pytest

## Features

- Day view: rooms as rows, 08:00–20:00 as a timeline, bookings as blocks
- Click a free slot → pick the end time → book. Click a booking → cancel it
- Filter rooms by number of people, switch days
- Clear errors from the API: "Room is taken 10:00–11:00 by Arsen (Standup)"

## Rules

All rules live in `app/rules.py` and are exposed at `GET /api/rules`, so the UI builds its grid from the same numbers.

| Rule | Response |
| --- | --- |
| No overlap with another booking of the same room (back-to-back is fine) | `409` |
| Start before end, same day, not in the past | `422` |
| Working days only, 08:00–20:00 | `422` |
| 15-minute grid, at most 4 hours | `422` |

## Run with Docker

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- API + Swagger: http://localhost:8000/docs

## Run locally

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload

cd frontend        # second terminal
npm install
npm run dev
```

## Tests

```bash
cd backend
pytest
```

21 tests, including every overlap shape (inside, around, touching edges), each rule, free-room search and cancel → rebook. Time is injected through a `get_clock` dependency, so tests do not depend on today's date.

## API

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/rules` | Office hours, slot size, max duration |
| `GET` | `/api/rooms` | `?min_capacity=`, `?free_from=&free_to=` for free rooms only |
| `GET` | `/api/bookings?day=YYYY-MM-DD` | Bookings of a day, optional `room_id` |
| `POST` | `/api/bookings` | `{ room_id, title, organizer, starts_at, ends_at }` |
| `DELETE` | `/api/bookings/{id}` | Cancel |

## Design notes

- **Overlap check:** `[a, b)` and `[c, d)` overlap when `a < d and c < b`. One query, used both for conflicts and for the free-room filter.
- **Race conditions:** the room row is locked with `SELECT … FOR UPDATE` before the overlap check, so two simultaneous requests for the same slot cannot both succeed on Postgres. A stricter alternative is a Postgres exclusion constraint on `tsrange`.
- **Time zones:** one office, so the API takes office-local time without an offset and rejects offsets explicitly instead of converting them silently.
- 5 rooms are seeded on first start.

## With more time

- Auth instead of a free-text organizer, "my bookings", only the organizer can cancel
- Recurring bookings (every Monday 10:00)
- Week view and drag to resize a booking

## Author

Arsen Cheliada

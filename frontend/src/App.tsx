import { useCallback, useEffect, useState } from "react";
import { api, type Booking, type Room, type Rules } from "./api";
import { BookingDialog } from "./components/BookingDialog";
import { Timeline } from "./components/Timeline";
import { shiftDay, today } from "./time";

export type Selection = { room: Room; start: number } | { booking: Booking; room: Room };

export const App = () => {
  const [rules, setRules] = useState<Rules | null>(null);
  const [day, setDay] = useState(today());
  const [minCapacity, setMinCapacity] = useState(0);
  const [rooms, setRooms] = useState<Room[]>([]);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [selection, setSelection] = useState<Selection | null>(null);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    try {
      const [r, b] = await Promise.all([api.rooms(minCapacity), api.bookings(day)]);
      setRooms(r);
      setBookings(b);
      setError(null);
    } catch {
      setError("Could not reach the API.");
    }
  }, [day, minCapacity]);

  useEffect(() => {
    api.rules().then(setRules).catch(() => setError("Could not reach the API."));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  const weekday = new Date(`${day}T12:00:00`).toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" });

  return (
    <main className="app">
      <header>
        <h1>Room Booking</h1>
        <div className="day-picker">
          <button onClick={() => setDay(shiftDay(day, -1))}>‹</button>
          <input type="date" value={day} onChange={(e) => e.target.value && setDay(e.target.value)} />
          <button onClick={() => setDay(shiftDay(day, 1))}>›</button>
          <button className="ghost" onClick={() => setDay(today())}>
            Today
          </button>
        </div>
        <label className="capacity">
          People
          <select value={minCapacity} onChange={(e) => setMinCapacity(Number(e.target.value))}>
            {[0, 4, 8, 12, 20].map((n) => (
              <option key={n} value={n}>
                {n === 0 ? "any" : `${n}+`}
              </option>
            ))}
          </select>
        </label>
      </header>
      <p className="subtitle">{weekday} · click a free slot to book, click a booking to cancel it</p>
      {error && <p className="error">{error}</p>}
      {rules && <Timeline rules={rules} rooms={rooms} bookings={bookings} onSelect={setSelection} />}
      {rules && selection && (
        <BookingDialog
          rules={rules}
          day={day}
          selection={selection}
          onClose={() => setSelection(null)}
          onChanged={() => {
            setSelection(null);
            reload();
          }}
        />
      )}
    </main>
  );
};

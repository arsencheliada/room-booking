import { useState, type FormEvent } from "react";
import { api, type Rules } from "../api";
import type { Selection } from "../App";
import { fromMinutes, minutesOf, toMinutes } from "../time";

type Props = {
  rules: Rules;
  day: string;
  selection: Selection;
  onClose: () => void;
  onChanged: () => void;
};

const ORGANIZER_KEY = "room-booking-organizer";

export const BookingDialog = ({ rules, day, selection, onClose, onChanged }: Props) => {
  const [error, setError] = useState<string | null>(null);
  const isExisting = "booking" in selection;
  const start = isExisting ? minutesOf(selection.booking.starts_at) : selection.start;
  const close = toMinutes(rules.close_at);

  const [title, setTitle] = useState("");
  const [organizer, setOrganizer] = useState(localStorage.getItem(ORGANIZER_KEY) ?? "");
  const [end, setEnd] = useState(Math.min(start + 60, close));

  const endOptions = [];
  for (let m = start + rules.slot_minutes; m <= Math.min(close, start + rules.max_hours * 60); m += rules.slot_minutes) {
    endOptions.push(m);
  }

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    localStorage.setItem(ORGANIZER_KEY, organizer);
    try {
      await api.create({
        room_id: selection.room.id,
        title,
        organizer,
        starts_at: `${day}T${fromMinutes(start)}:00`,
        ends_at: `${day}T${fromMinutes(end)}:00`,
      });
      onChanged();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const cancelBooking = async () => {
    if (!isExisting) return;
    await api.cancel(selection.booking.id);
    onChanged();
  };

  return (
    <div className="backdrop" onClick={onClose}>
      <div className="dialog" onClick={(e) => e.stopPropagation()}>
        <h2>{selection.room.name}</h2>
        {isExisting ? (
          <>
            <p>
              <strong>{selection.booking.title}</strong>
              <br />
              {fromMinutes(start)}–{fromMinutes(minutesOf(selection.booking.ends_at))} · {selection.booking.organizer}
            </p>
            <div className="buttons">
              <button className="ghost" onClick={onClose}>
                Close
              </button>
              <button className="danger" onClick={cancelBooking}>
                Cancel booking
              </button>
            </div>
          </>
        ) : (
          <form onSubmit={submit}>
            <label>
              Title
              <input autoFocus required value={title} onChange={(e) => setTitle(e.target.value)} />
            </label>
            <label>
              Your name
              <input required value={organizer} onChange={(e) => setOrganizer(e.target.value)} />
            </label>
            <label>
              Time
              <div className="time-row">
                <span>{fromMinutes(start)} –</span>
                <select value={end} onChange={(e) => setEnd(Number(e.target.value))}>
                  {endOptions.map((m) => (
                    <option key={m} value={m}>
                      {fromMinutes(m)}
                    </option>
                  ))}
                </select>
              </div>
            </label>
            {error && <p className="error">{error}</p>}
            <div className="buttons">
              <button type="button" className="ghost" onClick={onClose}>
                Cancel
              </button>
              <button className="primary">Book</button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
};

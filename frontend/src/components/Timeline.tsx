import type { Booking, Room, Rules } from "../api";
import type { Selection } from "../App";
import { fromMinutes, minutesOf, toMinutes } from "../time";

type Props = {
  rules: Rules;
  rooms: Room[];
  bookings: Booking[];
  onSelect: (selection: Selection) => void;
};

export const Timeline = ({ rules, rooms, bookings, onSelect }: Props) => {
  const open = toMinutes(rules.open_at);
  const close = toMinutes(rules.close_at);
  const span = close - open;
  const slots = Array.from({ length: span / rules.slot_minutes }, (_, i) => open + i * rules.slot_minutes);
  const hours = slots.filter((m) => m % 60 === 0);
  const percent = (minutes: number) => ((minutes - open) / span) * 100;

  return (
    <div className="timeline">
      <div className="row header">
        <div className="room-cell" />
        <div className="track">
          {hours.map((m) => (
            <span key={m} className="hour" style={{ left: `${percent(m)}%` }}>
              {fromMinutes(m)}
            </span>
          ))}
        </div>
      </div>
      {rooms.map((room) => (
        <div key={room.id} className="row">
          <div className="room-cell">
            <strong>{room.name}</strong>
            <span>
              {room.capacity} people · floor {room.floor}
            </span>
            {room.equipment.length > 0 && <span className="equipment">{room.equipment.join(", ")}</span>}
          </div>
          <div className="track">
            {slots.map((m) => (
              <button
                key={m}
                className={`slot ${m % 60 === 0 ? "hour-line" : ""}`}
                style={{ left: `${percent(m)}%`, width: `${(rules.slot_minutes / span) * 100}%` }}
                aria-label={`Book ${room.name} at ${fromMinutes(m)}`}
                onClick={() => onSelect({ room, start: m })}
              />
            ))}
            {bookings
              .filter((b) => b.room_id === room.id)
              .map((b) => {
                const start = minutesOf(b.starts_at);
                const end = minutesOf(b.ends_at);
                return (
                  <button
                    key={b.id}
                    className="booking"
                    style={{ left: `${percent(start)}%`, width: `${percent(end) - percent(start)}%` }}
                    title={`${b.title} · ${b.organizer}`}
                    onClick={() => onSelect({ booking: b, room })}
                  >
                    <strong>{b.title}</strong>
                    <span>
                      {fromMinutes(start)}–{fromMinutes(end)} · {b.organizer}
                    </span>
                  </button>
                );
              })}
          </div>
        </div>
      ))}
      {rooms.length === 0 && <p className="empty">No rooms for that many people.</p>}
    </div>
  );
};

export const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export type Room = { id: number; name: string; capacity: number; floor: number; equipment: string[] };
export type Booking = { id: number; room_id: number; title: string; organizer: string; starts_at: string; ends_at: string };
export type Rules = { open_at: string; close_at: string; slot_minutes: number; max_hours: number };
export type NewBooking = Omit<Booking, "id">;

const request = async <T>(path: string, init?: RequestInit): Promise<T> => {
  const response = await fetch(`${API_URL}/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : "Please check the form.");
  }
  return response.status === 204 ? (undefined as T) : response.json();
};

export const api = {
  rules: () => request<Rules>("/rules"),
  rooms: (minCapacity: number) => request<Room[]>(`/rooms?min_capacity=${minCapacity}`),
  bookings: (day: string) => request<Booking[]>(`/bookings?day=${day}`),
  create: (data: NewBooking) => request<Booking>("/bookings", { method: "POST", body: JSON.stringify(data) }),
  cancel: (id: number) => request<void>(`/bookings/${id}`, { method: "DELETE" }),
};

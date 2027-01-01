"""Комнаты и брони: правила, которые не зависят от чата."""
from studio.dates import from_db, to_db


def slot_price(rate, start, end):
    """Цена за отрезок; rate — рублей в час."""
    minutes = int((end - start).total_seconds() // 60)
    return rate * minutes // 60


class Bookings:
    def __init__(self, storage):
        self.s = storage

    # ---- комнаты
    def rooms(self):
        return self.s.all("SELECT * FROM rooms ORDER BY id")

    def room(self, name):
        for room in self.rooms():
            if room["name"].lower() == name.lower():
                return room
        return None

    def room_by_id(self, room_id):
        return self.s.one("SELECT * FROM rooms WHERE id = ?", room_id)

    def add_room(self, name, price):
        self.s.run("INSERT INTO rooms (name, price) VALUES (?, ?)", name, price)

    def set_price(self, room_id, price):
        self.s.run("UPDATE rooms SET price = ? WHERE id = ?", price, room_id)

    # ---- брони
    def is_free(self, room_id, start, end):
        busy = self.s.one(
            "SELECT 1 FROM bookings WHERE room_id = ? AND status = 'active' AND start < ? AND end > ?",
            room_id, to_db(end), to_db(start))
        return busy is None

    def create(self, room, client_id, start, end):
        price = slot_price(room["price"], start, end)
        number = self.s.run(
            "INSERT INTO bookings (room_id, client_id, start, end, price) VALUES (?, ?, ?, ?, ?)",
            room["id"], client_id, to_db(start), to_db(end), price)
        return self.get(number)

    def get(self, number):
        return self.s.one("SELECT * FROM bookings WHERE id = ?", number)

    def own_active(self, number, client_id):
        booking = self.get(number)
        if booking and booking["client_id"] == client_id and booking["status"] == "active":
            return booking
        return None

    def cancel(self, number):
        self.s.run("UPDATE bookings SET status = 'cancelled' WHERE id = ?", number)

    def upcoming(self, client_id, now):
        return self.s.all(
            "SELECT * FROM bookings WHERE client_id = ? AND status = 'active' AND end > ? ORDER BY start, id",
            client_id, to_db(now))

    def started(self, booking, now):
        return from_db(booking["start"]) <= now

    # ---- клиенты
    def is_blocked(self, client_id):
        row = self.s.one("SELECT blocked FROM clients WHERE id = ?", client_id)
        return bool(row and row["blocked"])

    def set_blocked(self, client_id, blocked):
        self.s.run("INSERT INTO clients (id, blocked) VALUES (?, ?) "
                   "ON CONFLICT(id) DO UPDATE SET blocked = excluded.blocked", client_id, int(blocked))

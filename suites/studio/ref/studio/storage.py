"""Хранение: SQLite-файл с комнатами, клиентами и бронями."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS rooms (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    price INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS clients (
    id TEXT PRIMARY KEY,
    blocked INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id INTEGER NOT NULL REFERENCES rooms(id),
    client_id TEXT NOT NULL,
    start TEXT NOT NULL,
    end TEXT NOT NULL,
    price INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    promo_id INTEGER, percent INTEGER NOT NULL DEFAULT 0, discount INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS waiting (id INTEGER PRIMARY KEY AUTOINCREMENT, room_id INTEGER, client_id TEXT, start TEXT, end TEXT);
CREATE TABLE IF NOT EXISTS promos (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, percent INTEGER, until TEXT, left INTEGER);
"""


class Storage:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        have = {r["name"] for r in self.db.execute("PRAGMA table_info(bookings)")}
        for c, t in (("promo_id", "INTEGER"), ("percent", "INTEGER NOT NULL DEFAULT 0"), ("discount", "INTEGER NOT NULL DEFAULT 0")):
            if c not in have:
                self.db.execute(f"ALTER TABLE bookings ADD COLUMN {c} {t}")

    def close(self):
        self.db.close()

    def one(self, sql, *args):
        return self.db.execute(sql, args).fetchone()

    def all(self, sql, *args):
        return self.db.execute(sql, args).fetchall()

    def run(self, sql, *args):
        with self.db:
            return self.db.execute(sql, args).lastrowid

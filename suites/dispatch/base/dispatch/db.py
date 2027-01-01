import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, client TEXT NOT NULL, address TEXT NOT NULL, crew TEXT, price INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL DEFAULT 'new', day TEXT, plan_id INTEGER);
CREATE TABLE IF NOT EXISTS visits(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id), crew TEXT, start TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS crew_log(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, old TEXT, new TEXT, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'new', tries INTEGER NOT NULL DEFAULT 0, partner_id TEXT);
CREATE TABLE IF NOT EXISTS plans(id INTEGER PRIMARY KEY, client TEXT NOT NULL, address TEXT NOT NULL, price INTEGER NOT NULL, first TEXT NOT NULL, months INTEGER NOT NULL, paused_from TEXT, paused_to TEXT);
"""


def connect(path):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con

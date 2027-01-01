import csv
import datetime as dt
import io
import re


def paid(con, order_id):
    return con.execute("SELECT COALESCE(SUM(amount), 0) FROM payments WHERE order_id = ?", (order_id,)).fetchone()[0]


def _kopecks(s):
    s = re.sub(r"\s", "", s)
    m = re.fullmatch(r"([-\u2212]?)(\d+)(?:,(\d{1,2}))?", s)
    if not m:
        raise ValueError(s)
    v = int(m[2]) * 100 + int((m[3] or "0").ljust(2, "0"))
    return -v if m[1] else v


def _read(path):
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1251")
    rows = csv.reader(io.StringIO(text, newline=""), delimiter=";")
    next(rows, None)
    for r in rows:
        if not r:
            continue
        try:
            op, day, amount, purpose = r
            if not op.strip():
                raise ValueError("op_id")
            yield op.strip(), dt.datetime.strptime(day.strip(), "%d.%m.%Y").date().isoformat(), _kopecks(amount), purpose
        except ValueError as e:
            raise ValueError(f"строка {rows.line_num}: {e}") from None


def import_csv(con, path):
    out, touched = {"applied": 0, "duplicates": 0, "unmatched": [], "overpaid": []}, set()
    rows = list(_read(path))
    with con:
        for op, day, amount, purpose in rows:
            if con.execute("SELECT 1 FROM payments WHERE op_id = ?", (op,)).fetchone():
                out["duplicates"] += 1
                continue
            m = re.search(r"заявк\w*\s*(?:№|N)?\s*(\d+)", purpose, re.I)
            order = m and con.execute("SELECT id FROM orders WHERE id = ?", (int(m[1]),)).fetchone()
            con.execute("INSERT INTO payments VALUES (?,?,?,?,?)", (op, day, amount, purpose, order["id"] if order else None))
            if order:
                out["applied"] += 1
                touched.add(order["id"])
            else:
                out["unmatched"].append(op)
        for oid in sorted(touched):
            price, state = con.execute("SELECT price, state FROM orders WHERE id = ?", (oid,)).fetchone()
            total = paid(con, oid)
            if total > price:
                out["overpaid"].append(oid)
            new = {"new": "done" if total >= price else "new", "done": "new" if total < price else "done"}.get(state, state)
            con.execute("UPDATE orders SET state = ? WHERE id = ?", (new, oid))
    return out

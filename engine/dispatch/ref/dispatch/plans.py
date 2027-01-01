import calendar
import datetime as dt

from .orders import create_order


def add_plan(con, client, address, price, first, months):
    with con:
        return con.execute("INSERT INTO plans(client, address, price, first, months) VALUES (?,?,?,?,?)", (client, address, price, first, months)).lastrowid


def pause(con, plan_id, start, end):
    with con:
        _note_pause(con, plan_id)
        con.execute("UPDATE plans SET paused_from = ?, paused_to = ? WHERE id = ?", (start, end, plan_id))


def _note_pause(con, plan_id):
    con.execute("INSERT INTO plan_pauses(plan_id, start, end) SELECT id, paused_from, paused_to FROM plans WHERE id = ? AND paused_from IS NOT NULL AND paused_to IS NOT NULL", (plan_id,))


def _date(first, n):
    y, m = divmod(first.year * 12 + first.month - 1 + n, 12)
    m += 1
    last = calendar.monthrange(y, m)[1]
    day = dt.date(y, m, min(first.day, last))
    if day.weekday() >= 5:
        monday = day + dt.timedelta(days=7 - day.weekday())
        day = monday if monday.month == m else day - dt.timedelta(days=day.weekday() - 4)
    return f"{y}-{m:02}", day.isoformat()


def generate(con, plan_id, until):
    """Создаёт заявки плана по дату until включительно. Возвращает даты созданных заявок."""
    plan = con.execute("SELECT * FROM plans WHERE id = ?", (plan_id,)).fetchone()
    first, made, n = dt.date.fromisoformat(plan["first"]), [], 0
    with con:
        con.execute("INSERT OR IGNORE INTO plan_periods SELECT plan_id, substr(day, 1, 7) FROM orders WHERE plan_id = ? AND day IS NOT NULL AND id NOT IN (SELECT order_id FROM plan_orders)", (plan_id,))
        _note_pause(con, plan_id)
    pauses = con.execute("SELECT start, end FROM plan_pauses WHERE plan_id = ?", (plan_id,)).fetchall()
    known = {r[0] for r in con.execute("SELECT period FROM plan_periods WHERE plan_id = ?", (plan_id,))}
    while True:
        period, day = _date(first, n * plan["months"])
        n += 1
        if day > until:
            return made
        if period in known or any(p["start"] <= day <= p["end"] for p in pauses):
            continue
        oid = create_order(con, plan["client"], plan["address"], plan["price"], day=day, plan_id=plan_id)
        with con:
            con.execute("INSERT INTO plan_periods VALUES (?,?)", (plan_id, period))
            con.execute("INSERT INTO plan_orders VALUES (?)", (oid,))
        made.append(day)

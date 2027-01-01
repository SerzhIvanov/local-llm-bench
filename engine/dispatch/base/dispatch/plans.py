import datetime as dt

from .orders import create_order


def add_plan(con, client, address, price, first, months):
    with con:
        return con.execute("INSERT INTO plans(client, address, price, first, months) VALUES (?,?,?,?,?)", (client, address, price, first, months)).lastrowid


def pause(con, plan_id, start, end):
    with con:
        con.execute("UPDATE plans SET paused_from = ?, paused_to = ? WHERE id = ?", (start, end, plan_id))


def generate(con, plan_id, until):
    """Создаёт заявки плана по дату until включительно. Возвращает даты созданных заявок."""
    plan = con.execute("SELECT * FROM plans WHERE id = ?", (plan_id,)).fetchone()
    day, made = dt.date.fromisoformat(plan["first"]), []
    while day.isoformat() <= until:
        create_order(con, plan["client"], plan["address"], plan["price"], day=day.isoformat(), plan_id=plan_id)
        made.append(day.isoformat())
        day += dt.timedelta(days=30 * plan["months"])
    return made

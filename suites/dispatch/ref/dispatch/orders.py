def create_order(con, client, address, price=0, crew=None, day=None, plan_id=None):
    with con:
        oid = con.execute("INSERT INTO orders(client, address, price, crew, day, plan_id) VALUES (?,?,?,?,?,?)", (client, address, price, crew, day, plan_id)).lastrowid
        con.execute("INSERT INTO outbox(order_id) VALUES (?)", (oid,))
    return oid


def add_visit(con, order_id, start, crew=None):
    """Выезд получает бригаду заявки, если не указана замена."""
    crew = crew or get_order(con, order_id)["crew"]
    with con:
        return con.execute("INSERT INTO visits(order_id, crew, start) VALUES (?,?,?)", (order_id, crew, start)).lastrowid


def get_order(con, order_id):
    row = con.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None:
        raise KeyError(order_id)
    return row


def visits(con, order_id):
    return con.execute("SELECT * FROM visits WHERE order_id = ? ORDER BY start, id", (order_id,)).fetchall()


def set_crew(con, order_id, crew, now):
    order = get_order(con, order_id)
    if order["state"] != "new":
        raise ValueError("заявка закрыта")
    old = order["crew"]
    if old == crew:
        return
    with con:
        con.execute("UPDATE orders SET crew = ? WHERE id = ?", (crew, order_id))
        con.execute("UPDATE visits SET crew = ? WHERE order_id = ? AND start > ? AND crew IS ?", (crew, order_id, now, old))
        con.execute("INSERT INTO crew_log(order_id, old, new, at) VALUES (?,?,?,?)", (order_id, old, crew, now))

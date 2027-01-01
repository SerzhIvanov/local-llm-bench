"""Отправка заявок партнёру.

api.create(ref, text) -> id     создаёт запись у партнёра
api.search(query, page) -> [{"id", "ref", "text"}]   ищет query внутри ref и text, по 20 на странице, страницы с 1
Оба вызова могут бросить TimeoutError. После TimeoutError в create запись у партнёра могла создаться, а могла и нет.
"""


def ref(order_id):
    return f"order-{order_id}"


def flush(con, api):
    """Отправляет всё неотправленное. Возвращает, сколько отправлено."""
    sent = 0
    for row in con.execute("SELECT * FROM outbox WHERE state IN ('new', 'retry') ORDER BY id").fetchall():
        order = con.execute("SELECT * FROM orders WHERE id = ?", (row["order_id"],)).fetchone()
        text = f"{order['client']}, {order['address']}"
        try:
            found = api.search(ref(order["id"]), 1) if row["state"] == "retry" else []
            pid = found[0]["id"] if found else api.create(ref(order["id"]), text)
        except TimeoutError:
            with con:
                con.execute("UPDATE outbox SET state = 'retry', tries = tries + 1 WHERE id = ?", (row["id"],))
            return sent
        with con:
            con.execute("UPDATE outbox SET state = 'sent', partner_id = ? WHERE id = ?", (pid, row["id"]))
        sent += 1
    return sent

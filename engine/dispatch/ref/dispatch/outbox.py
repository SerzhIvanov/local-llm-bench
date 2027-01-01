"""Отправка заявок партнёру.

api.create(ref, text) -> id     создаёт запись у партнёра
api.search(query, page) -> [{"id", "ref", "text"}]   ищет query внутри ref и text, по 20 на странице, страницы с 1
Оба вызова могут бросить TimeoutError. После TimeoutError в create запись у партнёра могла создаться, а могла и нет.
"""


def ref(order_id):
    return f"order-{order_id}"


def find(api, key):
    page = 1
    while items := api.search(key, page):
        for x in items:
            if x["ref"] == key:
                return x["id"]
        page += 1


def flush(con, api):
    """Отправляет всё неотправленное. Возвращает, сколько отправлено."""
    sent = 0
    for row in con.execute("SELECT * FROM outbox WHERE state IN ('new', 'sending', 'retry') ORDER BY id").fetchall():
        order = con.execute("SELECT * FROM orders WHERE id = ?", (row["order_id"],)).fetchone()
        if row["state"] == "new":
            state = "skipped" if order["state"] == "cancelled" else "sending"
            with con:
                con.execute("UPDATE outbox SET state = ? WHERE id = ?", (state, row["id"]))
            if state == "skipped":
                continue
        key = ref(order["id"])
        try:
            pid = (find(api, key) if row["state"] != "new" else None) or api.create(key, f"{order['client']}, {order['address']}")
        except TimeoutError:
            with con:
                con.execute("UPDATE outbox SET tries = tries + 1, state = CASE WHEN tries >= 4 THEN 'failed' ELSE 'retry' END WHERE id = ?", (row["id"],))
            continue
        with con:
            con.execute("UPDATE outbox SET state = 'sent', partner_id = ? WHERE id = ?", (pid, row["id"]))
        sent += 1
    return sent

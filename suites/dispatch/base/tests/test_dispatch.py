import unittest

from dispatch import db, orders, outbox, plans


class Api:
    def __init__(self):
        self.items = []

    def create(self, ref, text):
        self.items.append({"id": f"p{len(self.items) + 1}", "ref": ref, "text": text})
        return self.items[-1]["id"]

    def search(self, query, page):
        return [x for x in self.items if query in x["ref"] or query in x["text"]][(page - 1) * 20:page * 20]


class T(unittest.TestCase):
    def setUp(self):
        self.con = db.connect(":memory:")

    def tearDown(self):
        self.con.close()

    def test_crew(self):
        o = orders.create_order(self.con, "Кафе", "Лесная, 1", crew="север")
        orders.add_visit(self.con, o, "2026-12-10 10:00")
        orders.set_crew(self.con, o, "юг", "2026-12-01 09:00")
        self.assertEqual([v["crew"] for v in orders.visits(self.con, o)], ["юг"])

    def test_outbox(self):
        orders.create_order(self.con, "Кафе", "Лесная, 1")
        api = Api()
        self.assertEqual(outbox.flush(self.con, api), 1)
        self.assertEqual(outbox.flush(self.con, api), 0)
        self.assertEqual(len(api.items), 1)

    def test_plan(self):
        p = plans.add_plan(self.con, "Школа", "Садовая, 5", 500000, "2026-12-01", 1)
        self.assertEqual(plans.generate(self.con, p, "2026-12-15"), ["2026-12-01"])

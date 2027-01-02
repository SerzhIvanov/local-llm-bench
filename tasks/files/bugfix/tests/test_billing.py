import unittest
from datetime import date
from billing.invoice import change_plan, next_bill
from billing.prorate import prorate

class T(unittest.TestCase):
    def test_half_april(self):
        self.assertEqual(prorate(30000, date(2026,4,1), date(2026,4,16)), 15000)
    def test_next_bill(self):
        self.assertEqual(next_bill(date(2026,1,31)), date(2026,2,28))

if __name__ == '__main__':
    unittest.main()

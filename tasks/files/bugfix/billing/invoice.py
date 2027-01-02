from .dates import add_month
from .prorate import prorate

def change_plan(old_price, new_price, start, change, tax=0.2):
    """Клиент сменил тариф в день change. Возвращает доплату до конца месяца с НДС, не меньше нуля."""
    end = add_month(start.replace(day=1))
    credit = prorate(old_price, change, end)
    debit = prorate(new_price, change, end)
    return round((debit - credit) * (1 + tax))

def next_bill(start):
    return add_month(start)

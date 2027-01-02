from datetime import date, timedelta

def days_in_month(d: date) -> int:
    first_next = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return (first_next - d.replace(day=1)).days

def add_month(d: date) -> date:
    y, m = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    return date(y, m, d.day)

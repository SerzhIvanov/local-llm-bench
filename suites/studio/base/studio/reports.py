"""Отчёты для администратора."""
from studio.dates import MONTHS


def month_report(storage, year, month):
    """Брони попадают в месяц по дате начала."""
    prefix = f"{year:04}-{month:02}-"
    rows = storage.all(
        "SELECT price FROM bookings WHERE status = 'active' AND substr(start, 1, 8) = ?", prefix)
    title = f"{MONTHS[month - 1]} {year}"
    if not rows:
        return f"{title}: броней нет."
    return f"{title}: броней {len(rows)}, выручка {sum(r['price'] for r in rows)} ₽."

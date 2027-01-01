"""Отчёты для администратора."""
import calendar
from studio.dates import CLOSE_HOUR, MONTHS, OPEN_HOUR, from_db


def month_report(storage, year, month):
    """Брони попадают в месяц по дате начала."""
    prefix = f"{year:04}-{month:02}-"
    rows = storage.all(
        "SELECT b.*, r.name FROM bookings b JOIN rooms r ON r.id = b.room_id WHERE status = 'active' AND substr(start, 1, 8) = ?", prefix)
    title = f"{MONTHS[month - 1]} {year}"
    if not rows:
        return f"{title}: броней нет."
    out = [f"{title}: броней {len(rows)}, выручка {sum(r['price'] for r in rows)} ₽."]
    total = (CLOSE_HOUR - OPEN_HOUR) * 60 * calendar.monthrange(year, month)[1]
    for name in sorted({r["name"] for r in rows}):
        mine = [r for r in rows if r["name"] == name]
        m = sum(int((from_db(r["end"]) - from_db(r["start"])).total_seconds()) // 60 for r in mine)
        n = len(mine)
        word = "броней" if n % 100 in (11, 12, 13, 14) or n % 10 in (0, 5, 6, 7, 8, 9) else "бронь" if n % 10 == 1 else "брони"
        out.append(f"{name}: {n} {word}, {m // 60}{',5' if m % 60 else ''} ч, {sum(r['price'] for r in mine)} ₽, загрузка {(200 * m + total) // (2 * total)} %")
    gone = storage.one("SELECT COUNT(*) n FROM bookings WHERE status = 'cancelled' AND substr(start, 1, 8) = ?", prefix)["n"]
    out.append(f"Скидки: {sum(r['discount'] for r in rows)} ₽, отмен: {gone}")
    return "\n".join(out)

"""Разбор и показ дат. Клиент пишет дату без года: берётся ближайшая будущая."""
import datetime as dt
import re

MONTHS = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль",
          "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
ISO = "%Y-%m-%dT%H:%M"
OPEN_HOUR, CLOSE_HOUR = 9, 22
STEP = 30


class BadTime(Exception):
    """Текст исключения показывается клиенту."""


def parse_day(text, today):
    m = re.fullmatch(r"(\d{1,2})\.(\d{1,2})", text)
    if not m:
        raise BadTime("Не понял дату. Формат: ДД.ММ")
    day, month = int(m[1]), int(m[2])
    for year in (today.year, today.year + 1):
        try:
            found = dt.date(year, month, day)
        except ValueError:
            continue
        if found >= today:
            return found
    raise BadTime("Такой даты нет.")


def parse_slot(day_text, hours_text, now):
    """('24.12', '14:00-16:00') -> (начало, конец)"""
    day = parse_day(day_text, now.date())
    m = re.fullmatch(r"(\d{1,2}):(\d{2})[-–](\d{1,2}):(\d{2})", hours_text)
    if not m:
        raise BadTime("Не понял время. Формат: ЧЧ:ММ-ЧЧ:ММ")
    h1, m1, h2, m2 = map(int, m.groups())
    if h1 > 23 or h2 > 23 or m1 > 59 or m2 > 59:
        raise BadTime("Не понял время. Формат: ЧЧ:ММ-ЧЧ:ММ")
    if m1 % STEP or m2 % STEP:
        raise BadTime("Время должно быть кратно 30 минутам.")
    start = dt.datetime.combine(day, dt.time(h1, m1))
    end = dt.datetime.combine(day, dt.time(h2, m2))
    if end <= start:
        raise BadTime("Конец должен быть позже начала.")
    if h1 < OPEN_HOUR or (h2, m2) > (CLOSE_HOUR, 0):
        raise BadTime("Студия работает с 9:00 до 22:00.")
    if start <= now:
        raise BadTime("Это время уже прошло.")
    return start, end


def show_slot(start, end):
    return f"{start:%d.%m} {start:%H:%M}–{end:%H:%M}"


def to_db(moment):
    return moment.strftime(ISO)


def from_db(text):
    return dt.datetime.strptime(text, ISO)

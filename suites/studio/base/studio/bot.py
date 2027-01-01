"""Чат: разбирает сообщения, отвечает клиенту и пишет администратору."""
import re

from studio.bookings import Bookings, slot_price
from studio.dates import BadTime, from_db, parse_slot, show_slot
from studio.reports import month_report
from studio.storage import Storage

HELP = """Что я умею:
комнаты — список комнат и цены
свободно ДД.ММ ЧЧ:ММ-ЧЧ:ММ — какие комнаты свободны
бронь КОМНАТА ДД.ММ ЧЧ:ММ-ЧЧ:ММ — забронировать
мои — мои будущие брони
отмена НОМЕР — отменить бронь"""

ADMIN_HELP = """Для администратора:
комната НАЗВАНИЕ ЦЕНА — добавить комнату
цена КОМНАТА ЦЕНА — изменить цену за час
блок КЛИЕНТ / разблок КЛИЕНТ — запретить или вернуть брони
отчёт ММ.ГГГГ — итоги месяца"""

UNKNOWN = "Не понял. Напишите «помощь», чтобы увидеть команды."
ONLY_ADMIN = "Эта команда доступна только администратору."
BLOCKED = "Вы не можете бронировать. Свяжитесь с администратором."


class Bot:
    def __init__(self, path, clock, admin):
        """clock() -> datetime; admin — идентификатор администратора."""
        self.storage = Storage(path)
        self.bookings = Bookings(self.storage)
        self.clock = clock
        self.admin = admin
        self.outbox = []
        self.commands = {
            "помощь": self.cmd_help,
            "комнаты": self.cmd_rooms,
            "свободно": self.cmd_free,
            "бронь": self.cmd_book,
            "мои": self.cmd_mine,
            "отмена": self.cmd_cancel,
        }
        self.admin_commands = {
            "комната": self.cmd_add_room,
            "цена": self.cmd_price,
            "блок": self.cmd_block,
            "разблок": self.cmd_unblock,
            "отчёт": self.cmd_report,
            "отчет": self.cmd_report,
        }

    def close(self):
        self.storage.close()

    # ---- обмен сообщениями
    def handle(self, client, text):
        """Одно входящее сообщение -> ответ отправителю."""
        words = text.split()
        if not words:
            return UNKNOWN
        name, args = words[0].lower(), words[1:]
        if name in self.admin_commands:
            if client != self.admin:
                return ONLY_ADMIN
            return self.admin_commands[name](client, args)
        if name in self.commands:
            return self.commands[name](client, args)
        return UNKNOWN

    def send(self, to, text):
        self.outbox.append((to, text))

    def take_outbox(self):
        """Забирает накопленные сообщения другим людям."""
        sent, self.outbox = self.outbox, []
        return sent

    # ---- общие части ответов
    def no_room(self, name):
        return f"Нет такой комнаты: {name}. Напишите «комнаты», чтобы увидеть список."

    def describe(self, booking):
        """«Зал, 24.12 14:00–16:00, 3000 ₽»"""
        room = self.bookings.room_by_id(booking["room_id"])
        slot = show_slot(from_db(booking["start"]), from_db(booking["end"]))
        return f"{room['name']}, {slot}, {booking['price']} ₽"

    def split_slot(self, args):
        """Слова команды -> (название комнаты, начало, конец). Название может быть из нескольких слов."""
        if len(args) < 3:
            raise BadTime("Формат: КОМНАТА ДД.ММ ЧЧ:ММ-ЧЧ:ММ")
        start, end = parse_slot(args[-2], args[-1], self.clock())
        return " ".join(args[:-2]), start, end

    # ---- команды клиента
    def cmd_help(self, client, args):
        return HELP + "\n\n" + ADMIN_HELP if client == self.admin else HELP

    def cmd_rooms(self, client, args):
        rooms = self.bookings.rooms()
        if not rooms:
            return "Комнат пока нет."
        return "\n".join(f"{r['name']} — {r['price']} ₽/час" for r in rooms)

    def cmd_free(self, client, args):
        if len(args) != 2:
            return "Формат: свободно ДД.ММ ЧЧ:ММ-ЧЧ:ММ"
        try:
            start, end = parse_slot(args[0], args[1], self.clock())
        except BadTime as error:
            return str(error)
        free = [r for r in self.bookings.rooms() if self.bookings.is_free(r["id"], start, end)]
        if not free:
            return f"Всё занято: {show_slot(start, end)}."
        lines = [f"{r['name']} — {slot_price(r['price'], start, end)} ₽" for r in free]
        return f"Свободно {show_slot(start, end)}:\n" + "\n".join(lines)

    def cmd_book(self, client, args):
        if self.bookings.is_blocked(client):
            return BLOCKED
        try:
            name, start, end = self.split_slot(args)
        except BadTime as error:
            return str(error)
        room = self.bookings.room(name)
        if room is None:
            return self.no_room(name)
        if not self.bookings.is_free(room["id"], start, end):
            return f"Время занято: {room['name']}, {show_slot(start, end)}."
        booking = self.bookings.create(room, client, start, end)
        self.notify_new(booking)
        return f"Бронь №{booking['id']}: {self.describe(booking)}."

    def notify_new(self, booking):
        self.send(self.admin, f"Новая бронь №{booking['id']} от {booking['client_id']}: {self.describe(booking)}.")

    def cmd_mine(self, client, args):
        rows = self.bookings.upcoming(client, self.clock())
        if not rows:
            return "У вас нет будущих броней."
        return "\n".join(f"№{b['id']}: {self.describe(b)}" for b in rows)

    def cmd_cancel(self, client, args):
        if len(args) != 1 or not re.fullmatch(r"№?\d+", args[0]):
            return "Формат: отмена НОМЕР"
        number = int(args[0].lstrip("№"))
        booking = self.bookings.own_active(number, client)
        if booking is None:
            return f"Брони №{number} у вас нет."
        if self.bookings.started(booking, self.clock()):
            return f"Бронь №{number} уже началась, отменить нельзя."
        self.bookings.cancel(number)
        self.send(self.admin, f"Отмена брони №{number} от {client}: {self.describe(booking)}.")
        return f"Бронь №{number} отменена."

    # ---- команды администратора
    def cmd_add_room(self, client, args):
        if len(args) < 2 or not args[-1].isdigit() or int(args[-1]) == 0:
            return "Формат: комната НАЗВАНИЕ ЦЕНА"
        name, price = " ".join(args[:-1]), int(args[-1])
        if self.bookings.room(name):
            return f"Комната {name} уже есть."
        self.bookings.add_room(name, price)
        return f"Комната {name} добавлена: {price} ₽/час."

    def cmd_price(self, client, args):
        if len(args) < 2 or not args[-1].isdigit() or int(args[-1]) == 0:
            return "Формат: цена КОМНАТА ЦЕНА"
        name, price = " ".join(args[:-1]), int(args[-1])
        room = self.bookings.room(name)
        if room is None:
            return self.no_room(name)
        self.bookings.set_price(room["id"], price)
        return f"{room['name']}: теперь {price} ₽/час. Сделанные брони не меняются."

    def cmd_block(self, client, args):
        if len(args) != 1:
            return "Формат: блок КЛИЕНТ"
        self.bookings.set_blocked(args[0], True)
        return f"Клиент {args[0]} заблокирован."

    def cmd_unblock(self, client, args):
        if len(args) != 1:
            return "Формат: разблок КЛИЕНТ"
        self.bookings.set_blocked(args[0], False)
        return f"Клиент {args[0]} разблокирован."

    def cmd_report(self, client, args):
        m = re.fullmatch(r"(\d{1,2})\.(\d{4})", args[0]) if len(args) == 1 else None
        if not m or not 1 <= int(m[1]) <= 12:
            return "Формат: отчёт ММ.ГГГГ"
        return month_report(self.storage, int(m[2]), int(m[1]))

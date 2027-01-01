import datetime as dt
import os
import tempfile
import unittest

from studio.bot import Bot


class BotCase(unittest.TestCase):
    """Новый бот на временной базе; время задаётся в self.now."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "studio.db")
        self.now = dt.datetime(2026, 12, 20, 12, 0)
        self.bot = Bot(self.path, lambda: self.now, "admin")
        self.say("admin", "комната Зал 1500")
        self.say("admin", "комната Малая студия 900")

    def tearDown(self):
        self.bot.close()
        self.dir.cleanup()

    def say(self, who, text):
        return self.bot.handle(who, text)

    def restart(self):
        self.bot.close()
        self.bot = Bot(self.path, lambda: self.now, "admin")


class BookingTest(BotCase):
    def test_book_and_notify_admin(self):
        self.assertEqual(self.say("anna", "бронь Зал 24.12 14:00-16:00"), "Бронь №1: Зал, 24.12 14:00–16:00, 3000 ₽.")
        self.assertEqual(self.bot.take_outbox(), [("admin", "Новая бронь №1 от anna: Зал, 24.12 14:00–16:00, 3000 ₽.")])

    def test_overlap_is_refused_and_touching_is_allowed(self):
        self.say("anna", "бронь Зал 24.12 14:00-16:00")
        self.assertEqual(self.say("boris", "бронь зал 24.12 15:30-17:00"), "Время занято: Зал, 24.12 15:30–17:00.")
        self.assertEqual(self.say("boris", "бронь зал 24.12 16:00-16:30"), "Бронь №2: Зал, 24.12 16:00–16:30, 750 ₽.")

    def test_room_name_of_two_words(self):
        self.assertEqual(self.say("anna", "бронь малая студия 2.1 10:00-11:30"),
                         "Бронь №1: Малая студия, 02.01 10:00–11:30, 1350 ₽.")

    def test_bad_time(self):
        self.assertEqual(self.say("anna", "бронь Зал 24.12 14:10-16:00"), "Время должно быть кратно 30 минутам.")
        self.assertEqual(self.say("anna", "бронь Зал 24.12 21:00-22:30"), "Студия работает с 9:00 до 22:00.")
        self.assertEqual(self.say("anna", "бронь Зал 20.12 11:00-12:30"), "Это время уже прошло.")

    def test_cancel(self):
        self.say("anna", "бронь Зал 24.12 14:00-16:00")
        self.assertEqual(self.say("boris", "отмена 1"), "Брони №1 у вас нет.")
        self.assertEqual(self.say("anna", "отмена 1"), "Бронь №1 отменена.")
        self.assertEqual(self.say("anna", "мои"), "У вас нет будущих броней.")

    def test_cannot_cancel_started(self):
        self.say("anna", "бронь Зал 24.12 14:00-16:00")
        self.now = dt.datetime(2026, 12, 24, 14, 0)
        self.assertEqual(self.say("anna", "отмена 1"), "Бронь №1 уже началась, отменить нельзя.")

    def test_bookings_survive_restart(self):
        self.say("anna", "бронь Зал 24.12 14:00-16:00")
        self.restart()
        self.assertEqual(self.say("anna", "мои"), "№1: Зал, 24.12 14:00–16:00, 3000 ₽")


class AdminTest(BotCase):
    def test_only_admin(self):
        self.assertEqual(self.say("anna", "цена Зал 10"), "Эта команда доступна только администратору.")

    def test_price_change_keeps_old_bookings(self):
        self.say("anna", "бронь Зал 24.12 14:00-16:00")
        self.say("admin", "цена Зал 2000")
        self.assertEqual(self.say("anna", "мои"), "№1: Зал, 24.12 14:00–16:00, 3000 ₽")

    def test_blocked_client(self):
        self.say("admin", "блок anna")
        self.assertEqual(self.say("anna", "бронь Зал 24.12 14:00-16:00"),
                         "Вы не можете бронировать. Свяжитесь с администратором.")

    def test_report(self):
        self.say("anna", "бронь Зал 24.12 14:00-16:00")
        self.say("anna", "бронь Зал 25.12 14:00-15:00")
        self.say("anna", "отмена 2")
        self.assertEqual(self.say("admin", "отчёт 12.2026").splitlines()[0], "Декабрь 2026: броней 1, выручка 3000 ₽.")
        self.assertEqual(self.say("admin", "отчёт 01.2027"), "Январь 2027: броней нет.")


if __name__ == "__main__":
    unittest.main()

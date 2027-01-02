import unittest, importlib, pkgutil, app.mods as m
from app import log

class T(unittest.TestCase):
    def test_run(self):
        n = 0
        for x in pkgutil.iter_modules(m.__path__):
            importlib.import_module('app.mods.' + x.name).run(7); n += 1
        self.assertEqual(n, 45)
        self.assertGreaterEqual(len(log.LINES), 45)

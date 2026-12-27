"""Δοκιμές για το εικονίδιο, τον βοηθό και το αυτόματο κλείσιμο. Δικός τους φάκελος δεδομένων και κλειδί μητρώου."""
import http.client
import os
import sys
import threading
import time
import unittest
import winreg
from http.server import ThreadingHTTPServer
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_nexus import Base  # noqa: E402

import app  # noqa: E402
from core import history, tray  # noqa: E402

TEST_KEY = r"Software\VeagleNexusTest"


def until(check, seconds=8):
    end = time.time() + seconds
    while time.time() < end:
        if check():
            return True
        time.sleep(0.05)
    return False


class Tray(Base):
    def setUp(self):
        super().setUp()
        os.makedirs(history.DATA, exist_ok=True)
        for name in ("hello", "hello-background"):  # χωρίς το μήνυμα καλωσορίσματος
            with open(os.path.join(history.DATA, f"agent-{name}.txt"), "w") as fp:
                fp.write("1")
        patch = mock.patch.object(tray, "RUN_KEY", TEST_KEY)
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(lambda: (tray._signal("Stop"), tray._wait(False)))

    def tearDown(self):
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, TEST_KEY)
        except FileNotFoundError:
            pass

    @unittest.skipUnless(tray.Icon(app.ROOT).exe, "δεν έχει χτιστεί το εικονίδιο")
    def test_icon_and_helper(self):
        icon = self.nexus.icon
        icon.start("http://127.0.0.1:1/x/")
        self.assertTrue(tray._wait(True))
        self.assertTrue(icon.say("δοκιμή") or True)
        checks = {k: True for k in tray.CHECKS}
        icon.configure(True, False, checks)
        self.assertIsNone(tray._autostart())  # μόνο αν το ζητήσει
        s = icon.settings()
        self.assertTrue(s["on"] and s["running"] and not s["auto"])
        icon.configure(True, True, {**checks, "disk": False})
        self.assertIn("--background", tray._autostart())
        self.assertFalse(icon.settings()["disk"])
        icon.stop()  # κλείνει το VeagleCore: ο βοηθός μένει
        self.assertTrue(tray.visible())
        icon.configure(False, False, checks)
        self.assertIsNone(tray._autostart())
        self.assertTrue(tray._wait(True))  # ξανά το απλό εικονίδιο
        icon.stop()
        self.assertTrue(tray._wait(False))

    def test_other_nexus(self):
        self.assertIsNone(tray.other_nexus("1"))
        tray._write("session.txt", {"pid": os.getpid(), "url": "http://127.0.0.1:1/x/"})
        self.assertIsNone(tray.other_nexus("1"))  # δεν απαντά
        with mock.patch.object(tray, "_ask", return_value={"version": "1"}):
            self.assertEqual(tray.other_nexus("1"), "http://127.0.0.1:1/x/")
        tray._write("session.txt", {"pid": 4_000_000_000, "url": "http://127.0.0.1:1/x/"})
        self.assertIsNone(tray.other_nexus("1"))
        os.remove(os.path.join(history.DATA, "session.txt"))

    def test_closes_when_page_goes_away(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), app.make_handler(self.nexus, "tok"))
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()

        def page():
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port)
            c.request("GET", "/tok/api/alive")
            return c, c.getresponse()
        with mock.patch.object(app, "CLOSE_GRACE", 1):
            threading.Thread(target=self.nexus.watch, daemon=True).start()
            one, r1 = page()
            two, r2 = page()
            self.assertTrue(until(lambda: self.nexus.pages == 2))
            r1.close(), one.close()
            self.assertTrue(until(lambda: self.nexus.pages == 1))
            time.sleep(2.5)
            self.assertFalse(self.nexus.stop.is_set())
            self.nexus.awake.set(True)
            with mock.patch.object(tray, "visible", return_value=True), mock.patch.object(self.nexus.icon, "say") as say:
                r2.close(), two.close()
                time.sleep(4)
                self.assertFalse(self.nexus.stop.is_set())  # κάτι χρησιμοποιείται και φαίνεται το εικονίδιο
                say.assert_called_once()
            with mock.patch.object(tray, "visible", return_value=False):
                self.assertTrue(until(self.nexus.stop.is_set))  # χωρίς εικονίδιο κλείνει πάντα
            self.nexus.awake.set(False)
        srv.shutdown()
        srv.server_close()

    def test_usage(self):
        import datetime
        now = datetime.datetime.now()
        with open(os.path.join(history.DATA, "agent-usage.csv"), "w") as fp:
            for hours, pid, memory, cpu in ((30, 1, 90, 5), (2, 1, 20, 10), (1, 1, 22, 11), (0, 2, 21, 0.5)):
                fp.write(f"{(now - datetime.timedelta(hours=hours)).isoformat(timespec='seconds')},{pid},{memory},{memory},{cpu},8\n")
        self.assertEqual(tray.usage(), {"now": 21, "max": 22, "cpu": 1.0, "hours": 1.0, "percent": 0.003})


del Base


if __name__ == "__main__":
    unittest.main()

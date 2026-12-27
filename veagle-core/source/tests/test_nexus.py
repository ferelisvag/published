"""Δοκιμές. Τρέχουν σε προσωρινούς φακέλους, με ψεύτικο Κάδο.
   py -m unittest discover -s tests      (προαιρετικά NEXUS_NEF=<φάκελος με NEF> για δοκιμή με αντίγραφα αληθινών)"""
import glob
import http.client
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

TMP = tempfile.mkdtemp(prefix="nexus-test-")
os.environ["NEXUS_DATA"] = os.path.join(TMP, "data")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

os.environ.setdefault("NEXUS_LANG", "el")  # οι δοκιμές γράφτηκαν για τα ελληνικά
import app  # noqa: E402
from core import companions, history, photo, recycle  # noqa: E402

NEFS = sorted(glob.glob(os.path.join(os.environ.get("NEXUS_NEF", "?"), "*.NEF")))


def jpg(path, size=(400, 300), date=None, orientation=None):
    exif = Image.Exif()
    if date:
        exif.get_ifd(photo.EXIF_IFD)[0x9003] = date
    if orientation:
        exif[0x0112] = orientation
    Image.effect_noise(size, 60).convert("RGB").save(path, "JPEG", exif=exif.tobytes())


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(dir=TMP)
        self.nexus = app.Nexus()
        self.nexus.folders.add(self.dir)

    def p(self, *a):
        return os.path.join(self.dir, *a)

    def preview(self, tool, **options):
        return self.nexus.do_preview({"tool": tool, "folder": self.dir, "options": options})

    def go(self, plan, confirmed=False):
        self.nexus.do_run({"plan": plan["plan"], "confirmed": confirmed})
        while not self.nexus.job.finished:
            time.sleep(0.02)
        return self.nexus.job.state()


class Safety(Base):
    def test_half_written_jpg_is_rejected(self):
        jpg(self.p("a.jpg"))
        data = open(self.p("a.jpg"), "rb").read()
        open(self.p("half.jpg"), "wb").write(data[:len(data) // 2])
        with self.assertRaises(Exception):
            photo.check_image(self.p("half.jpg"), (400, 300))

    def test_save_never_replaces(self):
        open(self.p("x.jpg"), "w").write("δικό μου")
        with self.assertRaises(FileExistsError):
            photo.save_checked(Image.new("RGB", (9, 9)), self.p("x.jpg"), "JPEG")
        self.assertEqual(os.listdir(self.dir), ["x.jpg"])
        self.assertEqual(open(self.p("x.jpg")).read(), "δικό μου")

    def test_run_needs_picked_folder_fresh_plan_and_valid_options(self):
        with self.assertRaises(ValueError):
            self.nexus.do_preview({"tool": "nef_to_jpg", "folder": "C:\\Windows"})
        with self.assertRaises(ValueError):
            self.nexus.do_run({"plan": "xx"})
        with self.assertRaises(ValueError):
            self.preview("resize_images", mode="percent", percent=0)

    def test_bin_refused_on_small_bin_and_usb(self):
        with mock.patch.object(recycle, "_query", return_value=(0, 0)), \
             mock.patch.object(recycle, "_volume_settings", return_value={"MaxCapacity": 1}):
            self.assertIsNone(recycle.problem(self.dir, 1000))
            self.assertIn("δεν χωράνε", recycle.problem(self.dir, 2 << 20))
        with mock.patch.object(recycle, "_volume_settings", return_value={"NukeOnDelete": 1}):
            self.assertIn("απενεργοποιημένος", recycle.problem(self.dir, 1))


class Nef(Base):
    def test_broken_nef_fails_and_stays(self):
        open(self.p("bad.NEF"), "wb").write(b"not a nef" * 500)
        with mock.patch.object(recycle, "problem", return_value=None), mock.patch.object(recycle, "send2trash") as trash:
            plan = self.preview("nef_to_jpg", originals="bin")
            with self.assertRaises(ValueError):
                self.nexus.do_run({"plan": plan["plan"]})
            out = self.go(plan, True)
        self.assertEqual(out["counts"], {"done": 0, "skipped": 0, "failed": 1})
        trash.assert_not_called()
        self.assertTrue(os.path.exists(self.p("bad.NEF")))
        self.assertEqual(os.listdir(self.p("JPG")), [])

    @unittest.skipUnless(NEFS, "χωρίς NEF")
    def test_real_nef(self):
        for n in NEFS[:3]:
            shutil.copy(n, self.dir)
        names = sorted(os.listdir(self.dir))
        open(self.p(names[0][:-4] + ".JPG"), "w").write("υπήρχε")
        fake = mock.Mock(side_effect=os.remove)
        with mock.patch.object(recycle, "problem", return_value=None), mock.patch.object(recycle, "send2trash", fake), \
             mock.patch.object(recycle, "_query", side_effect=[(0, 5), (0, 6), (0, 6), (0, 6)]):
            out = self.go(self.preview("nef_to_jpg", dest="same", originals="bin"), True)
        self.assertEqual(out["counts"], {"done": 2, "skipped": 1, "failed": 0})
        self.assertEqual(open(self.p(names[0][:-4] + ".JPG")).read(), "υπήρχε")
        self.assertTrue(os.path.exists(self.p(names[0])))
        self.assertTrue(out["notes"], "ο Κάδος που δεν επιβεβαιώθηκε πρέπει να αναφερθεί")
        new = self.p(names[1][:-4] + ".jpg")
        with Image.open(new) as im:
            im.load()
            ex, sub = im.getexif(), im.getexif().get_ifd(photo.EXIF_IFD)
            print("\n", im.size, ex.get(0x110), sub.get(0x9003), "ISO", sub.get(0x8827), "|", sub.get(0xA434), "|", ex.get(0x13B))
        self.assertIn("mm", sub[0xA434])
        self.assertEqual(photo.taken_at(new), photo.taken_at(NEFS[1]))


class Resize(Base):
    def test_resize(self):
        jpg(self.p("big.jpg"), (3000, 2000), "2020:01:02 03:04:05", 6)
        jpg(self.p("small.jpg"))
        Image.new("RGBA", (2500, 100), (1, 2, 3, 40)).save(self.p("t.png"))
        before = {f: open(self.p(f), "rb").read() for f in os.listdir(self.dir)}
        out = self.go(self.preview("resize_images"))
        self.assertEqual(out["counts"], {"done": 2, "skipped": 1, "failed": 0})
        with Image.open(self.p("Μικρές 1920", "big.jpg")) as im:
            self.assertEqual(im.size, (1280, 1920))
            self.assertNotIn(0x0112, im.getexif())
        self.assertIsNotNone(photo.taken_at(self.p("Μικρές 1920", "big.jpg")))
        with Image.open(self.p("Μικρές 1920", "t.png")) as im:
            self.assertEqual((im.size, im.getpixel((0, 0))[3]), ((1920, 77), 40))
        for f, data in before.items():
            self.assertEqual(open(self.p(f), "rb").read(), data)
        self.assertEqual(self.preview("resize_images")["count"], 0)


class Rename(Base):
    def test_rename_pairs_collision_undo(self):
        jpg(self.p("DSC_1.JPG"), date="2026:12:20 01:55:10")
        open(self.p("DSC_1.xmp"), "w").write("x")
        jpg(self.p("DSC_2.jpg"), date="2026:12:20 01:55:40")
        jpg(self.p("2026-12-20_0155_001.jpg"), date="2001:01:01 00:00:00")  # πιασμένο όνομα
        jpg(self.p("nodate.jpg"))
        before = sorted(os.listdir(self.dir))
        plan = self.preview("rename_by_date")
        self.assertEqual([r["warn"] for r in plan["table"]["rows"]].count(True), 1)
        self.assertEqual(sorted(os.listdir(self.dir)), before)
        out = self.go(plan)
        self.assertEqual(out["counts"]["failed"], 0)
        now = os.listdir(self.dir)
        for f in ("2026-12-20_0155_002.jpg", "2026-12-20_0155_002.xmp", "2026-12-20_0155_003.jpg", "2001-01-01_0000_001.jpg"):
            self.assertIn(f, now)
        self.assertEqual(self.preview("rename_by_date")["count"], 0)
        self.nexus.do_undo({"id": out["history_id"]})
        self.assertEqual(sorted(os.listdir(self.dir)), before)
        with self.assertRaises(ValueError):
            self.nexus.do_undo({"id": out["history_id"]})

    def test_changed_after_preview_is_left_alone(self):
        jpg(self.p("a.jpg"), date="2026:12:20 01:55:10")
        plan = self.preview("rename_by_date")
        open(self.p("a.jpg"), "ab").write(b"more")
        self.assertEqual(self.go(plan)["counts"]["failed"], 1)
        self.assertEqual(os.listdir(self.dir), ["a.jpg"])

    def test_skip_without_date(self):
        jpg(self.p("a.jpg"))
        self.assertEqual(self.preview("rename_by_date", fallback="skip")["count"], 0)


class Server(Base):
    def test_access(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), app.make_handler(self.nexus, "tok"))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        port = srv.server_port

        def ask(method, path, body=None, **headers):
            c = http.client.HTTPConnection("127.0.0.1", port)
            c.request(method, path, body, headers)
            r = c.getresponse()
            r.read()
            c.close()
            return r.status
        self.assertEqual(ask("GET", "/tok/"), 200)
        self.assertEqual(ask("GET", "/tok/fonts/fonts.css"), 200)
        self.assertEqual(ask("GET", "/bad/"), 403)
        self.assertEqual(ask("GET", "/"), 403)
        self.assertEqual(ask("GET", "/tok/..%2fapp.py"), 404)
        self.assertEqual(ask("GET", "/tok/..%5c..%5capp.py"), 404)
        self.assertEqual(ask("GET", "/tok/", Host="evil.com"), 403)
        self.assertEqual(ask("POST", "/tok/api/start", "{}", Origin="https://evil.com"), 403)
        self.assertEqual(ask("POST", "/tok/api/start", "{}"), 200)
        self.assertEqual(ask("POST", "/tok/api/nope", "{}"), 404)
        self.assertEqual(ask("POST", "/tok/api/start", "[1]"), 400)
        srv.shutdown()
        srv.server_close()


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


class Companions(unittest.TestCase):
    APPS = os.path.join(app.ROOT, "apps")

    def get(self, url):
        import urllib.request
        with urllib.request.urlopen(url, timeout=10) as answer:
            return answer.read().decode()

    def check(self, program, text):
        with mock.patch("webbrowser.open") as browser:
            program.open()
            url = browser.call_args[0][0]
            self.assertIn(text, self.get(url))
            pid = program.process.pid
            program.open()
            self.assertEqual(program.process.pid, pid)  # δεύτερο κλικ: δεν ξεκινά δεύτερη φορά
        program.stop()
        self.assertFalse(program.running())
        with self.assertRaises(OSError):
            self.get(url)

    def test_eye(self):
        self.check(companions.Eye(self.APPS), "Veagle PC Pulse")

    @unittest.skipUnless(companions.find_pwsh(), "λείπει το PowerShell 7")
    def test_toolkit(self):
        self.check(companions.Toolkit(self.APPS), "Veagle Toolkit")

    def wait(self, pc):
        for _ in range(100):
            if not pc.running():
                return
            time.sleep(0.05)
        self.fail("δεν τελείωσε")

    def test_pc_check(self):
        pc = companions.PcCheck(self.APPS)
        with mock.patch.object(companions, "run_as_admin", return_value=None):
            pc.start(True)
            self.wait(pc)
        self.assertEqual((pc.state, pc.last()), ("stopped", None))

        def admin(exe, parameters, folder):
            script = parameters.split('"')[1]
            self.assertIn("-Quick", parameters)
            with self.assertRaises(PermissionError):  # κλειδωμένο όσο τρέχει
                open(script, "a")
            out = os.path.join(pc.home, "Reports", "20261220-101500")
            os.makedirs(out)
            open(os.path.join(out, "report.html"), "w").close()
            return 1
        with mock.patch.object(companions, "run_as_admin", admin), mock.patch.object(companions, "k32", mock.Mock(wraps=companions.k32)) as k32, \
                mock.patch("os.startfile") as opened:
            k32.WaitForSingleObject.side_effect = lambda *a: 0
            k32.CloseHandle.side_effect = lambda handle: 1 if handle == 1 else mock.DEFAULT
            pc.start(True)
            self.wait(pc)
        self.assertEqual((pc.state, pc.last()), ("done", "20/12/2026, 10:15"))
        opened.assert_called_once()


if __name__ == "__main__":
    unittest.main()

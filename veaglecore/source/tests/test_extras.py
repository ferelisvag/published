"""Μετρήσεις, αναφορές, δίκτυο, κινητό, QR και powertools. Δεν βγαίνει στο internet: τα sites είναι ψεύτικα, στον ίδιο υπολογιστή."""
import datetime
import http.client
import http.server
import os
import re
import shutil
import sys
import threading
import time
import unittest
import zipfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_nexus import Base, app, jpg  # noqa: E402

from core import extras, folders, history, machine, net, phone, power, prepare, qr, reports, shortcuts, store, tasks, together  # noqa: E402


def run(function, **args):
    task = tasks.Task("test", function, args)
    task.start()
    task.thread.join(60)
    return task


class Holding(Base):
    def test_finds_the_program(self):
        import subprocess
        root = self.dir + os.sep
        with open(self.p("έκθεση.txt"), "w") as fp:
            fp.write("x")
        os.mkdir(self.p("μέσα"))
        stick = {"path": root, "name": "x", "free": 1, "total": 2, "stick": True}
        wait = "import sys,time;f=open(sys.argv[1]);print(1,flush=True);time.sleep(60)"
        with mock.patch.object(machine, "drives", lambda: [stick]), mock.patch.object(machine, "_refused", lambda: [("10:15", "WINWORD.EXE")]):
            p = subprocess.Popen([sys.executable, "-c", wait, self.p("έκθεση.txt")], cwd=self.p("μέσα"), stdout=subprocess.PIPE)
            try:
                p.stdout.readline()
                out = run(machine.holding, drive=root).result
                rows = out["tables"][0]["rows"]
                self.assertTrue(rows and all("python" in r[0].lower() for r in rows), rows)
                self.assertTrue({r[1] for r in rows} & {"έκθεση.txt", "μέσα"})
                self.assertEqual(out["tables"][1]["rows"], [["10:15", "WINWORD.EXE"]])
                few = [__import__("psutil").Process(x) for x in {p.pid, os.getpid(), *(c.pid for c in __import__("psutil").Process(p.pid).children())}]
                with mock.patch.object(machine, "users_of", lambda path: None), mock.patch.object(machine.psutil, "process_iter", lambda: few):  # δίσκος που δεν απαντά: ο δεύτερος τρόπος
                    self.assertTrue(run(machine.holding, drive=root).result["tables"][0]["rows"])
                self.assertTrue(os.path.exists(self.p("έκθεση.txt")))
                self.assertIsNone(p.poll())  # δεν έκλεισε τίποτα
            finally:
                for child in __import__("psutil").Process(p.pid).children():
                    child.kill()
                p.kill()
                p.wait()
                p.stdout.close()
            with mock.patch.object(machine.psutil, "process_iter", lambda: []):
                self.assertEqual([t["title"] for t in run(machine.holding, drive=root).result["tables"]], ["Αρνήσεις των Windows, τελευταίες 24 ώρες"])
            stick["stick"] = False
            self.assertTrue(run(machine.holding, drive=root).error)


class Six(Base):
    """Αρχείο που δεν σβήνεται, στικάκι που δεν γράφει, σύγκριση, λίστα, πριν το format, ομάδες."""

    def write(self, *parts, data=b"x", when=1_700_000_000):
        path = self.p(*parts)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fp:
            fp.write(data)
        os.utime(path, (when, when))
        return path

    def test_locked(self):
        import subprocess
        path = self.write("a", "έκθεση.txt")
        p = subprocess.Popen([sys.executable, "-c", "import sys,time;f=open(sys.argv[1]);print(1,flush=True);time.sleep(60)", path], stdout=subprocess.PIPE)
        try:
            p.stdout.readline()
            for name in ("έκθεση.txt", ""):
                out = run(machine.locked, folder=self.p("a"), name=name).result
                self.assertIn("python", out["tables"][0]["rows"][0][0].lower())
                self.assertEqual(out["tables"][0]["rows"][0][1], "έκθεση.txt")
            self.assertEqual(machine.may_delete(path), 32)
            self.assertTrue(machine.busy(path))
            for i in range(3000):  # φάκελος με πολλά αρχεία: πρέπει να τελειώνει, όχι να μένει στη μέση
                open(self.p("a", f"{i}.tmp"), "w").close()
            begin = time.monotonic()
            many = run(machine.locked, folder=self.p("a"), name="").result
            self.assertLess(time.monotonic() - begin, 20)
            self.assertEqual({r[1] for r in many["tables"][0]["rows"]}, {"έκθεση.txt"})
            self.assertEqual(len(os.listdir(self.p("a"))), 3001)
            self.assertFalse(machine.busy(self.p("a", "1.tmp")))
            self.assertIsNone(p.poll())
        finally:
            for child in __import__("psutil").Process(p.pid).children():
                child.kill()
            p.kill()
            p.wait()
            p.stdout.close()
        with mock.patch.object(machine.psutil, "process_iter", lambda: []):
            free = run(machine.locked, folder=self.p("a"), name="έκθεση.txt").result
            self.assertEqual(free["tables"], [])
            self.assertIn("δεν βλέπω κάτι", free["notes"][0])
            os.chmod(path, 0o444)
            self.assertTrue(any("ανάγνωση" in n for n in run(machine.locked, folder=self.p("a"), name="έκθεση.txt").result["notes"]))
            os.chmod(path, 0o666)
            system = run(machine.locked, folder=os.path.join(os.environ["SystemRoot"], "System32", "drivers", "etc"), name="hosts").result
            self.assertIn("Μην το σβήσεις", system["notes"][0])
        self.assertTrue(os.path.exists(path))
        self.assertTrue(run(machine.locked, folder=self.p("a"), name="λείπει.txt").error)
        for bad in ("..", "a\\b", "c:x", 5):
            with self.assertRaises(ValueError):
                extras.clean("locked", {"folder": "x", "name": bad}, lambda d: "x")
        self.assertEqual(extras.clean("locked", {"folder": "x"}, lambda d: "x"), {"folder": "x", "name": ""})

    def test_no_write(self):
        stick = {"path": self.dir + os.sep, "name": "x", "free": 1 << 30, "total": 1 << 31, "stick": True}
        nothing = {"forbidden": False, "protected": False, "_volume": ("NTFS", False)}

        def ask(**over):
            with mock.patch.object(machine, "drives", lambda: [stick]):
                patches = [mock.patch.object(machine, k, lambda *a, v=v: v) for k, v in {**nothing, **over}.items()]
                for x in patches:
                    x.start()
                try:
                    return run(machine.no_write, drive=stick["path"]).result
                finally:
                    for x in patches:
                        x.stop()
        self.assertEqual(ask()["facts"][0][1], "Γράφει κανονικά")
        self.assertEqual(os.listdir(self.dir), [])  # το δοκιμαστικό έφυγε
        self.assertTrue(any("4 GB" in n for n in ask(_volume=("FAT32", False))["notes"]))
        for over, answer in (({"try_write": 5, "forbidden": True}, "Το απαγορεύουν τα Windows"), ({"try_write": 19}, "Είναι κλειδωμένο"), ({"try_write": 5, "protected": True}, "Είναι κλειδωμένο"),
                             ({"try_write": 112}, "Είναι γεμάτο"), ({"try_write": 5}, "Δεν έχεις δικαίωμα"), ({"try_write": 1117}, "Μάλλον έχει χαλάσει")):
            self.assertEqual(ask(**over)["facts"][0][1], answer)
        stick["free"] = 0
        self.assertEqual(ask()["facts"][0][1], "Είναι γεμάτο")
        self.assertIn(machine.forbidden(), (True, False))
        self.assertTrue(machine._volume(os.environ["SystemDrive"] + "\\")[0])
        self.assertFalse(machine.protected("\\\\.\\" + os.environ["SystemDrive"]))

    def test_compare(self):
        for side in "ab":
            self.write(side, "ίδιο.txt")
            self.write(side, "υπο", "μέγεθος.txt", data=b"x" * (1 + (side == "b")))
            self.write(side, "περιεχόμενο.txt", data=side.encode(), when=1_700_000_000 + 9000 * (side == "b"))
            self.write(side, "ώρα.txt", when=1_700_000_000 + 9000 * (side == "b"))
            self.write(side, "κρυμμένη αλλαγή.txt", data=side.encode())
        self.write("a", "μόνο α.txt")
        self.write("b", "νέος", "μόνο β.txt")
        out = run(folders.compare, a=self.p("a"), b=self.p("b"), exact=False).result
        left, right, differ = ([r[0] for r in t["rows"]] for t in out["tables"])
        self.assertEqual((left, right), (["μόνο α.txt"], [os.path.join("νέος", "μόνο β.txt")]))
        self.assertEqual(set(differ), {os.path.join("υπο", "μέγεθος.txt"), "περιεχόμενο.txt"})
        self.assertEqual(out["facts"][2][1], "3")
        exact = run(folders.compare, a=self.p("a"), b=self.p("b"), exact=True).result
        self.assertIn("κρυμμένη αλλαγή.txt", [r[0] for r in exact["tables"][2]["rows"]])
        self.assertTrue(run(folders.compare, a=self.p("a"), b=self.p("a"), exact=False).error)
        self.assertTrue(run(folders.compare, a=self.dir, b=self.p("a"), exact=False).error)
        with mock.patch.object(folders, "same", side_effect=PermissionError):
            hidden = run(folders.compare, a=self.p("a"), b=self.p("b"), exact=True).result
            self.assertTrue(any("δεν διαβάστηκαν" in n for n in hidden["notes"]))  # δεν λέει ποτέ «ίδιο» χωρίς να ξέρει
            self.assertEqual(hidden["facts"][2][1], "0")

    def test_listing(self):
        for i in range(5):
            self.write("υπο", f"{i}.JPG", data=b"x" * 2048)
        self.write("α.txt")
        with mock.patch.object(folders, "SHOWN", 3):
            out = run(folders.listing, folder=self.dir, deep=True).result
        table = out["tables"][0]
        self.assertEqual((len(table["rows"]), table["show"]), (6, 3))
        self.assertEqual(table["rows"][1][:3] + table["rows"][1][4:5], ["υπο", "0.JPG", "JPG", "2048"])
        self.assertTrue(any("Excel" in n for n in out["notes"]))
        self.assertEqual(len(run(folders.listing, folder=self.dir, deep=False).result["tables"][0]["rows"]), 1)
        with mock.patch.object(folders, "LISTED", 2):
            self.assertTrue(any("πάρα πολλά" in n for n in run(folders.listing, folder=self.dir, deep=True).result["notes"]))

    def test_before_format(self):
        asked = []

        def netsh(command, **more):
            asked.append(command)
            clear = "key=clear" in command
            with open(os.path.join(command.split('folder="')[1].split('"')[0], "Wi-Fi-Σπίτι.xml"), "w", encoding="utf-8") as fp:
                fp.write("<protected>false</protected><keyMaterial>μυστικό</keyMaterial>" if clear else "<protected>true</protected>")
        with mock.patch.object(prepare.subprocess, "run", netsh), mock.patch.object(prepare.machine, "save_drivers", side_effect=ValueError("Δεν δόθηκε άδεια")) as drivers, \
                mock.patch.object(prepare, "save_winget") as winget, mock.patch.object(prepare.machine, "_installed", lambda: [("=κακό", {}), ("Πρόγραμμα", {"DisplayVersion": "1"})]):
            out = run(prepare.before_format, folder=self.dir, winget=False, keys=False, drivers=False).result
            home = out["facts"][0][1]
            self.assertEqual(set(os.listdir(home)), {"Προγράμματα.csv", "Δίκτυα Wi-Fi", "Διάβασέ με.txt"})
            self.assertNotIn("key=clear", asked[0])
            winget.assert_not_called()  # χωρίς τσεκ δεν ρωτά κανέναν στο internet
            drivers.assert_not_called()
            with open(os.path.join(home, "Προγράμματα.csv"), encoding="utf-8-sig") as fp:
                self.assertIn("'=κακό", fp.read())
            shutil.move(home, self.p("παλιό"))
            more = run(prepare.before_format, folder=self.dir, winget=True, keys=True, drivers=True).result
            self.assertIn("key=clear", asked[1])
            self.assertTrue(any("Μην τον στείλεις" in n for n in more["notes"]))
            self.assertTrue(any("Δεν δόθηκε άδεια" in n for n in more["notes"]))
            self.assertTrue(winget.called)
        with mock.patch.object(prepare.subprocess, "run"):
            self.assertEqual(prepare.save_wifi(self.p("κενό"), True), (0, 0))
        self.assertFalse(os.path.exists(self.p("κενό")))

    def test_together(self):
        path, opened = self.write("α.txt"), []
        app_item, web_item = {"kind": "app", "value": "Some.App!x", "name": "ό,τι"}, {"kind": "web", "value": "ferelis.gr", "name": ""}
        sets = [{"name": " Δουλειά ", "items": [{"kind": "path", "value": path, "name": "α.txt"}, app_item, web_item, web_item]}]
        with mock.patch.dict(together._apps, {"Some.App!x": "Εφαρμογή"}, clear=True), mock.patch.object(together.os, "startfile", opened.append):
            with self.assertRaises(ValueError):
                together.save(sets, set())  # διαδρομή που δεν διάλεξε ο χρήστης
            saved = together.save(sets, {path})
            self.assertEqual([(i["kind"], i["name"]) for i in saved[0]["items"]], [("path", "α.txt"), ("app", "Εφαρμογή"), ("web", "https://ferelis.gr")])
            together.save(saved, set())  # όσα ήταν ήδη μέσα μένουν
            self.assertEqual(opened, [])
            self.assertEqual(together.start(0), {"opened": 3, "failed": []})
            self.assertEqual(opened, [path, "shell:AppsFolder\\Some.App!x", "https://ferelis.gr"])
            os.remove(path)
            self.assertEqual(together.start(0)["failed"], ["α.txt"])
            for bad in (1, -1, True, "0", None):
                with self.assertRaises(ValueError):
                    together.start(bad)
            for bad in ("javascript:alert(1)", "file:///c:/x", "calc", "http://a b.gr", 'http://a.gr/"'):
                with self.assertRaises(ValueError):
                    together.web(bad)
            for bad in ([{"name": "", "items": [web_item]}], [{"name": "α", "items": []}], [{"name": "α", "items": [{"kind": "app", "value": "άλλο"}]}], "x", [5]):
                with self.assertRaises(ValueError):
                    together.save(bad, set())
        with self.assertRaises(ValueError):
            store.clean("sets", [])  # γράφεται μόνο με τον έλεγχο του together


class Files(Base):
    def test_old_and_long(self):
        for name, years in (("old.bin", 5), ("new.bin", 0)):
            with open(self.p(name), "wb") as fp:
                fp.write(b"x" * 2000)
            when = time.time() - years * 366 * 86400
            os.utime(self.p(name), (when, when))
        with mock.patch.object(reports, "max", lambda m, a, b: max(m, a), create=True):  # η ημέρα δημιουργίας είναι σημερινή
            out = run(reports.old_files, folder=self.dir, years=2, mb=0).result
        self.assertEqual([r[0] for r in out["tables"][0]["rows"]], ["old.bin"])
        self.assertEqual(run(reports.old_files, folder=self.dir, years=2, mb=0).result["tables"][0]["rows"], [])  # μόλις ήρθε στον υπολογιστή
        out = run(reports.long_paths, folder=self.dir, length=len(self.p("old.bin"))).result
        self.assertEqual(len(out["tables"][0]["rows"]), 2)

    def test_search_inside_documents(self):
        with open(self.p("a.txt"), "w", encoding="cp1253") as fp:
            fp.write("Το ΣΥΜΒΌΛΑΙΟ της ασφάλειας")
        with zipfile.ZipFile(self.p("b.docx"), "w") as z:  # το Word σπάει μια λέξη σε κομμάτια
            z.writestr("word/document.xml", "<w:p><w:r><w:t>Νέο συμβό</w:t></w:r><w:r><w:t>λαιο &amp; όροι</w:t></w:r></w:p><w:p><w:t>τέλος</w:t></w:p>")
        os.mkdir(self.p("μέσα"))
        with zipfile.ZipFile(self.p("μέσα/c.xlsx"), "w") as z:
            z.writestr("xl/sharedStrings.xml", "<si><t>συμβολαιος</t></si><si><t>άλλο</t></si>")
        with open(self.p("χαλασμένο.pdf"), "wb") as fp:
            fp.write(b"%PDF-1.4 nothing")
        open(self.p("παλιό.doc"), "w").close()
        out = run(reports.search_text, folder=self.dir, deep=True, words="συμβόλαιο").result
        self.assertEqual({r[0] for r in out["tables"][0]["rows"]}, {"a.txt", "b.docx", os.path.join("μέσα", "c.xlsx")})
        self.assertEqual(len(out["notes"]), 2)
        self.assertEqual(len(run(reports.search_text, folder=self.dir, deep=False, words="ΣΥΜΒΟΛΑΙΟ").result["tables"][0]["rows"]), 2)
        self.assertEqual(len(run(reports.search_text, folder=self.dir, deep=False, words="& οροι").result["tables"][0]["rows"]), 1)
        self.assertTrue(run(reports.search_text, folder=self.dir, deep=False, words="α").error)

    def test_places(self):
        self.assertAlmostEqual(reports._degrees((37, 58, 48), "N\0"), 37.98)
        self.assertAlmostEqual(reports._degrees((74, 0, 0), b"W"), -74)
        self.assertIsNone(reports._degrees((1, 2), "N"))
        cities = reports.Cities()
        self.assertTrue(cities.near(37.98, 23.73).startswith("Athens"))
        self.assertFalse(re.search("[A-Z]{2}$", cities.near(-40, -120)))

    def test_cameras(self):
        jpg(self.p("a.jpg"), date="2024:07:15 10:00:00")
        shutil.copy(self.p("a.jpg"), self.p("b.jpg"))
        out = run(reports.cameras, folder=self.dir, deep=False).result
        self.assertEqual(out["facts"][0][1], "2")
        self.assertIsNone(run(reports.photo_map, folder=self.dir, deep=False).error)


class Tasks(Base):
    def test_cancel_and_errors(self):
        def slow(task, args):
            while True:
                task.step("x")
                task.wait(0.01)

        def broken(task, args):
            raise ZeroDivisionError
        task = tasks.Task("x", slow, {})
        task.start()
        task.cancel()
        task.thread.join(5)
        self.assertTrue(task.finished and task.cancelled)
        with mock.patch.object(history, "log") as log:
            self.assertTrue(run(broken).error)
            self.assertTrue(log.called)

    def test_shows_only_results(self):
        open(self.p("a.txt"), "w").close()
        task = run(lambda t, a: {"tables": [{"paths": [self.p("a.txt"), None]}]})
        with mock.patch("subprocess.Popen") as popen:
            task.show(self.p("a.txt"))
            self.assertTrue(popen.called)
            for bad in ("C:\\Windows\\notepad.exe", None, self.dir):
                with self.assertRaises(ValueError):
                    task.show(bad)

    def test_checks_what_the_page_sends(self):
        def folder(data):
            raise ValueError
        for kind, given in (("x", {}), ("programs", None), ("old_files", {"folder": "C:\\"}), ("disk_speed", {"drive": "C:\\Windows"}), ("follow", {"url": " "}), ("follow", {"url": "a" * 3000})):
            with self.assertRaises(ValueError, msg=kind):
                extras.clean(kind, given, folder)
        self.assertEqual(extras.clean("real_size", {"drive": "F:\\", "sure": "true"}, folder), {"drive": "F:\\", "sure": False})
        with self.assertRaises(ValueError):
            extras.clean("old_files", {"folder": "x", "years": 0, "mb": 1}, lambda d: d["folder"])

    def test_through_the_app(self):
        self.nexus.folders.add(self.dir)
        self.nexus.do_task_start({"id": "long_paths", "args": {"folder": self.dir, "length": 100}})
        self.nexus.task.thread.join(10)
        self.assertTrue(self.nexus.do_task({})["finished"])
        self.assertFalse(self.nexus.task_on())


class Machine(Base):
    def test_system_drive_is_never_filled(self):
        for drive in ("C:\\", "Q:\\"):
            self.assertTrue(run(machine.real_size, drive=drive, sure=True).error)

    def stick(self, fake=None, sure=True):
        """Ένας φάκελος παίζει τον ρόλο του στικακιού, με 40 MB ελεύθερα."""
        drive = {"path": self.dir, "name": "Test", "total": 1 << 26, "free": 1 << 26, "stick": True}
        with mock.patch.object(machine, "_drive", return_value=drive), mock.patch.object(machine.shutil, "disk_usage", return_value=mock.Mock(free=(16 << 20) + 6 * machine.BLOCK)), \
                mock.patch.object(history, "log"), mock.patch.object(machine, "_fill", fake or machine._fill):
            return run(machine.real_size, drive=self.dir, sure=sure)

    def test_genuine_and_fake_stick(self):
        real = self.stick().result
        self.assertEqual(real["facts"][2][1], real["facts"][3][1])
        self.assertEqual(os.listdir(self.dir), [])
        written = []

        def fill(base, i):  # ό,τι γράφεται πάνω από τα 12 MB γυρίζει αλλιώτικο
            written.append(i)
            return machine_fill(base, i if len(written) <= 6 or i < 3 else i + 100)
        machine_fill = machine._fill
        fake = self.stick(fill).result
        self.assertNotEqual(fake["facts"][2][1], fake["facts"][3][1])
        self.assertEqual(os.listdir(self.dir), [])

    def test_stick_with_files_or_no_permission(self):
        self.assertTrue(self.stick(sure=False).error)
        open(self.p("photo.jpg"), "w").close()
        self.assertIn("photo.jpg", self.stick().error)
        self.assertEqual(os.listdir(self.dir), ["photo.jpg"])

    def test_winget_table(self):
        text = ("\r   - \r   \\ \rΌνομα            Αναγνωριστικό   Έκδοση  Διαθέσιμο\r\n" + "-" * 50 + "\r\nGit              Git.Git         2.40    2.51\r\n7-Zip 24.0 (x64) 7zip.7zip       24.0    25.1\r\n2 αναβαθμίσεις διαθέσιμες.\r\n")
        self.assertEqual(machine.parse_winget(text), [["Git", "Git.Git", "2.40", "2.51"], ["7-Zip 24.0 (x64)", "7zip.7zip", "24.0", "25.1"]])
        self.assertEqual(machine.parse_winget("No installed package found"), [])

    def test_programs(self):
        self.assertGreater(len(run(machine.programs).result["tables"][0]["rows"]), 3)

    def test_drivers_need_permission(self):
        with mock.patch.object(machine.companions, "run_as_admin", return_value=None):
            self.assertTrue(run(machine.save_drivers, folder=self.dir).error)
        self.assertEqual(os.listdir(self.dir), [])


class Site(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        codes = {"/go": 302, "/loop": 302, "/meta": 200, "/": 200, "/ok": 200, "/private": 403}
        code = codes.get(self.path, 404)
        body = {"/": b'<a href="/ok">1</a><a href="/ok#x">2</a><a href="/gone">3</a><img src="/private"><a href="mailto:x@y.z">4</a><a href="http://[bad">5</a>',
                "/meta": b'<meta http-equiv="refresh" content="0; url=/ok">'}.get(self.path, b"hi")
        self.send_response(code)
        if code == 302:
            self.send_header("Location", "/meta" if self.path == "/go" else "/loop")
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(body)
    do_HEAD = do_GET


class Network(Base):
    def setUp(self):
        super().setUp()
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def test_follow(self):
        out = run(net.follow, url=self.url + "/go").result
        self.assertEqual([r[1].rsplit("/", 1)[1] for r in out["tables"][0]["rows"]], ["go", "meta", "ok"])
        self.assertIsNone(run(net.follow, url=self.url + "/loop").error)
        self.assertTrue(run(net.follow, url="file:///c:/windows").error)

    def test_dead_links(self):
        out = run(net.dead_links, url=self.url).result
        self.assertEqual([f[1] for f in out["facts"]], ["3", "1", "1"])
        self.assertTrue(run(net.dead_links, url=self.url + "/x").error)

    def test_sites(self):
        out = run(net.sites, sites=self.url + "/ok\n" + self.url + "/gone").result["tables"][0]
        self.assertEqual(len(out["rows"]), 2)
        self.assertEqual(len(store.get("sites")), 2)

    def test_addresses(self):
        self.assertEqual(net.address("ferelis.gr"), "https://ferelis.gr/")
        self.assertEqual(net.address("http://παράδειγμα.gr/α β".replace(" ", "")), "http://xn--hxajbheg2az3al.gr/%CE%B1%CE%B2")
        for bad in ("", "a b", "javascript:x()", "ftp://x"):
            with self.assertRaises(ValueError):
                net.address(bad)
        self.assertEqual(net.mac_of("3c:7c:3f:12:ab:90"), "3C-7C-3F-12-AB-90")
        for bad in ("", "ff-ff-ff-ff-ff-ff", "3C7C3F12AB", "3C-7C-3F-12-AB-90<"):
            with self.assertRaises(ValueError):
                net.mac_of(bad)

    def test_wifi_advice(self):
        self.assertEqual([net.channel(m) for m in (2412, 2437, 2472, 5180, 5500, 5955)], [1, 6, 13, 36, 100, 1])
        low, _ = net.advise([("mine", 2412, -30, True), ("mine", 2412, -35, False), ("a", 2437, -40, False), ("b", 2462, -60, False)])
        self.assertEqual(min(low, key=low.get), 1)  # το δικό μου δίκτυο δεν με ενοχλεί

    def test_outages(self):
        log, alive = net.Outages(), [True]
        store.put("outages", [])
        with mock.patch.object(net, "_alive", lambda: alive[0]), mock.patch.object(net, "ping", return_value=True), mock.patch.object(net, "gateway", return_value="10.0.0.1"), mock.patch.object(net.Outages, "EVERY", 1.05):
            log.start()
            alive[0] = False
            self.wait(lambda: log.state()["down"])
            alive[0] = True
            self.wait(lambda: not log.state()["down"])
            log.stop()
        out = log.state()
        self.assertFalse(out["on"])
        self.assertEqual(len(out["tables"][0]["rows"]), 1)
        self.assertEqual(out["facts"][1][1], "1")

    def wait(self, ready):
        end = time.time() + 12
        while not ready():
            self.assertLess(time.time(), end)
            time.sleep(0.05)


class FromPhone(Base):
    def setUp(self):
        super().setUp()
        self.phone = phone.Phone()
        self.phone.start(self.dir, "127.0.0.1")
        self.addCleanup(self.phone.stop)
        self.host, self.token = re.fullmatch(r"http://([^/]+)/([^/]+)/", self.phone.url).groups()

    def send(self, path, body=b"data", method="POST", **headers):
        c = http.client.HTTPConnection(self.host, timeout=5)
        c.request(method, path, body, headers)
        r = c.getresponse()
        out = r.status, r.read()
        c.close()
        return out

    def test_files_arrive_and_never_replace(self):
        self.assertEqual(self.send(f"/{self.token}/", None, "GET")[0], 200)
        for _ in range(2):
            self.assertEqual(self.send(f"/{self.token}/put?name=%CE%B1%20b.jpg")[0], 200)
        self.assertEqual(self.send(f"/{self.token}/put?name=..%2F..%5Cevil%3A.txt")[0], 200)
        self.assertEqual(sorted(os.listdir(self.dir)), ["evil_.txt", "α b 2.jpg", "α b.jpg"])
        self.assertEqual(len(self.phone.state()["files"]), 3)

    def test_strangers(self):
        for path, method, more in (("/x/", "GET", {}), ("/", "GET", {}), (f"/{self.token}/other", "POST", {}), (f"/{self.token}/../x", "GET", {}), (f"/{self.token}/put?name=a", "POST", {"Host": "evil.com"}), (f"/{self.token}/put?name=a", "POST", {"Origin": "http://evil.com"})):
            self.assertEqual(self.send(path, b"", method, **more)[0], 404, path)
        self.assertEqual(os.listdir(self.dir), [])

    def test_cut_transfer_leaves_nothing(self):
        import socket
        with socket.create_connection(self.host.split(":")) as s:
            s.sendall(f"POST /{self.token}/put?name=a.jpg HTTP/1.1\r\nHost: {self.host}\r\nContent-Length: 100\r\n\r\nhalf".encode())
        end = time.time() + 5
        while self.phone.active or not os.listdir(self.dir) == []:
            self.assertLess(time.time(), end)
            time.sleep(0.05)
        self.phone.stop()
        self.assertEqual(os.listdir(self.dir), [])

    def test_names(self):
        self.assertEqual([phone.safe(n) for n in ("", "con.txt", "a/b\\c.jpg", "...")], ["file", "file.txt", "c.jpg", "file"])


def read_qr(grid):
    """Διαβάζει τον κωδικό με άλλη σειρά από αυτή που τον έφτιαξε: μάσκα από τα bits μορφής, μετά τα δεδομένα."""
    n = len(grid)
    version = (n - 17) // 4
    shape = sum(grid[i if i < 6 else i + 1 if i < 8 else n - 15 + i][8] << i for i in range(15))
    mask = next(m for m in range(8) if qr.format_bits(m) == shape)
    spots = qr.ALIGN[version - 1]

    def fixed(y, x):
        if y == 6 or x == 6 or (y < 9 and (x < 9 or x > n - 9)) or (y > n - 9 and x < 9):
            return True
        if version >= 7 and ((y < 6 and x > n - 12) or (x < 6 and y > n - 12)):
            return True
        return any(abs(y - a) < 3 and abs(x - b) < 3 for a in spots for b in spots if (a, b) not in ((6, 6), (6, n - 7), (n - 7, 6)))
    bits, right, up = "", n - 1, True
    while right > 0:
        right -= right == 6
        for y in range(n - 1, -1, -1) if up else range(n):
            bits += "".join(str(grid[y][x] ^ (qr.MASKS[mask](y, x) == 0)) for x in (right, right - 1) if not fixed(y, x))
        right, up = right - 2, not up
    count, groups = qr.SIZES[version - 1]
    words, blocks = iter(int(bits[i:i + 8], 2) for i in range(0, len(bits) // 8 * 8, 8)), [[] for _ in groups]
    for i in range(max(groups)):
        for b, length in zip(blocks, groups):
            if i < length:
                b.append(next(words))
    extra = [[] for _ in groups]
    for _ in range(count):
        for e in extra:
            e.append(next(words))
    for b, e in zip(blocks, extra):
        assert qr.correction(b, count) == e
    text = "".join(format(w, "08b") for b in blocks for w in b)
    size = 8 if version < 10 else 16
    length = int(text[4:4 + size], 2)
    return bytes(int(text[4 + size + i * 8:12 + size + i * 8], 2) for i in range(length)).decode()


class Codes(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(qr.correction([32, 91, 11, 120, 209, 114, 220, 77, 67, 64, 236, 17, 236, 17, 236, 17], 10), [196, 35, 39, 119, 235, 215, 231, 226, 93, 23])
        self.assertEqual((qr.format_bits(0), qr.version_bits(7)), (0b101010000010010, 0b000111110010010100))

    def test_reads_back(self):
        for text in ["a", "WIFI:T:WPA;S:Σπίτι;P:κωδικός\\;1;;", *["x" * n for n in (14, 26, 42, 62, 84, 106, 122, 152, 180, 213)]]:
            self.assertEqual(read_qr(qr.matrix(text)), text)
        for bad in ("", "x" * 214):
            with self.assertRaises(ValueError):
                qr.matrix(bad)


class Power(Base):
    def test_every_command(self):
        rows = [r for g in power.GROUPS for r in g[2]]
        self.assertEqual(len({r[0] for r in rows}), len(rows))
        for r in rows:
            self.assertEqual(len(r), 6)
            self.assertFalse(re.search("[α-ωΑ-Ω]", r[3] + r[5]), r)
            self.assertTrue(os.path.isfile(power._path(power._parts(r[0])[0]) or ""), r[0])
        self.assertFalse(power.here("mmc.exe not-there.msc"))

    def test_only_known_commands(self):
        with mock.patch("os.startfile") as start:
            for bad in (None, "cmd.exe", "control.exe ncpa.cpl & calc"):
                with self.assertRaises(ValueError):
                    power.launch(bad)
            self.assertFalse(start.called)
            power.launch("control.exe ncpa.cpl")
            self.assertTrue(start.call_args[0][0].lower().endswith("control.exe"))

    def test_shortcut(self):
        with mock.patch("core.backup.known_folder", return_value=self.dir), mock.patch.object(history, "log"):
            names = [power.shortcut("control.exe ncpa.cpl")["name"] for _ in range(2)]
        self.assertEqual(names[1], names[0] + " 2")
        self.assertTrue(shortcuts.target(self.p(names[0] + ".lnk")).lower().endswith("control.exe"))


class Home(Base):
    def test_every_tool_is_listed_once(self):
        def read(name):
            with open(os.path.join(app.ROOT, "web", name), encoding="utf-8") as fp:
                return fp.read()
        listed = re.findall(r'\["([\w/-]+)", "(\w+)", ', read("home.js").split("const CATALOG")[1].split("const FIRST")[0])
        real = ["backup" if t["id"] == "backup" else "tool/" + t["id"] for t in self.nexus.do_start({})["tools"]]
        real += ["x/" + (m[1] or m[2]) for name in ("extra.js", "small.js") for m in re.finditer(r'(?m)^  (?:"([\w-]+)"|(\w+)): \{ cat: ', read(name))]
        real += ["app/" + g for g in re.findall(r'(?m)^  (\w+): \{.*(?:link|app): "', read("guides.js"))]
        real += ["pc"] + re.findall(r'"#((?:quick/\w+|space|agent))"\]', read("app.js"))
        self.assertEqual(sorted(k for k, _ in listed), sorted(real))
        self.assertGreater(len(real), 60)
        kinds = re.findall(r'(\w+): L\(', read("home.js").split("const CATALOG")[0])
        self.assertLessEqual({k for _, k in listed}, set(kinds))

    def test_stars_are_kept(self):
        self.nexus.do_store({"name": "stars", "items": [{"id": "space", "x": 1}]})
        self.assertEqual(self.nexus.do_start({})["stars"], ["space"])
        self.assertEqual(self.nexus.do_start({})["panel"], [])
        for bad in ([{"id": ""}], ["space"]):
            with self.assertRaises(ValueError):
                self.nexus.do_store({"name": "stars", "items": bad})


class Saved(Base):
    def test_reminders(self):
        good = [{"name": "ΚΤΕΟ", "date": datetime.date.today().isoformat(), "more": "x"}]
        self.assertEqual(self.nexus.do_store({"name": "reminders", "items": good})["items"], [{k: good[0][k] for k in ("name", "date")}])
        for bad in ([{"name": "a", "date": "32/1"}], [{"name": "", "date": "2026-01-01"}], "x", [3]):
            with self.assertRaises(ValueError):
                self.nexus.do_store({"name": "reminders", "items": bad})
        with self.assertRaises(ValueError):
            self.nexus.do_store({"name": "outages", "items": []})
        with self.assertRaises(KeyError):
            self.nexus.do_store({"name": "../x"})


if __name__ == "__main__":
    unittest.main()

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

from core import extras, history, machine, net, phone, power, qr, reports, shortcuts, store, tasks  # noqa: E402


def run(function, **args):
    task = tasks.Task("test", function, args)
    task.start()
    task.thread.join(60)
    return task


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

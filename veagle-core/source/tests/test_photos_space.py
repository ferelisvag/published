"""Δοκιμές για RAW κάθε μάρκας, HEIC, τα διπλά αρχεία και τη μέτρηση χώρου."""
import io
import os
import struct
import sys
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_nexus import Base, jpg  # noqa: E402

import numpy  # noqa: E402
import pillow_heif  # noqa: E402
from PIL import Image  # noqa: E402

from core import drop, photo, recycle, space  # noqa: E402

DATE = "2024:05:06 07:08:09"


def exif(date=DATE):
    e = Image.Exif()
    e[0x0110] = "Test Cam"
    e.get_ifd(photo.EXIF_IFD)[0x9003] = date
    return e


def heic(path, orientation=None):
    e = exif()
    if orientation:
        e[photo.ORIENTATION] = orientation
    heif = pillow_heif.from_pillow(Image.effect_noise((320, 200), 60).convert("RGB"))
    heif.save(path, exif=e.tobytes(), quality=80)


def dng(path):
    """Ένα μικρό αλλά αληθινό RAW (Bayer 16 bit), αφού δεν έχουμε αρχεία από κάθε μηχανή."""
    w, h = 128, 96
    pixels = (numpy.random.default_rng(1).integers(2000, 40000, (h, w))).astype("<u2").tobytes()
    date = DATE.encode() + b"\0"
    tags = [(254, 4, 1, 0), (256, 4, 1, w), (257, 4, 1, h), (258, 3, 1, 16), (259, 3, 1, 1), (262, 3, 1, 32803),
            (271, 2, 5, b"Test\0"), (272, 2, 9, b"Test Cam\0"), (273, 4, 1, "PIXELS"), (274, 3, 1, 1), (277, 3, 1, 1), (278, 4, 1, h), (279, 4, 1, len(pixels)),
            (33421, 3, 2, struct.pack("<HH", 2, 2)), (33422, 1, 4, bytes([0, 1, 1, 2])), (34665, 4, 1, "EXIF"), (50706, 1, 4, bytes([1, 4, 0, 0])), (50708, 2, 9, b"Test Cam\0"),
            (50717, 4, 1, 65535), (50721, 10, 9, struct.pack("<18i", *[v for x in (1, 0, 0, 0, 1, 0, 0, 0, 1) for v in (x, 1)])),
            (50728, 5, 3, struct.pack("<6I", 1, 1, 1, 1, 1, 1)), (50778, 3, 1, 21)]
    extra_at = 8 + 2 + len(tags) * 12 + 4
    exif_at, extra = extra_at, struct.pack("<HHHII", 1, 0x9003, 2, 20, extra_at + 18) + bytes(4) + date
    blobs = []
    for tag, kind, count, value in tags:
        if isinstance(value, bytes) and len(value) > 4:
            blobs.append((tag, extra_at + len(extra)))
            extra += value + bytes(len(value) % 2)
    where, body = dict(blobs), b""
    for tag, kind, count, value in tags:
        if value == "EXIF":
            value = exif_at
        elif value == "PIXELS":
            value = extra_at + len(extra)
        if isinstance(value, bytes):
            raw = struct.pack("<I", where[tag]) if tag in where else value.ljust(4, b"\0")
        else:
            raw = struct.pack("<I", value)
        body += struct.pack("<HHI", tag, kind, count) + raw
    with open(path, "wb") as fp:
        fp.write(b"II*\0\x08\0\0\0" + struct.pack("<H", len(tags)) + body + bytes(4) + extra + pixels)


class Cameras(Base):
    def tiff(self, date=DATE):
        return exif(date).tobytes().removeprefix(b"Exif\0\0")

    def test_dng_and_heic_to_jpg(self):
        dng(self.p("a.DNG"))
        heic(self.p("b.HEIC"))
        heic(self.p("a.heic"))  # ίδιο όνομα με το DNG: μόνο ένα γίνεται a.jpg
        out = self.go(self.preview("nef_to_jpg"))
        self.assertEqual(out["counts"], {"done": 2, "skipped": 1, "failed": 0}, out["failed"])
        for name in ("a.jpg", "b.jpg"):
            self.assertEqual(photo.taken_at(self.p("JPG", name)).isoformat(), "2024-05-06T07:08:09")
            photo.check_image(self.p("JPG", name), Image.open(self.p("JPG", name)).size)
        self.assertEqual(sorted(n for n in os.listdir(self.dir) if n != "JPG"), ["a.DNG", "a.heic", "b.HEIC"])

    def test_dates_of_other_brands(self):
        t = self.tiff()
        little = exif()
        little.endian = "<"
        ii = little.tobytes().removeprefix(b"Exif\0\0")
        self.assertTrue(ii.startswith(b"II*\0"))
        open(self.p("o.orf"), "wb").write(b"IIRO" + ii[4:])
        open(self.p("p.rw2"), "wb").write(b"IIU\0" + ii[4:])
        buffer = io.BytesIO()
        Image.new("RGB", (16, 16)).save(buffer, "JPEG", exif=exif().tobytes())
        inner = buffer.getvalue()
        open(self.p("f.raf"), "wb").write(b"FUJIFILMCCD-RAW ".ljust(84, b"\0") + struct.pack(">II", 92, len(inner)) + inner)
        sub = Image.Exif()
        sub[0x9003] = DATE
        one, two = t, sub.tobytes().removeprefix(b"Exif\0\0")
        box = lambda name, data: struct.pack(">I", len(data) + 8) + name + data  # noqa: E731
        open(self.p("c.cr3"), "wb").write(box(b"ftyp", b"crx \0\0\0\1") + box(b"CMT1", one) + box(b"CMT2", two))
        for name in ("o.orf", "p.rw2", "f.raf", "c.cr3"):
            self.assertIsNotNone(photo.taken_at(self.p(name)), name)
            made = photo.exif_from_raw(self.p(name))
            self.assertEqual((made[0x0110], made[photo.ORIENTATION]), ("Test Cam", 1), name)

    def test_original_without_date_never_goes_to_bin(self):
        pillow_heif.from_pillow(Image.new("RGB", (64, 64), "red")).save(self.p("x.heic"))
        with mock.patch.object(recycle, "problem", return_value=None), mock.patch.object(recycle, "send2trash") as trash:
            out = self.go(self.preview("nef_to_jpg", originals="bin"), True)
        trash.assert_not_called()
        self.assertEqual(out["counts"]["done"], 1)
        self.assertTrue(out["notes"])

    def test_heic_in_the_other_tools(self):
        heic(self.p("a.heic"))
        open(self.p("a.mov"), "w").write("live")
        self.assertEqual(self.go(self.preview("resize_images", mode="px", px=100))["counts"]["done"], 1)
        with Image.open(self.p("Μικρές 100", "a.jpg")) as im:
            self.assertEqual((im.format, max(im.size)), ("JPEG", 100))
        self.assertEqual(self.go(self.preview("photos_to_pdf", files=["a.heic"]))["counts"]["failed"], 0)
        self.assertIn("JPG", self.preview("clean_photos")["skipped"][0]["why"])
        self.go(self.preview("sort_by_date"))
        self.assertEqual(sorted(os.listdir(self.p("2024-05 Μάιος"))), ["a.heic", "a.mov"])


class Duplicates(Base):
    def put(self, name, data, age=0):
        os.makedirs(os.path.dirname(self.p(name)), exist_ok=True)
        with open(self.p(name), "wb") as fp:
            fp.write(data)
        t = time.time() - age
        os.utime(self.p(name), (t, t))

    def test_move_keeps_one_and_undo(self):
        big = os.urandom(199_999) + b"y"
        self.put("a (1).txt", big, 500)  # παλιότερο, αλλά φαίνεται αντίγραφο
        self.put("a.txt", big)
        self.put("b.txt", big[:-1] + b"x")  # ίδιο μέγεθος και ίδια αρχή
        self.put("empty1", b""), self.put("empty2", b"")
        self.put("sub/a.txt", big)
        self.assertEqual(self.preview("duplicates")["count"], 1)
        out = self.go(self.preview("duplicates", deep="all"))
        self.assertEqual(out["counts"], {"done": 2, "skipped": 0, "failed": 0})
        self.assertTrue(os.path.exists(self.p("a.txt")) and os.path.exists(self.p("b.txt")))
        self.assertEqual(sorted(os.listdir(self.p("Διπλά"))), ["a (1).txt", "a.txt"])
        self.assertEqual(self.preview("duplicates", deep="all")["count"], 0)  # ο φάκελος «Διπλά» δεν ξαναμετρά
        self.nexus.do_undo({"id": out["history_id"]})
        self.assertTrue(os.path.exists(self.p("sub", "a.txt")) and os.path.exists(self.p("a (1).txt")))
        self.assertFalse(os.path.exists(self.p("Διπλά")))

    def test_last_copy_never_leaves(self):
        self.put("a.txt", b"same" * 99), self.put("a - Copy.txt", b"same" * 99)
        plan = self.preview("duplicates")
        st = os.stat(self.p("a.txt"))
        self.put("a.txt", b"diff" * 99)
        os.utime(self.p("a.txt"), ns=(st.st_atime_ns, st.st_mtime_ns))  # ίδιο μέγεθος και ώρα, άλλο περιεχόμενο
        self.assertEqual(self.go(plan)["counts"]["failed"], 1)
        plan = self.preview("duplicates")
        self.assertEqual(plan["count"], 0)
        self.put("a.txt", b"same" * 99)
        plan = self.preview("duplicates")
        os.remove(self.p("a.txt"))
        self.assertEqual(self.go(plan)["counts"]["failed"], 1)
        self.assertTrue(os.path.exists(self.p("a - Copy.txt")))

    def test_bin_stops_when_unsure_and_hardlinks(self):
        for n in ("a.txt", "a (1).txt", "a (2).txt"):
            self.put(n, b"same" * 99)
        os.link(self.p("a.txt"), self.p("z.txt"))
        with mock.patch.object(recycle, "problem", return_value=None), mock.patch.object(recycle, "recycle", return_value=False) as bin_:
            plan = self.preview("duplicates", action="bin")
            self.assertEqual(plan["count"], 2)
            with self.assertRaises(ValueError):
                self.nexus.do_run({"plan": plan["plan"]})
            out = self.go(plan, True)
        self.assertEqual((bin_.call_count, out["counts"]["failed"]), (1, 1))

    def test_projects_are_left_alone(self):
        self.put("x/.git/h", b"1"), self.put("x/a.txt", b"same"), self.put("x/b.txt", b"same")
        plan = self.preview("duplicates", deep="all")
        self.assertEqual((plan["count"], len(plan["skipped"])), (0, 1))
        self.nexus.folders.add(self.p("x"))
        with self.assertRaises(ValueError):
            self.nexus.do_preview({"tool": "duplicates", "folder": self.p("x")})


class Space(Base):
    def wait(self):
        while not self.nexus.space.finished:
            time.sleep(0.01)

    def test_sizes_and_limits(self):
        os.makedirs(self.p("α", "β"))
        open(self.p("α", "β", "big.bin"), "wb").write(bytes(5000))
        open(self.p("α", "small.bin"), "wb").write(bytes(100))
        open(self.p("root.bin"), "wb").write(bytes(10))
        __import__("_winapi").CreateJunction(self.p("α"), self.p("σύνδεση"))  # δεν μετρά δύο φορές
        with self.assertRaises(ValueError):
            self.nexus.do_space_start({"path": "C:\\Windows"})
        self.nexus.do_space_start({"path": self.dir})
        self.wait()
        v = self.nexus.do_space_top({})
        self.assertEqual((v["files"], v["drive"], v["denied"], v["big"][0]["name"]), (3, None, 0, "big.bin"))
        self.assertEqual(v["big"][0]["path"], self.p("α", "β", "big.bin"))
        self.assertGreaterEqual(v["bytes"], 5000)
        r = self.nexus.do_space_rows({"path": self.dir})
        self.assertEqual([(x["name"], x["dir"], x["files"]) for x in r["rows"]], [("α", True, 2), ("root.bin", False, 0)])
        self.assertGreater(r["rows"][0]["when"], time.time() - 3600)
        self.assertEqual([x["name"] for x in self.nexus.do_space_rows({"path": self.p("α")})["rows"]], ["β", "small.bin"])
        with mock.patch.object(space, "PAGE", 1):
            self.assertEqual(self.nexus.do_space_rows({"path": self.dir})["left"], 1)
            self.assertEqual(self.nexus.do_space_rows({"path": self.dir, "start": 1})["rows"][0]["name"], "root.bin")
        for bad in ("C:\\Windows", self.p("σύνδεση"), self.p("α", ".."), None):
            with self.assertRaises(ValueError):
                self.nexus.do_space_rows({"path": bad})
        with mock.patch("os.startfile") as opened:
            for bad in ("C:\\Windows", "C:\\Windows\\notepad.exe", None):
                with self.assertRaises(ValueError):
                    self.nexus.do_space_show({"path": bad})
            opened.assert_not_called()
            self.nexus.do_space_show({"path": self.p("α")})
            opened.assert_called_once_with(self.p("α"))
            with mock.patch.object(space.subprocess, "Popen") as explorer:
                self.nexus.do_space_show({"path": self.p("α", "small.bin")})
                self.assertIn("small.bin", explorer.call_args[0][0])
        self.assertEqual(sorted(os.listdir(self.dir)), ["root.bin", "α", "σύνδεση"])
        self.assertTrue(any(d["total"] for d in space.drives()))

    def test_fallback_for_other_disks(self):
        os.makedirs(self.p("μέσα"))
        open(self.p("a.bin"), "wb").write(bytes(5000))
        self.assertEqual(sorted((n, s) for n, _, s, _, _ in space._slow(self.dir)), [("a.bin", 5000), ("μέσα", 0)])


class Drop(Base):
    """Drag & drop: από το όνομα στο σωστό μέρος, ποτέ στην τύχη."""
    def drop(self, items, selected=(), windows=()):
        with mock.patch.object(drop, "_explorer", return_value=(list(selected), list(windows))), mock.patch.object(drop, "_places", return_value=[]):
            return self.nexus.do_drop({"items": [{"name": n, "dir": d} for n, d in items]})

    def test_folders_and_files(self):
        os.makedirs(self.p("ένα", "Φωτό"))
        os.makedirs(self.p("δύο", "Φωτό"))
        open(self.p("ένα", "a.jpg"), "wb").close()
        one, two = self.p("ένα"), self.p("δύο")
        r = self.drop([("Φωτό", True)], [self.p("ένα", "Φωτό")], [one, two])
        self.assertEqual(r, {"folders": [self.p("ένα", "Φωτό")], "files": []})
        self.assertIn(self.p("ένα", "Φωτό"), self.nexus.folders)
        self.assertEqual(self.drop([("a.jpg", False)], [], [one, two]), {"folders": [one], "files": ["a.jpg"]})
        before = set(self.nexus.folders)
        for items, windows in (([("Φωτό", True)], [one, two]), ([("λείπει", True)], [one]), ([("a.jpg", True)], [one]), ([("..", True)], [one]), ([("ένα\\Φωτό", True)], [self.dir]), ([], [one])):
            with self.assertRaises(ValueError):
                self.drop(items, (), windows)
        self.assertEqual(self.nexus.folders, before)

    def test_button_tips_are_in_every_app(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        def read(*parts):
            with open(os.path.join(root, *parts), encoding="utf-8") as fp:
                return fp.read()
        for page, scripts, own in ((("apps", "eye", "static"), ("js",), "eye-tips.js"), (("apps", "toolkit", "web"), (), "toolkit-tips.js")):
            self.assertIn("my-tips.js", read(*page, "index.html"))
            self.assertEqual(read(*page, *scripts, "tips.js"), read("web", "tips.js"))
            self.assertEqual(read(*page, *scripts, "my-tips.js"), read("looks", own), "τρέξε app_looks.py")

    def test_every_tool_has_a_guide(self):
        for t in self.nexus.do_start({})["tools"]:
            if not t.get("page"):
                for part in ("need", "see", "know"):
                    self.assertTrue(t["guide"][part], t["id"])


del Base


if __name__ == "__main__":
    unittest.main()

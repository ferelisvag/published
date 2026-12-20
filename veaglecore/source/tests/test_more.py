"""Δοκιμές για τα εργαλεία αρχείων, PDF, το καθάρισμα στοιχείων και τις γρήγορες κινήσεις."""
import io
import os
import struct
import sys
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_nexus import NEFS, Base, jpg  # noqa: E402

from PIL import Image  # noqa: E402
from pypdf import PdfReader, PdfWriter  # noqa: E402

from core import moves, photo, quick  # noqa: E402


def make_pdf(path, widths, password=None):
    writer = PdfWriter()
    for w in widths:
        writer.add_blank_page(w, 500)
    if password:
        writer.encrypt(password)
    with open(path, "wb") as fp:
        writer.write(fp)


def widths(path):
    with open(path, "rb") as fp:
        return [int(p.mediabox.width) for p in PdfReader(fp).pages]


class Files(Base):
    def touch(self, *names):
        for n in names:
            with open(self.p(n), "w") as fp:
                fp.write(n)

    def test_sort_by_type_keeps_english_folders(self):
        os.makedirs(self.p("_Archives"))
        for name in ("a.jpg", "b.zip", "c.xlsx", "d.iso"):
            open(self.p(name), "wb").close()
        self.go(self.preview("sort_by_type"))
        for where in (("_Images", "a.jpg"), ("_Archives", "b.zip"), ("_Spreadsheets", "c.xlsx"), ("_DiskImages", "d.iso")):
            self.assertTrue(os.path.exists(self.p(*where)), where)

    def test_sort_by_type_and_undo(self):
        self.touch("a.pdf", "b.JPG", "c.zip", "τι.xyz", "d.crdownload", "e.lnk", "same.mp3")
        os.mkdir(self.p("_Μουσική"))
        with open(self.p("_Μουσική", "same.mp3"), "w") as fp:
            fp.write("παλιό")
        before = sorted(os.listdir(self.dir))
        out = self.go(self.preview("sort_by_type"))
        self.assertEqual(out["counts"], {"done": 3, "skipped": 2, "failed": 0})
        self.assertTrue(os.path.exists(self.p("_Εικόνες", "b.JPG")))
        for stay in ("τι.xyz", "d.crdownload", "e.lnk", "same.mp3"):
            self.assertTrue(os.path.exists(self.p(stay)))
        self.nexus.do_undo({"id": out["history_id"]})
        self.assertEqual(sorted(os.listdir(self.dir)), before)  # φεύγουν και οι άδειοι φάκελοι που φτιάξαμε

    def test_program_folders_are_refused(self):
        self.touch("a.txt", "x.dll")
        for tool, options in (("sort_by_type", {}), ("sort_by_date", {}), ("rename_bulk", {"text": "α"})):
            with self.assertRaisesRegex(ValueError, "πρόγραμμα"):
                self.preview(tool, **options)
        for folder in (os.environ["SystemRoot"], os.environ["ProgramFiles"], os.environ["SystemDrive"] + "\\", os.environ["APPDATA"]):
            with self.assertRaises(ValueError):
                moves.guard(folder)

    def test_sort_by_date(self):
        jpg(self.p("a.jpg"), date="2014:06:21 20:24:43")
        self.touch("a.xmp")
        jpg(self.p("nodate.jpg"))
        out = self.go(self.preview("sort_by_date"))
        self.assertEqual(sorted(os.listdir(self.p("2014-06 Ιούνιος"))), ["a.jpg", "a.xmp"])
        self.assertEqual(out["counts"]["skipped"], 1)
        self.nexus.do_undo({"id": out["history_id"]})
        self.assertEqual(sorted(os.listdir(self.dir)), ["a.jpg", "a.xmp", "nodate.jpg"])

    def test_bulk_rename(self):
        self.touch("IMG 10.nef", "IMG 10.jpg", "IMG 2.jpg", "Διακοπές 005.txt")
        before = sorted(os.listdir(self.dir))
        out = self.go(self.preview("rename_bulk", text="Πάσχα"))
        self.assertEqual(sorted(os.listdir(self.dir)), sorted(["Πάσχα 001.jpg", "Πάσχα 002.nef", "Πάσχα 002.jpg", "Πάσχα 003.txt"]))
        self.nexus.do_undo({"id": out["history_id"]})
        self.assertEqual(sorted(os.listdir(self.dir)), before)
        plan = self.preview("rename_bulk", mode="replace", find="img", replace="img")  # μόνο πεζά/κεφαλαία
        out = self.go(plan)
        self.assertIn("img 2.jpg", os.listdir(self.dir))
        self.nexus.do_undo({"id": out["history_id"]})
        self.assertEqual(sorted(os.listdir(self.dir)), before)
        self.assertEqual(self.preview("rename_bulk", mode="replace", find="IMG 2", replace="IMG 10")["count"], 0)  # πιασμένο
        self.assertEqual(self.preview("rename_bulk", mode="replace", find="IMG 2", replace="con")["count"], 0)
        for bad in ("α/β", "..\\x", "α:β"):
            with self.assertRaises(ValueError):
                self.preview("rename_bulk", text=bad)
        with self.assertRaises(ValueError):
            self.preview("rename_bulk", text="  ")


class Pdf(Base):
    def test_merge_keeps_order_and_never_replaces(self):
        make_pdf(self.p("1.pdf"), [100, 110])
        make_pdf(self.p("2.pdf"), [200])
        make_pdf(self.p("Ενωμένο.pdf"), [999])
        out = self.go(self.preview("merge_pdf", files=["2.pdf", "1.pdf"]))
        self.assertEqual(out["counts"]["done"], 1)
        self.assertEqual(widths(self.p("Ενωμένο 2.pdf")), [200, 100, 110])
        self.assertEqual(widths(self.p("Ενωμένο.pdf")), [999])

    def test_merge_refuses(self):
        make_pdf(self.p("1.pdf"), [100])
        make_pdf(self.p("lock.pdf"), [100], "μυστικό")
        with open(self.p("bad.pdf"), "wb") as fp:
            fp.write(b"%PDF-1.4 junk")
        for files in (["1.pdf"], ["1.pdf", "lock.pdf"], ["1.pdf", "bad.pdf"], ["1.pdf", "..\\x.pdf"], ["1.pdf", "1.pdf"]):
            with self.assertRaises(ValueError, msg=files):
                self.preview("merge_pdf", files=files)

    def test_merge_stops_if_second_file_changed(self):
        make_pdf(self.p("1.pdf"), [100])
        make_pdf(self.p("2.pdf"), [200])
        plan = self.preview("merge_pdf", files=["1.pdf", "2.pdf"])
        make_pdf(self.p("2.pdf"), [200, 300])
        self.assertEqual(self.go(plan)["counts"]["failed"], 1)
        self.assertEqual(sorted(os.listdir(self.dir)), ["1.pdf", "2.pdf"])

    def test_split(self):
        make_pdf(self.p("a.pdf"), [100, 200, 300, 400])
        self.go(self.preview("split_pdf", files=["a.pdf"], mode="range", pages="4, 1 - 2"))
        self.assertEqual(widths(self.p("a σελίδες.pdf")), [400, 100, 200])
        out = self.go(self.preview("split_pdf", files=["a.pdf"], mode="each"))
        self.assertEqual(out["counts"]["done"], 4)
        self.assertEqual(widths(self.p("a ανά σελίδα", "a 03.pdf")), [300])
        for bad in ("", "0", "5", "3-1", "α", "1-99"):
            with self.assertRaises(ValueError, msg=bad):
                self.preview("split_pdf", files=["a.pdf"], mode="range", pages=bad)

    def test_photos_to_pdf(self):
        jpg(self.p("wide.jpg"), (3000, 1000))
        jpg(self.p("turned.jpg"), (3000, 1000), orientation=6)
        Image.new("RGBA", (50, 80), (255, 0, 0, 0)).save(self.p("clear.png"))
        self.go(self.preview("photos_to_pdf", files=["turned.jpg", "wide.jpg", "clear.png"]))
        with open(self.p("Φωτογραφίες.pdf"), "rb") as fp:
            pages = PdfReader(fp).pages
            self.assertEqual([p.mediabox.width < p.mediabox.height for p in pages], [True, False, True])
            self.assertEqual([p.images[0].image.size for p in pages], [(667, 2000), (2000, 667), (50, 80)])
            self.assertGreater(pages[2].images[0].image.convert("L").getpixel((20, 20)), 250)  # διάφανο -> λευκό


class Clean(Base):
    def gps_jpg(self, name, fmt="JPEG", **options):
        exif = Image.Exif()
        exif[0x010F], exif[0x0112], exif[0x013B] = "NIKON", 6, "Όνομα".encode().decode("latin-1")
        exif.get_ifd(photo.EXIF_IFD)[0x9003] = "2014:06:21 20:24:43"
        exif.get_ifd(photo.GPS_IFD).update({1: "N", 2: (40.0, 56.0, 10.0), 3: "E", 4: (24.0, 24.0, 5.0)})
        Image.effect_noise((300, 200), 60).convert("RGB").save(self.p(name), fmt, exif=exif.tobytes(), **options)

    def test_all_formats(self):
        self.gps_jpg("a.jpg", quality=90)
        self.gps_jpg("p.jpg", progressive=True)
        self.gps_jpg("b.png", "PNG")
        self.gps_jpg("c.webp", "WEBP")
        # XMP και δεύτερη εικόνα με τοποθεσία μετά το τέλος της πρώτης, όπως κάνουν τα κινητά
        with open(self.p("a.jpg"), "rb") as fp:
            data = fp.read()
        xmp = b"http://ns.adobe.com/xap/1.0/\0<x exif:GPSLatitude='40,56N'/>"
        with open(self.p("a.jpg"), "wb") as fp:
            fp.write(data[:2] + b"\xff\xe1" + struct.pack(">H", len(xmp) + 2) + xmp + data[2:] + data)
        for mode, folder in (("all", "Χωρίς στοιχεία"), ("gps", "Χωρίς τοποθεσία")):
            plan = self.preview("clean_photos", mode=mode)
            self.assertIn("4 από τις 4", str(plan["summary"]))
            self.assertEqual(self.go(plan)["counts"], {"done": 4, "skipped": 0, "failed": 0})
            for name in ("a.jpg", "p.jpg", "b.png", "c.webp"):
                with open(self.p(folder, name), "rb") as fp:
                    raw = fp.read()
                self.assertNotIn(b"GPSLatitude", raw)
                with Image.open(io.BytesIO(raw)) as new, Image.open(self.p(name)) as old:
                    ex = new.getexif()
                    self.assertEqual(new.tobytes(), old.tobytes())
                    self.assertFalse(ex.get_ifd(photo.GPS_IFD))
                    self.assertEqual(ex.get(0x0112), 6, name)
                    self.assertEqual(ex.get(0x010F), None if mode == "all" else "NIKON")
                    self.assertEqual(0x9003 in ex.get_ifd(photo.EXIF_IFD), mode == "gps")
        self.assertTrue(photo.taken_at(self.p("a.jpg")))

    def test_truncated_and_unsupported(self):
        self.gps_jpg("a.jpg")
        with open(self.p("a.jpg"), "rb") as fp:
            data = fp.read()
        with open(self.p("a.jpg"), "wb") as fp:
            fp.write(data[:len(data) // 2])
        with open(self.p("i.heic"), "wb") as fp:
            fp.write(b"x")
        out = self.go(self.preview("clean_photos"))
        self.assertEqual(out["counts"], {"done": 0, "skipped": 1, "failed": 1})
        self.assertEqual(os.listdir(self.p("Χωρίς στοιχεία")), [])

    @unittest.skipUnless(NEFS, "χωρίς NEF")
    def test_converted_nef(self):
        import shutil
        shutil.copy(NEFS[0], self.dir)
        self.go(self.preview("nef_to_jpg", dest="same"))
        for mode in ("all", "gps"):
            self.assertEqual(self.go(self.preview("clean_photos", mode=mode))["counts"]["done"], 1)


class Quick(Base):
    def tearDown(self):
        self.nexus.shutdown.cancel()

    def test_shutdown_timer(self):
        with mock.patch.object(quick.subprocess, "run") as run:
            for bad in (0, -5, 721, "60", True, None, 1.5):
                with self.assertRaises(ValueError):
                    self.nexus.do_shutdown({"minutes": bad})
            self.nexus.do_shutdown({"minutes": 60})
            self.assertTrue(self.nexus.in_use())
            self.assertAlmostEqual(self.nexus.do_quick({})["left"], 3600, delta=3)
            self.nexus.do_shutdown({"cancel": True})
            self.assertIsNone(self.nexus.do_quick({})["left"])
            busy = [True]
            timer = quick.Shutdown(lambda: busy[0])
            # έληξε: περιμένει την εργασία και μετά κλείνει, χωρίς /f
            stop = quick.threading.Event()
            timer.at, timer._stop = time.time() - 1, stop
            quick.threading.Thread(target=timer._wait, args=(stop, timer.at), daemon=True).start()
            time.sleep(2.2)
            run.assert_not_called()
            busy[0] = False
            time.sleep(1.6)
            self.assertEqual(run.call_args[0][0][1:], ["/s", "/t", "0"])

    def test_awake_and_windows(self):
        self.nexus.do_awake({"on": True})
        self.assertTrue(self.nexus.in_use())
        self.nexus.do_awake({"on": False})
        self.assertFalse(self.nexus.in_use())
        with mock.patch("os.startfile") as opened:
            self.nexus.do_windows({"id": "taskmgr"})
            self.assertTrue(opened.call_args[0][0].lower().endswith("\\system32\\taskmgr.exe"))
            with self.assertRaises(ValueError):
                self.nexus.do_windows({"id": "calc.exe"})
        opened.assert_called_once()


del Base  # να μην ξανατρέξουν εδώ οι δοκιμές του test_nexus


if __name__ == "__main__":
    unittest.main()

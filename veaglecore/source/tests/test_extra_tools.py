"""Τα εργαλεία του οδηγού που προστέθηκαν με τη λίστα των 100."""
import json
import os
import subprocess
import sys
import time
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_nexus import Base, Image, jpg, photo  # noqa: E402
from pypdf import PdfReader, PdfWriter  # noqa: E402

from core import kinds, shortcuts  # noqa: E402


class Wizard(Base):
    def put(self, name, data=b"x"):
        with open(self.p(name), "wb") as fp:
            fp.write(data)
        return self.p(name)

    def test_old_downloads(self):
        old = time.time() - 200 * 86400
        for name in ("old.zip", "new.zip", "half.crdownload"):
            os.utime(self.put(name), (old, old))
        # η ημερομηνία δημιουργίας είναι σήμερα: κάτι παλιό που κατέβηκε τώρα δεν είναι παλιό
        self.assertEqual(self.preview("old_downloads")["count"], 0)
        subprocess.run(["powershell", "-NoProfile", "-Command", "foreach($n in 'old.zip','half.crdownload'){(Get-Item -LiteralPath (Join-Path $env:D $n)).CreationTime=(Get-Date).AddDays(-200)}"],
                       env={**os.environ, "D": self.dir}, check=True)
        plan = self.preview("old_downloads")
        self.assertEqual((plan["count"], [s["name"] for s in plan["skipped"]]), (1, ["half.crdownload"]))
        out = self.go(plan)
        self.assertEqual(os.listdir(self.p("_Παλιά")), ["old.zip"])
        self.nexus.do_undo({"id": out["history_id"]})
        self.assertEqual(sorted(os.listdir(self.dir)), ["half.crdownload", "new.zip", "old.zip"])

    def test_raw_pairs(self):
        for name in ("a.NEF", "a.JPG", "b.NEF", "b.xmp", "c.CR2", "c.cr2.xmp", "d.jpg"):
            self.put(name)
        plan = self.preview("raw_pairs", which="raw")
        self.assertEqual(sorted(r["cells"][0] for r in plan["table"]["rows"]), ["b.NEF", "b.xmp", "c.CR2", "c.cr2.xmp"])
        out = self.go(plan)
        self.assertEqual(out["counts"]["done"], 2)
        self.assertEqual(sorted(os.listdir(self.p("RAW χωρίς JPG"))), ["b.NEF", "b.xmp", "c.CR2", "c.cr2.xmp"])
        self.nexus.do_undo({"id": out["history_id"]})
        self.assertEqual([r["cells"][0] for r in self.preview("raw_pairs", which="jpg")["table"]["rows"]], ["d.jpg"])

    def test_convert(self):
        jpg(self.p("a.jpg"), orientation=6)
        Image.new("RGBA", (60, 40), (255, 0, 0, 0)).save(self.p("b.png"))
        Image.new("RGB", (9, 9), "red").save(self.p("m.gif"), save_all=True, append_images=[Image.new("RGB", (9, 9), "blue")])
        out = self.go(self.preview("convert_images", to="webp"))
        self.assertEqual(out["counts"], {"done": 2, "skipped": 1, "failed": 0})
        with Image.open(self.p("WEBP", "a.webp")) as im:
            self.assertEqual(im.size, (300, 400))
        self.go(self.preview("convert_images", to="jpg"))
        with Image.open(self.p("JPG", "b.jpg")) as im:
            self.assertEqual(im.getpixel((5, 5)), (255, 255, 255))

    def test_contact_sheet(self):
        for i in range(30):
            jpg(self.p(f"φωτό {i}.jpg"))
        self.put("bad.png")
        plan = self.preview("contact_sheet", columns="4")
        out = self.go(plan)
        self.assertEqual(out["counts"]["done"], 1)
        self.assertEqual(len(PdfReader(self.p("Μικρογραφίες.pdf")).pages), 2)
        self.assertIn("bad.png", out["notes"][0])

    def test_social(self):
        jpg(self.p("a.jpg"), (3000, 2000))
        for size, want in (("square", (1080, 1080)), ("story", (1080, 1920)), ("viber", (1600, 1067))):
            for fit in ("crop", "fill")[:1 if size == "viber" else 2]:
                out = self.go(self.preview("social_sizes", size=size, fit=fit))
                path = os.path.join(out["open"], "a.jpg")
                with Image.open(path) as im:
                    self.assertEqual(im.size, want)
                    self.assertEqual(len(im.getexif()), 0)
                os.remove(path)

    def test_id_photo(self):
        jpg(self.p("me.jpg"), (1500, 2000))
        plan = self.preview("id_photo", files=["me.jpg"])
        self.go(plan)
        with Image.open(self.p("me 35x45mm.jpg")) as im:
            self.assertEqual(im.size, (1772, 1181))
            self.assertEqual(tuple(round(x) for x in im.info["dpi"]), (300, 300))
        self.assertIn("6 ίδιες", plan["summary"][1][1])
        with self.assertRaises(ValueError):
            self.preview("id_photo", files=[])

    def test_clean_docs(self):
        def office(name, parts):
            with zipfile.ZipFile(self.p(name), "w") as z:
                for k, v in parts.items():
                    z.writestr(k, v)
        core = '<cp:coreProperties><dc:creator>Μαρία</dc:creator><cp:lastModifiedBy>Μαρία</cp:lastModifiedBy></cp:coreProperties>'
        office("a.docx", {"[Content_Types].xml": "<x/>", "docProps/core.xml": core, "docProps/app.xml": "<P><Company>ΑΒΓ ΑΕ</Company></P>",
                          "word/document.xml": '<w:p><w:ins w:author="Μαρία" w:id="1">Η Μαρία ήρθε</w:ins></w:p>', "word/people.xml": '<w15:people><w15:person w15:author="Μαρία"><x/></w15:person></w15:people>'})
        office("b.xlsx", {"docProps/core.xml": core, "xl/workbook.xml": '<x15ac:absPath url="C:\\Users\\maria\\" />', "xl/comments1.xml": "<authors><author>Μαρία</author></authors>"})
        office("signed.docx", {"_xmlsignatures/origin.sigs": "", "docProps/core.xml": core})
        self.put("locked.docx", b"\xd0\xcf\x11\xe0" * 99)
        writer = PdfWriter()
        writer.add_blank_page(200, 200)
        writer.add_metadata({"/Author": "Μαρία", "/Title": "Μυστικό"})
        writer.write(self.p("c.pdf"))
        plan = self.preview("clean_docs")
        self.assertIn("Μαρία, ΑΒΓ ΑΕ", plan["table"]["rows"][0]["cells"][1])
        out = self.go(plan)
        self.assertEqual(out["counts"], {"done": 3, "skipped": 2, "failed": 0}, out)
        with zipfile.ZipFile(self.p("Χωρίς στοιχεία", "a.docx")) as z:
            every = b"".join(z.read(n) for n in z.namelist()).decode()
        self.assertEqual(every.count("Μαρία"), 1)  # μόνο μέσα στο κείμενο
        with zipfile.ZipFile(self.p("Χωρίς στοιχεία", "b.xlsx")) as z:
            self.assertNotIn(b"maria", z.read("xl/workbook.xml"))
        self.assertFalse(PdfReader(self.p("Χωρίς στοιχεία", "c.pdf")).metadata)
        self.assertNotIn("Μυστικό".encode("utf-16-be"), open(self.p("Χωρίς στοιχεία", "c.pdf"), "rb").read())

    def test_shortcuts(self):
        self.put("υπάρχει.txt"), self.put("φεύγει.txt")
        subprocess.run(["powershell", "-NoProfile", "-Command", "$s=New-Object -ComObject WScript.Shell;$f=(New-Object -ComObject Shell.Application).NameSpace($env:D);foreach($n in 'υπάρχει','φεύγει'){"
                        "$l=$s.CreateShortcut((Join-Path $env:D 'x.lnk'));$l.TargetPath='C:\\Windows\\notepad.exe';$l.Save();"
                        "$k=$f.ParseName('x.lnk').GetLink;$k.Path=(Join-Path $env:D \"$n.txt\");$k.Save();Rename-Item (Join-Path $env:D 'x.lnk') \"$n.lnk\"}"], env={**os.environ, "D": self.dir}, check=True)
        os.remove(self.p("φεύγει.txt"))
        self.assertEqual(os.path.normcase(os.path.realpath(shortcuts.target(self.p("υπάρχει.lnk")))), os.path.normcase(os.path.realpath(self.p("υπάρχει.txt"))))
        self.put("bad.lnk")
        plan = self.preview("fix_shortcuts")
        self.assertEqual((plan["count"], plan["table"]["rows"][0]["cells"][0], len(plan["skipped"])), (1, "φεύγει", 1))
        self.go(plan)
        self.assertEqual(os.listdir(self.p("Χαλασμένες συντομεύσεις")), ["φεύγει.lnk"])

    def test_wrong_ext(self):
        jpg(self.p("a.png"))
        jpg(self.p("ok.jpeg"))
        jpg(self.p("χωρίς"))
        self.put("game.apk", b"PK\x03\x04")
        self.put("text.pdf", b"hello")
        Image.new("RGB", (9, 9)).save(self.p("b.jpg"), "PNG")
        self.put("b.png", b"taken")
        out = self.go(self.preview("wrong_ext"))
        self.assertEqual((out["counts"]["done"], [s["name"] for s in out["skipped"]]), (2, ["b.jpg"]))
        self.assertEqual(sorted(os.listdir(self.dir)), sorted(["a.jpg", "ok.jpeg", "χωρίς.jpg", "game.apk", "text.pdf", "b.jpg", "b.png"]))
        self.nexus.do_undo({"id": out["history_id"]})
        self.assertIn("a.png", os.listdir(self.dir))


if __name__ == "__main__":
    unittest.main()

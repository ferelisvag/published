"""Δοκιμές για το αντίγραφο ασφαλείας. Όλα σε προσωρινούς φακέλους."""
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_nexus import Base  # noqa: E402

from core import backup  # noqa: E402


class Backup(Base):
    def setUp(self):
        super().setUp()
        for s in backup.load():
            backup.remove(s["id"])
        self.src, self.dest = self.p("Τα αρχεία μου"), self.p("δίσκος")
        os.makedirs(os.path.join(self.src, "υπο"))
        os.mkdir(self.dest)
        self.nexus.folders |= {self.src, self.dest}
        self.write("α.txt", "ένα")
        self.write("υπο\\β.txt", "δύο")

    def write(self, rel, text, age=100):
        path = os.path.join(self.src, rel)
        with open(path, "w", encoding="utf-8") as fp:
            fp.write(text)
        os.utime(path, (time.time() - age,) * 2)

    def make(self, sources=None, dest=None):
        self.id = self.nexus.do_backup_save({"sources": sources or [self.src], "dest": dest or self.dest})["id"]
        self.home = os.path.join(self.dest, backup.TOP, os.environ["COMPUTERNAME"])
        return self.id

    def plan(self):
        return self.nexus.do_backup_preview({"id": self.id})

    def read(self, *parts):
        with open(os.path.join(self.home, *parts), encoding="utf-8") as fp:
            return fp.read()

    def test_old_name_continues(self):
        """Αντίγραφο από τότε που το πρόγραμμα λεγόταν Veagle Nexus συνεχίζει στον ίδιο φάκελο."""
        dest = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, dest)
        self.assertIn("VeagleCore", backup.home({"computer": "PC"}, dest))
        for name in ("Veagle Nexus backups", "Αντίγραφα Veagle Nexus"):
            old = os.path.join(dest, name, "PC")
            os.makedirs(old)
            self.assertEqual(backup.home({"computer": "PC"}, dest), old)
            shutil.rmtree(os.path.join(dest, name))

    def test_copy_update_and_never_delete(self):
        self.make()
        plan = self.plan()
        self.assertEqual((plan["count"], os.listdir(self.dest)), (2, []))  # η προεπισκόπηση δεν γράφει τίποτα
        self.assertIn("ίδιο δίσκο", " ".join(plan["warnings"]))
        self.assertEqual(self.go(plan)["counts"], {"done": 2, "skipped": 0, "failed": 0})
        self.assertEqual(self.read("Τα αρχεία μου", "υπο", "β.txt"), "δύο")
        self.assertEqual(self.plan()["count"], 0)
        self.write("α.txt", "ένα νέο", 10)
        os.remove(os.path.join(self.src, "υπο", "β.txt"))
        plan = self.plan()
        self.assertEqual(plan["count"], 1)
        self.go(plan)
        self.assertEqual(self.read("Τα αρχεία μου", "α.txt"), "ένα νέο")
        self.assertEqual(self.read("Τα αρχεία μου", "υπο", "β.txt"), "δύο")  # σβήστηκε στο αρχικό, μένει εδώ
        when = os.listdir(os.path.join(self.home, backup.OLD))[0]
        self.assertEqual(self.read(backup.OLD, when, "Τα αρχεία μου", "α.txt"), "ένα")
        listed = self.nexus.do_backups({})["sets"][0]
        self.assertTrue(listed["here"] and listed["last"])
        self.nexus.do_backup_remove({"id": self.id})
        self.assertEqual(self.read("Τα αρχεία μου", "α.txt"), "ένα νέο")

    def test_bad_write_keeps_previous_copy(self):
        self.make()
        self.go(self.plan())
        self.write("α.txt", "νέο περιεχόμενο", 10)
        with mock.patch.object(backup, "_hash_from_disk", return_value=b"x"):
            out = self.go(self.plan())
        self.assertEqual(out["counts"]["failed"], 1)
        self.assertEqual(self.read("Τα αρχεία μου", "α.txt"), "ένα")
        self.assertEqual(sorted(os.listdir(os.path.join(self.home, "Τα αρχεία μου"))), ["α.txt", "υπο"])
        self.assertIn("δεν αντιγράφηκαν", backup.get(self.id)["result"])

    def test_hash_reads_whole_file(self):
        import hashlib
        for size in (0, 1, 511, 4096, backup.CHUNK, backup.CHUNK + 777):
            data = os.urandom(size)
            with open(self.p("h"), "wb") as fp:
                fp.write(data)
            self.assertEqual(backup._hash_from_disk(backup.lp(self.p("h"))), hashlib.blake2b(data).digest(), size)

    def test_unplugged_disk_stops(self):
        self.make()
        plan = self.plan()
        real = os.path.isdir
        with mock.patch.object(backup, "_copy", side_effect=OSError(2, "gone")), \
                mock.patch.object(backup.os.path, "isdir", side_effect=lambda p: p != self.dest and real(p)):
            out = self.go(plan)
        self.assertIn("Χάθηκε η σύνδεση", out["error"])
        self.assertIsNone(backup.get(self.id)["last"])

    def test_long_paths_cloud_and_junk(self):
        deep = backup.lp(os.path.join(self.src, *["φάκελος με μεγάλο όνομα " * 3] * 5))
        os.makedirs(deep)
        with open(os.path.join(deep, "βαθιά.txt"), "w") as fp:
            fp.write("x")
        self.assertGreater(len(deep), 300)
        self.write("Thumbs.db", "x")
        self.write("~$ανοιχτό.docx", "x")
        self.make()
        out = self.go(self.plan())
        self.assertEqual(out["counts"], {"done": 3, "skipped": 0, "failed": 0})
        self.assertEqual(self.plan()["count"], 0)
        self.write("γ.txt", "στο cloud")
        with mock.patch.object(backup, "CLOUD_ONLY", 0x20):  # το ARCHIVE το έχουν όλα τα νέα αρχεία
            plan = self.plan()
        self.assertEqual((plan["count"], len(plan["skipped"])), (0, 1))
        self.assertIn("cloud", plan["skipped"][0]["why"])

    def test_same_names_space_and_fat32(self):
        other = self.p("άλλος", "Τα αρχεία μου")
        os.makedirs(other)
        with open(os.path.join(other, "α.txt"), "w", encoding="utf-8") as fp:
            fp.write("άλλο")
        self.nexus.folders.add(other)
        self.make([self.src, other])
        self.go(self.plan())
        self.assertEqual(self.read("Τα αρχεία μου 2", "α.txt"), "άλλο")
        self.write("νέο.txt", "x")
        with mock.patch.object(backup.shutil, "disk_usage", return_value=mock.Mock(free=1000)), self.assertRaisesRegex(ValueError, "Δεν χωράει"):
            self.plan()
        self.assertTrue(backup._same_time(1000, 4600, True))
        self.assertFalse(backup._same_time(1000, 4600, False))

    def test_refuses_bad_choices(self):
        inside = os.path.join(self.src, "υπο")
        self.nexus.folders |= {inside, "C:\\", os.environ["SystemRoot"]}
        for sources, dest in (([], self.dest), ([self.src], None), ([self.src], inside), ([inside], self.src), ([self.src, inside], self.dest),
                              ([self.src], self.src), (["C:\\"], self.dest), ([os.environ["SystemRoot"]], self.dest), (["C:\\Users"], self.dest)):
            with self.assertRaises(ValueError, msg=(sources, dest)):
                self.nexus.do_backup_save({"sources": sources, "dest": dest})

    def test_disk_found_after_letter_change(self):
        self.make()
        s = backup.get(self.id)
        self.assertEqual(backup.locate(s), self.dest)
        serial, letter = s["serial"], self.dest[0].upper()
        s["dest"] = "Q" + self.dest[1:]  # την προηγούμενη φορά ο δίσκος ήταν Q:
        self.assertEqual(backup.locate(s), letter + self.dest[1:])
        s["serial"] = serial ^ 1
        self.assertIsNone(backup.locate(s))

    def test_known_folders(self):
        self.assertTrue(os.path.isdir(self.nexus.do_backup_known({"id": "documents"})["folder"]))
        with self.assertRaises(ValueError):
            self.nexus.do_backup_known({"id": "x"})


del Base


if __name__ == "__main__":
    unittest.main()

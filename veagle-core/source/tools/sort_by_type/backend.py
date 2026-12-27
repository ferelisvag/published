import os
import time

from core import moves
from core.lang import T, current

# (ελληνικό όνομα, αγγλικό όνομα): καταλήξεις. Με την κάτω παύλα οι φάκελοι βγαίνουν πρώτοι στη λίστα.
KINDS = {
    ("_Εικόνες", "_Images"): "jpg jpeg png gif webp bmp tif tiff heic heif svg ico nef nrw cr2 cr3 arw dng raf orf rw2 pef srw psd xcf",
    ("_Βίντεο", "_Videos"): "mp4 mkv avi mov wmv webm m4v mpg mpeg 3gp mts srt",
    ("_Μουσική", "_Audio"): "mp3 wav flac m4a aac ogg wma opus aiff",
    ("_Έγγραφα", "_Documents"): "pdf doc docx odt rtf txt md ppt pptx odp epub",
    ("_Υπολογιστικά φύλλα", "_Spreadsheets"): "xls xlsx xlsm ods csv",
    ("_Συμπιεσμένα", "_Archives"): "zip rar 7z tar gz bz2 xz",
    ("_Εικόνες δίσκων", "_DiskImages"): "iso img vhd vhdx vmdk",
    ("_Προγράμματα", "_Installers"): "exe msi msix apk bat cmd ps1",
}
OTHER = ("_Άλλα", "_Other")
KIND = {"." + ext: kind for kind, exts in KINDS.items() for ext in exts.split()}
LEAVE = {".crdownload", ".part", ".partial", ".tmp", ".download", ".lnk", ".url"}
prepare, undo = moves.prepare, moves.undo


def scan(folder):
    return [e for e in moves.files(folder) if os.path.splitext(e.name)[1].lower() not in LEAVE]


def names(folder):
    """Στη γλώσσα του Veagle Core, εκτός αν ο φάκελος έχει ήδη την άλλη: τότε συνεχίζει σε αυτήν."""
    here = lambda name: os.path.isdir(os.path.join(folder, name))
    greek, english = (any(here(kind[i]) for kind in [*KINDS, OTHER]) for i in (0, 1))
    english = english and (not greek or current() == "en") or not greek and current() == "en"
    return {kind: next((n for n in kind if here(n)), kind[english]) for kind in [*KINDS, OTHER]}


def preview(folder, options):
    moves.guard(folder)
    limit = time.time() - 30 * 86400
    groups, skipped, name = [], [], names(folder)
    for e in sorted(scan(folder), key=lambda e: moves.key(e.name)):
        kind = KIND.get(os.path.splitext(e.name)[1].lower(), OTHER)
        target = os.path.join(folder, name[kind])
        if options["age"] == "old" and e.stat().st_mtime > limit:
            skipped.append({"name": e.name, "why": T("άλλαξε τις τελευταίες 30 ημέρες")})
        elif kind == OTHER and options["other"] == "leave":
            skipped.append({"name": e.name, "why": T("δεν ξέρω τι είδους αρχείο είναι")})
        elif os.path.isfile(target) or os.path.exists(os.path.join(target, e.name)):
            skipped.append({"name": e.name, "why": T(t"υπάρχει ήδη στον φάκελο «{name[kind]}»")})
        else:
            groups.append(([(e.path, os.path.join(target, e.name))], name[kind], False))
    plan = moves.plan(folder, groups, skipped, T("Μόνο ο φάκελος. Τα αρχεία και οι υποφάκελοι μένουν ίδια"), into=True)
    plan["table"]["heads"][2] = T("Είδος")
    return plan


def run(item, plan, job):
    moves.move_all(item["moves"])
    return T("πήγε στο ") + os.path.basename(os.path.dirname(item["moves"][0][1]))

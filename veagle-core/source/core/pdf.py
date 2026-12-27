"""Κοινά για PDF: άνοιγμα, επιλογή αρχείων, ασφαλής εγγραφή."""
import os
import uuid

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from core import moves

from .lang import T


def scan(folder):
    return [e for e in moves.files(folder) if e.name.lower().endswith(".pdf")]


def chosen(entries, names):
    """Τα αρχεία που διάλεξε ο χρήστης, με τη σειρά του. Μόνο όσα υπάρχουν στον φάκελο."""
    known = {e.name: e for e in entries}
    if any(n not in known for n in names):
        raise ValueError(T("Ο φάκελος άλλαξε. Πάτα Πίσω και διάλεξε ξανά τα αρχεία."))
    return [known[n] for n in names]


def read(path):
    try:
        reader = PdfReader(path)
        if reader.is_encrypted and not reader.decrypt(""):
            raise ValueError(T(t"Το «{os.path.basename(path)}» έχει κωδικό και δεν ανοίγει."))
        if not len(reader.pages):
            raise ValueError(T(t"Το «{os.path.basename(path)}» δεν έχει σελίδες."))
        return reader
    except (PyPdfError, OSError, KeyError, TypeError, AttributeError, RecursionError):
        raise ValueError(T(t"Το «{os.path.basename(path)}» δεν διαβάζεται. Ίσως είναι χαλασμένο."))


def free_name(folder, stem):
    """Όνομα που δεν υπάρχει ακόμα: «Ενωμένο.pdf», «Ενωμένο 2.pdf»…"""
    n = 1
    while True:
        path = os.path.join(folder, f"{stem}{'' if n == 1 else f' {n}'}.pdf")
        if not os.path.exists(path):
            return path
        n += 1


def save_checked(writer, dst, pages):
    tmp = os.path.join(os.path.dirname(dst), f".nexus-{uuid.uuid4().hex}.part")
    try:
        with open(tmp, "xb") as fp:
            writer.write(fp)
            fp.flush()
            os.fsync(fp.fileno())
        with open(tmp, "rb") as fp:
            check = PdfReader(fp)
            if len(check.pages) != pages:
                raise RuntimeError(T("το νέο PDF δεν έχει όλες τις σελίδες"))
            for page in check.pages:
                page.get_contents()
        os.rename(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def one_result(sources, dst, summary, label, **extra):
    """Σχέδιο με ένα μόνο αποτέλεσμα από πολλά αρχεία."""
    return {"items": [{"name": os.path.basename(dst), "src": sources[0], "dst": dst, "stamp": moves.stamp(sources[0]),
                       "more": [(p, moves.stamp(p)) for p in sources[1:]]}],
            "skipped": [], "open": os.path.dirname(dst), "warnings": [], "confirm": None, "run_label": label,
            "summary": summary + [[T("Θα φτιαχτεί"), T(t"«{os.path.basename(dst)}», στον ίδιο φάκελο")],
                                  [T("Τα αρχικά αρχεία"), T("Μένουν όπως είναι")]], **extra}

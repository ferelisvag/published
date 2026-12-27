import os

from core import moves, photo, tidy
from core.lang import T

prepare, run, undo = tidy.prepare, tidy.run, tidy.undo
READY = {".jpg", ".jpeg"} | photo.HEIC
NAMES = {"raw": "RAW χωρίς JPG", "jpg": "JPG χωρίς RAW"}


def _kind(e):
    return os.path.splitext(e.name)[1].lower()


def scan(folder):
    return [e for e in moves.files(folder) if _kind(e) in READY | photo.RAW]


def preview(folder, options):
    moves.guard(folder)
    families = {}
    for e in moves.files(folder):
        if _kind(e) in READY | photo.RAW | {".xmp"}:
            stem = os.path.splitext(e.name)[0].lower()
            families.setdefault(os.path.splitext(stem)[0] if _kind(e) == ".xmp" and os.path.splitext(stem)[1] in photo.RAW else stem, []).append(e)
    raw = [f for f in families.values() if any(_kind(e) in photo.RAW for e in f) and not any(_kind(e) in READY for e in f)]
    ready = [f for f in families.values() if any(_kind(e) in READY for e in f) and not any(_kind(e) in photo.RAW for e in f)]
    both = sum(any(_kind(e) in READY for e in f) and any(_kind(e) in photo.RAW for e in f) for f in families.values())
    groups = []
    for f in sorted(raw if options["which"] == "raw" else ready, key=lambda f: moves.key(f[0].name)):
        f.sort(key=lambda e: (_kind(e) == ".xmp", e.name.lower()))
        groups.append((f, [[e.name, tidy.day(e.stat().st_mtime), tidy.size(e.stat().st_size)] for e in f]))
    facts = [[T("Ζευγάρια RAW και JPG"), str(both)], [T("RAW χωρίς JPG"), str(len(raw))], [T("JPG χωρίς RAW"), str(len(ready))]]
    plan = tidy.plan(folder, groups, [], NAMES[options["which"]], False, [T("Αρχείο"), T("Ημερομηνία"), T("Μέγεθος")], facts,
                     [T("Κανένα δεν έμεινε μόνο του"), T(t"Βρήκα {both} ζευγάρια RAW και JPG. Δες και την άλλη επιλογή, στο προηγούμενο βήμα.")],
                     lambda n: T(t"{n} αρχεία") if n != 1 else T("1 αρχείο"))
    return plan

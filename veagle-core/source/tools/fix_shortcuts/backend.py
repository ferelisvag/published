import os

from core import moves, shortcuts, tidy
from core.lang import T

prepare, run, undo = tidy.prepare, tidy.run, tidy.undo


def scan(folder):
    return [e for e in moves.files(folder) if e.name.lower().endswith(".lnk")]


def preview(folder, options):
    moves.guard(folder)
    groups, skipped, good = [], [], 0
    for e in sorted(scan(folder), key=lambda e: moves.key(e.name)):
        try:
            where = shortcuts.target(e.path)
        except Exception:
            where = None
        if not where:
            skipped.append({"name": e.name, "why": T("οδηγεί σε δίκτυο ή σε εφαρμογή των Windows, δεν μπορώ να το ελέγξω")})
        elif not os.path.isdir(os.path.splitdrive(where)[0] + "\\"):
            skipped.append({"name": e.name, "why": T(t"οδηγεί στον δίσκο {os.path.splitdrive(where)[0]}, που δεν είναι συνδεδεμένος")})
        else:
            try:
                os.stat(where)
                good += 1
            except FileNotFoundError:
                groups.append(([e], [[e.name[:-4], where]]))
            except OSError:
                good += 1  # υπάρχει αλλά τα Windows δεν δίνουν πρόσβαση
    return tidy.plan(folder, groups, skipped, "Χαλασμένες συντομεύσεις", False, [T("Συντόμευση"), T("Οδηγούσε εδώ, που δεν υπάρχει πια")],
                     [[T("Δουλεύουν"), str(good)]], [T("Δεν βρέθηκαν χαλασμένες"), T(t"{good} συντομεύσεις δουλεύουν κανονικά.")],
                     lambda n: T(t"{n} συντομεύσεις") if n != 1 else T("1 συντόμευση"))

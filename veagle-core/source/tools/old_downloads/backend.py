import os
import time

from core import moves, tidy
from core.lang import T

scan, prepare, run, undo = moves.files, tidy.prepare, tidy.run, tidy.undo
PARTS = (".crdownload", ".part", ".partial", ".download", ".tmp")


def preview(folder, options):
    moves.guard(folder)
    now, groups, skipped, kept = time.time(), [], [], 0
    for e in scan(folder):
        st = e.stat()
        newest = max(st.st_mtime, st.st_birthtime)  # κάτι παλιό που το κατέβασες χθες δεν είναι παλιό
        if e.name.lower().endswith(PARTS):
            skipped.append({"name": e.name, "why": T("είναι λήψη που δεν έχει τελειώσει")})
        elif now - newest > options["days"] * 86400:
            groups.append((newest, st.st_size, e))
        else:
            kept += 1
    groups.sort(key=lambda g: g[0])
    return tidy.plan(folder, [([e], [[e.name, tidy.day(when), tidy.size(size)]]) for when, size, e in groups], skipped, "_Παλιά", options["action"] == "bin",
                     [T("Αρχείο"), T("Ήρθε ή άλλαξε τελευταία"), T("Μέγεθος")], [[T("Μένουν στη θέση τους"), T(t"{kept} νεότερα αρχεία και όλοι οι φάκελοι")]],
                     [T("Δεν υπάρχουν παλιά αρχεία"), T(t"Όλα τα αρχεία εδώ είναι νεότερα από {options['days']} ημέρες.")],
                     lambda n: T(t"{n} παλιά αρχεία") if n != 1 else T("1 παλιό αρχείο"))

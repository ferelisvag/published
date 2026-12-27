import os

from core import kinds, moves
from core.lang import T

scan, prepare, undo = moves.files, moves.prepare, moves.undo


def preview(folder, options):
    moves.guard(folder)
    groups, skipped, checked = [], [], 0
    taken = {e.name.lower() for e in os.scandir(folder)}
    for e in sorted(scan(folder), key=lambda e: moves.key(e.name)):
        stem, ext = os.path.splitext(e.name)
        # Άλλες καταλήξεις (π.χ. .apk, .cbz) είναι επίτηδες διαφορετικές. Αγγίζω μόνο όσες ξέρω, ή αρχεία χωρίς κατάληξη.
        if ext.lower() not in kinds.KNOWN and ext:
            continue
        try:
            real = kinds.real(e.path)
        except OSError:
            skipped.append({"name": e.name, "why": T("δεν διαβάζεται τώρα, ίσως είναι ανοιχτό αλλού")})
            continue
        checked += 1
        if not real or ext.lower() == real or ext.lower() in kinds.SAME[real]:
            continue
        new = stem + real
        if new.lower() in taken:
            skipped.append({"name": e.name, "why": T("υπάρχει ήδη αρχείο με το νέο όνομα")})
            continue
        taken.add(new.lower())
        groups.append(([(e.path, os.path.join(folder, new))], T(t"Είναι {real[1:].upper()}") + ("" if ext else T(", χωρίς κατάληξη")), False))
    plan = moves.plan(folder, groups, skipped, T("Μόνο η κατάληξη. Το περιεχόμενο μένει ίδιο"))
    plan["empty"] = [T("Όλα είναι εντάξει"), T(t"Έλεγξα {checked} αρχεία και έχουν σωστή κατάληξη.")]
    return plan


def run(item, plan, job):
    moves.move_all(item["moves"])
    return T("έγινε ") + os.path.basename(item["moves"][0][1])

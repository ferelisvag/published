import os
import re

from core import moves, photo
from core.lang import T

scan, prepare, undo = photo.scan, moves.prepare, moves.undo


def preview(folder, options):
    taken = {os.path.splitext(e.name)[0].lower() for e in os.scandir(folder)}
    found, skipped = photo.dated_groups(folder, options["fallback"])
    items, rows, counters, unsure = [], [], {}, 0
    for when, _, sure, files in sorted(found, key=lambda f: f[:2]):
        minute = when.strftime("%Y-%m-%d_%H%M")
        if re.fullmatch(re.escape(minute) + r"_\d{3,}", os.path.splitext(files[0].name)[0]):
            skipped += [{"name": e.name, "why": T("έχει ήδη το σωστό όνομα")} for e in files]
            continue
        while True:
            counters[minute] = counters.get(minute, 0) + 1
            stem = f"{minute}_{counters[minute]:03d}"
            if stem not in taken:
                break
        source = T("Από τη φωτογραφία") if sure else T("Από το αρχείο, ίσως δεν είναι σωστή")
        pairs = [(e.path, os.path.join(folder, stem + os.path.splitext(e.name)[1].lower())) for e in files]
        st = os.stat(files[0].path)
        items.append({"name": files[0].name, "src": files[0].path, "moves": pairs, "stamp": (st.st_size, st.st_mtime_ns)})
        rows += [{"cells": [os.path.basename(a), os.path.basename(b), source], "warn": not sure} for a, b in pairs]
        unsure += not sure
    n = len(rows)
    return {"items": items, "skipped": skipped, "open": folder,
            "summary": [[T("Θα αλλάξουν όνομα"), T(t"{n} αρχεία") if n != 1 else T("1 αρχείο")],
                        [T("Τι αλλάζει"), T("Μόνο το όνομα. Η φωτογραφία μένει ίδια")],
                        [T("Αν το μετανιώσεις"), T("Πάτα «Αναίρεση» και γυρίζουν τα παλιά ονόματα")]],
            "table": {"heads": [T("Παλιό όνομα"), T("Νέο όνομα"), T("Από πού βγήκε η ημερομηνία")], "rows": rows},
            "run_label": T(t"Μετονομασία {n} αρχείων") if n != 1 else T("Μετονομασία 1 αρχείου"),
            "warnings": [T(t"Σε {unsure} φωτογραφίες η ημερομηνία ίσως δεν είναι σωστή. Είναι με κίτρινο στη λίστα.")
                         if unsure != 1 else T("Σε 1 φωτογραφία η ημερομηνία ίσως δεν είναι σωστή. Είναι με κίτρινο στη λίστα.")] if unsure else [],
            "confirm": None}


def run(item, plan, job):
    moves.move_all(item["moves"])
    return T("έγινε ") + os.path.basename(item["moves"][0][1])

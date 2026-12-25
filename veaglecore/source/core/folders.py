"""Δύο φάκελοι δίπλα δίπλα, και λίστα με τα αρχεία ενός φακέλου. Μόνο διαβάζουν."""
import os

from .backup import CLOUD_ONLY
from .lang import T
from .reports import MOST, cut, notes, walk
from .tidy import day, size

CHUNK, LISTED, SHOWN = 1 << 20, 50000, 500


def _files(task, folder):
    found = {os.path.normcase(os.path.relpath(e.path, folder)): (e.path, st) for e, st in walk(task, folder)}
    return found, task.denied


def same(task, a, b):
    with open(a, "rb") as x, open(b, "rb") as y:
        while True:
            task.check()
            one = x.read(CHUNK)
            if one != y.read(CHUNK):
                return False
            if not one:
                return True


def compare(task, args):
    a, b = os.path.abspath(args["a"]), os.path.abspath(args["b"])
    low = [os.path.join(os.path.normcase(os.path.realpath(p)), "") for p in (a, b)]
    if low[0].startswith(low[1]) or low[1].startswith(low[0]):
        raise ValueError(T("Διάλεξε δύο ξεχωριστούς φακέλους. Ο ένας δεν μπορεί να είναι μέσα στον άλλον."))
    first, denied = _files(task, a)
    second, more = _files(task, b)
    task.denied = denied + more
    both, differ, unread, equal = sorted(first.keys() & second.keys()), [], [], 0
    for i, key in enumerate(both):
        (one, x), (two, y) = first[key], second[key]
        task.step(T(t"Συγκρίνω: {i + 1} από {len(both)}"), i, len(both))
        if x.st_size != y.st_size:
            differ.append((one, x, y))
            continue
        gap = abs(x.st_mtime - y.st_mtime)
        if args["exact"] or not (gap <= 2 or abs(gap - 3600) <= 2):  # τα FAT στρογγυλεύουν στα 2 δευτερόλεπτα και μπερδεύουν τη θερινή ώρα
            try:
                if (x.st_file_attributes | y.st_file_attributes) & CLOUD_ONLY:  # το διάβασμα θα το κατέβαζε από το cloud
                    raise OSError
                if not same(task, one, two):
                    differ.append((one, x, y))
                    continue
            except OSError:
                unread.append(one)
                continue
        equal += 1
    left, right = ([side[k] for k in sorted(side.keys() - other.keys())] for side, other in ((first, second), (second, first)))

    def missing(title, items, base):
        return {"title": f"{title} ({len(items)})", "heads": [T("Αρχείο"), T("Μέγεθος"), T("Αλλαγή")], "paths": [p for p, _ in items[:MOST]],
                "rows": [[os.path.relpath(p, base), size(st.st_size), day(st.st_mtime)] for p, st in items[:MOST]]}
    clean = not (left or right or differ or unread)
    return {"facts": [[T("Πρώτος"), a], [T("Δεύτερος"), b], [T("Ίδια"), str(equal)], [T("Διαφέρουν"), str(len(differ))], [T("Μόνο στον πρώτο"), str(len(left))], [T("Μόνο στον δεύτερο"), str(len(right))]],
            "notes": notes(task, [T("Οι δύο φάκελοι έχουν τα ίδια αρχεία.") if clean and not task.denied else None,
                                  None if args["exact"] else T("Ίδια θεωρώ όσα έχουν ίδιο όνομα, μέγεθος και ημερομηνία. Αν η ημερομηνία διαφέρει, διαβάζω και το περιεχόμενο."),
                                  T(t"{len(unread)} αρχεία δεν διαβάστηκαν και δεν ξέρω αν είναι ίδια. Μπορεί να είναι μόνο στο cloud ή ανοιχτά σε άλλο πρόγραμμα.") if unread else None,
                                  *(n for items in (left, right, differ) for n in cut(items))]),
            "tables": [missing(T("Μόνο στον πρώτο"), left, a), missing(T("Μόνο στον δεύτερο"), right, b),
                       {"title": f"{T('Διαφέρουν')} ({len(differ)})", "heads": [T("Αρχείο"), T("Στον πρώτο"), T("Στον δεύτερο")], "paths": [p for p, _, _ in differ[:MOST]],
                        "rows": [[os.path.relpath(p, a), f"{size(x.st_size)}, {day(x.st_mtime)}", f"{size(y.st_size)}, {day(y.st_mtime)}"] for p, x, y in differ[:MOST]]}]}


def listing(task, args):
    rows, total, count = [], 0, 0
    for e, st in walk(task, args["folder"], args["deep"]):
        count, total = count + 1, total + st.st_size
        if len(rows) < LISTED:
            where = os.path.relpath(os.path.dirname(e.path), args["folder"])
            rows.append(["" if where == "." else where, e.name, os.path.splitext(e.name)[1].lstrip(".").upper(), size(st.st_size), str(st.st_size), day(st.st_mtime)])
    rows.sort(key=lambda r: (r[0].lower(), r[1].lower()))
    return {"facts": [[T("Φάκελος"), args["folder"]], [T("Αρχεία"), str(count)], [T("Πιάνουν"), size(total)]],
            "notes": notes(task, [T(t"Εδώ φαίνονται τα {SHOWN} πρώτα. Το αρχείο για Excel τα έχει όλα.") if SHOWN < len(rows) == count else None,
                                  T(t"Είναι πάρα πολλά. Η λίστα κρατά τα {LISTED} από τα {count}. Διάλεξε έναν υποφάκελο για τα υπόλοιπα.") if count > len(rows) else None]),
            "tables": [{"heads": [T("Φάκελος"), T("Αρχείο"), T("Είδος"), T("Μέγεθος"), T("Bytes"), T("Αλλαγή")], "rows": rows, "show": SHOWN, "print": True}]}

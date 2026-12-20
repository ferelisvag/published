"""Διπλά αρχεία: ίδιο περιεχόμενο, όχι απλώς ίδιο όνομα. Μένει πάντα ένα, που ξανασυγκρίνεται πριν φύγει κάθε διπλό."""
import hashlib
import os
import re
import stat

from core import moves, recycle
from core.lang import T, both, current, existing
from core.backup import CLOUD_ONLY

FOLDER = "Διπλά"
COPY = re.compile(r"( \(\d+\)| - (copy|αντίγραφο|αντιγραφή)( \(\d+\))?|^(copy of|αντίγραφο από) .*)$", re.I)
PROJECT = {".git", ".svn", "node_modules", ".venv", "venv", "__pycache__"}  # σε έργα τα ίδια αρχεία είναι εκεί επίτηδες
undo = moves.undo


def scan(folder):
    return moves.files(folder)


def _project(folder):
    return any(e.name.lower() in PROJECT for e in os.scandir(folder))


def _all(folder, deep, skipped):
    moves.guard(folder)
    if _project(folder):
        raise ValueError(T("Εδώ φαίνεται να υπάρχει κώδικας προγράμματος. Εκεί τα ίδια αρχεία χρειάζονται. Διάλεξε άλλον φάκελο."))
    out, todo = [], [folder]
    while todo:
        here = todo.pop()
        try:
            if here != folder:
                moves.guard(here)
                if _project(here):
                    raise ValueError
            out += [e for e in moves.files(here) if not e.stat(follow_symlinks=False).st_file_attributes & CLOUD_ONLY and not e.is_symlink()]
            if deep:
                hidden = stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM
                todo += [e.path for e in os.scandir(here) if e.is_dir(follow_symlinks=False) and not e.is_junction() and not e.name.startswith((".", "$"))
                         and not e.stat(follow_symlinks=False).st_file_attributes & hidden and not (here == folder and e.name in both(FOLDER))]
        except ValueError:
            skipped.append({"name": os.path.relpath(here, folder), "why": T("φάκελος προγράμματος, δεν τον πειράζω")})
        except OSError:
            skipped.append({"name": os.path.relpath(here, folder), "why": T("τα Windows δεν επιτρέπουν να τον διαβάσω")})
    return out


def _digest(path, limit=None):
    digest = hashlib.blake2b()
    with open(path, "rb") as fp:
        if limit:
            digest.update(fp.read(limit))
        else:
            while data := fp.read(4 << 20):
                digest.update(data)
    return digest.digest()


def _split(groups, key, skipped):
    """Χωρίζει κάθε ομάδα με βάση το key και κρατά όσες έχουν πάνω από ένα αρχείο."""
    out = []
    for group in groups:
        parts = {}
        for e in group:
            try:
                parts.setdefault(key(e), []).append(e)
            except OSError:
                skipped.append({"name": e.name, "why": T("δεν διαβάζεται τώρα, ίσως είναι ανοιχτό αλλού")})
        out += [p for p in parts.values() if len(p) > 1]
    return out


def _same_file(a, b):
    a, b = os.stat(a), os.stat(b)
    return (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)


def _rank(e):
    """Ποιο μένει: αυτό που δεν μοιάζει με αντίγραφο, μετά το πιο παλιό, μετά το πιο κοντινό."""
    stem = os.path.splitext(e.name)[0]
    return bool(COPY.search(stem)), e.stat().st_mtime, e.path.count("\\"), len(e.name), moves.key(e.name), e.path


def _size(n):
    for unit in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}".replace(".0 ", " ") if current() == "en" else f"{n:.1f} {unit}".replace(".0 ", " ").replace(".", ",")
        n /= 1024


def preview(folder, options):
    skipped, items, rows, freed = [], [], [], 0
    files = [e for e in _all(folder, options["deep"] == "all", skipped) if e.stat().st_size]
    groups = _split([files], lambda e: e.stat().st_size, skipped)
    groups = _split(groups, lambda e: _digest(e.path, 65536), skipped)  # γρήγορο πρώτο ξεσκαρτάρισμα
    groups = _split(groups, lambda e: _digest(e.path), skipped)
    name = existing(folder, FOLDER)
    out_dir, taken = os.path.join(folder, name), set()
    to_bin = options["action"] == "bin"
    for group in sorted(groups, key=lambda g: -g[0].stat().st_size * (len(g) - 1)):
        keep, *extra = sorted(group, key=_rank)
        for e in extra:
            if _same_file(keep.path, e.path):  # δύο ονόματα για το ίδιο αρχείο στον δίσκο: δεν κερδίζεται χώρος
                continue
            stem, ext = os.path.splitext(e.name)
            dst, n = os.path.join(out_dir, e.name), 2
            while dst.lower() in taken or os.path.exists(dst):
                dst, n = os.path.join(out_dir, f"{stem} {n}{ext}"), n + 1
            taken.add(dst.lower())
            size = e.stat().st_size
            freed += size
            items.append({"name": os.path.relpath(e.path, folder), "src": e.path, "stamp": moves.stamp(e.path), "keep": keep.path,
                          "more": [(keep.path, moves.stamp(keep.path))], "moves": [(e.path, dst)]})
            rows.append({"cells": [os.path.relpath(e.path, folder), os.path.relpath(keep.path, folder), _size(size)], "warn": False})
    blocked = recycle.problem(folder, freed) if to_bin and items else None
    to_bin = to_bin and not blocked
    n = len(items)
    what = T(t"{n} διπλά αρχεία") if n != 1 else T("1 διπλό αρχείο")
    plan = {"items": items, "skipped": skipped, "open": folder if to_bin else out_dir, "bin": to_bin, "out_dir": out_dir, "confirm": None,
            "empty": [T("Δεν βρέθηκαν διπλά"), T(t"Έλεγξα {len(files)} αρχεία και είναι όλα διαφορετικά.")],
            "summary": [[T("Βρέθηκαν"), what], [T("Πιάνουν"), _size(freed)],
                        [T("Πού θα πάνε"), T("Στον Κάδο Ανακύκλωσης") if to_bin else T(t"Στον φάκελο «{name}»")],
                        [T("Τι μένει"), T("Πάντα ένα από το καθένα, στη θέση του")],
                        [T("Πώς τα βρήκα"), T("Έχουν ακριβώς ίδιο περιεχόμενο, όχι απλώς ίδιο όνομα")]],
            "table": {"heads": [T("Διπλό που φεύγει"), T("Ίδιο με αυτό που μένει"), T("Μέγεθος")], "rows": rows[:2000]},
            "warnings": [T(t"{blocked} Γι' αυτό θα πάνε στον φάκελο «{name}».")] if blocked else [],
            "run_label": T(t"Μάζεψε {what}")}
    if len(rows) > 2000:
        plan["warnings"].append(T(t"Στη λίστα φαίνονται τα 2000 μεγαλύτερα από τα {len(rows)}."))
    if to_bin and n:
        plan["confirm"] = {"title": T(t"Ναι, θέλω {what} να {T('πάνε') if n != 1 else T('πάει')} στον Κάδο."), "text": T("Μπορείς να τα επαναφέρεις μέχρι να αδειάσεις τον Κάδο.")}
    return plan


def prepare(plan, job):
    if not plan["bin"]:
        moves.prepare(plan, job)


def _identical(a, b):
    with open(a, "rb") as x, open(b, "rb") as y:
        while True:
            one, two = x.read(4 << 20), y.read(4 << 20)
            if one != two:
                return False
            if not one:
                return True


def run(item, plan, job):
    if not os.path.isfile(item["keep"]) or _same_file(item["keep"], item["src"]) or not _identical(item["keep"], item["src"]):
        raise RuntimeError(T("δεν είναι πια ίδιο με αυτό που μένει"))
    if not plan["bin"]:
        moves.move_all(item["moves"])
        return T("πήγε στα διπλά")
    if plan.get("stopped"):
        raise RuntimeError(T("έμεινε στη θέση του, γιατί ο Κάδος δεν είναι σίγουρος"))
    if not recycle.recycle(item["src"]):
        plan["stopped"] = True
        job.note(T(t"Δεν μπόρεσα να επιβεβαιώσω ότι το {item['name']} μπήκε στον Κάδο. Σταμάτησα για τα υπόλοιπα. Το ίδιο αρχείο υπάρχει στο {item['keep']}."))
    return T("πήγε στον Κάδο")

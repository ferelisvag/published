"""Μετακινήσεις και μετονομασίες που αναιρούνται. Δεν αντικαθιστούν ποτέ αρχείο."""
import os
import re
import stat
import tempfile

from .lang import T


def key(name):
    """Φυσική σειρά: το «σελ 2» πριν από το «σελ 10»."""
    return [int(p) if p.isdecimal() else p for p in re.split(r"(\d+)", name.lower())]


def stamp(path):
    st = os.stat(path)
    return st.st_size, st.st_mtime_ns


def files(folder):
    """Τα ορατά αρχεία του φακέλου, χωρίς κρυφά και αρχεία συστήματος."""
    hidden = stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM
    return [e for e in os.scandir(folder) if e.is_file() and not e.name.startswith((".", "~$"))
            and not e.stat(follow_symlinks=False).st_file_attributes & hidden]


def guard(folder):
    """Σταματά αν ο φάκελος ανήκει σε πρόγραμμα ή στα Windows: εκεί μια αλλαγή μπορεί να χαλάσει κάτι."""
    here = os.path.normcase(os.path.realpath(folder))

    def inside(root):
        root = os.path.normcase(os.path.realpath(root)).rstrip("\\")
        return here == root or here.startswith(root + "\\")
    env = os.environ
    danger = [env.get(n) for n in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "ProgramData", "APPDATA", "LOCALAPPDATA")]
    system_drive = os.path.normcase(env.get("SystemDrive", "C:") + "\\")
    if here == system_drive or (any(inside(d) for d in danger if d) and not inside(tempfile.gettempdir())):
        raise ValueError(T("Αυτός ο φάκελος ανήκει στα Windows ή σε προγράμματα. Διάλεξε άλλον, για να μη χαλάσει κάτι."))
    if any(e.name.lower().endswith((".dll", ".sys")) for e in os.scandir(folder)):
        raise ValueError(T("Εδώ μέσα φαίνεται να υπάρχει πρόγραμμα. Αν αλλάξουν τα αρχεία του, θα σταματήσει να δουλεύει. Διάλεξε άλλον φάκελο."))


def move_all(moves):
    """Όλα τα αρχεία της ομάδας ή κανένα."""
    done = []
    try:
        for a, b in moves:
            if os.path.exists(b) and os.path.normcase(a) != os.path.normcase(b):
                raise FileExistsError(b)
            os.rename(a, b)
            done.append((a, b))
    except Exception:
        for a, b in reversed(done):
            os.rename(b, a)
        raise


def prepare(plan, job):
    dirs = sorted({os.path.dirname(b) for item in plan["items"] for _, b in item["moves"]})
    dirs = [d for d in dirs if not os.path.exists(d)]
    job.set_undo({"moves": [item["moves"] for item in plan["items"]], "dirs": dirs})
    for d in dirs:
        os.makedirs(d, exist_ok=True)


def undo(data):
    groups, dirs = (data, []) if isinstance(data, list) else (data["moves"], data["dirs"])
    back = failed = 0
    for moves in groups:
        def same(a, b):
            return os.path.normcase(a) == os.path.normcase(b)
        present = [(b, a) for a, b in moves if os.path.exists(b) and (same(a, b) or not os.path.exists(a))]
        if not present:
            if not all(os.path.exists(a) for a, _ in moves):
                failed += 1
            continue
        try:
            move_all(present)
            back += 1
        except OSError:
            failed += 1
    for d in dirs:
        try:
            os.rmdir(d)  # σβήνει μόνο άδειο φάκελο
        except OSError:
            pass
    return back, failed


def plan(folder, groups, skipped, what, into=False):
    """Κοινή προεπισκόπηση. groups: [(κινήσεις, σημείωση, κίτρινο)]"""
    items, rows = [], []
    for moves, note, warn in groups:
        first = moves[0][0]
        items.append({"name": os.path.basename(first), "src": first, "moves": moves, "stamp": stamp(first)})
        rows += [{"cells": [os.path.basename(a), os.path.relpath(b, folder), note], "warn": warn} for a, b in moves]
    n = len(rows)
    files_text = T(t"{n} αρχεία") if n != 1 else T("1 αρχείο")
    return {"items": items, "skipped": skipped, "open": folder, "warnings": [], "confirm": None,
            "summary": [[T("Θα μετακινηθούν") if into else T("Θα αλλάξουν όνομα"), files_text],
                        [T("Τι αλλάζει"), what],
                        [T("Αν το μετανιώσεις"), T("Πάτα «Αναίρεση» και γυρίζουν όλα όπως ήταν")]],
            "table": {"heads": [T("Αρχείο"), T("Πού θα πάει"), T("Γιατί")] if into else [T("Παλιό όνομα"), T("Νέο όνομα"), T("Σημείωση")], "rows": rows},
            "run_label": f"{T('Τακτοποίηση') if into else T('Μετονομασία')}: {files_text}"}

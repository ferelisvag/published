"""Κοινά για εργαλεία που μαζεύουν αρχεία: στην άκρη με αναίρεση, ή στον Κάδο."""
import os

from . import moves, recycle
from .lang import T, current, existing


def size(n):
    for unit in ("bytes", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            text = f"{n:.1f} {unit}".replace(".0 ", " ")
            return text if current() == "en" else text.replace(".", ",")
        n /= 1024


def day(seconds):
    import datetime
    try:
        return datetime.datetime.fromtimestamp(seconds).strftime("%d/%m/%Y")
    except (OSError, ValueError, OverflowError):
        return "?"


def plan(folder, groups, skipped, dirname, to_bin, heads, summary, empty, what):
    """groups: [(αρχεία που πάνε μαζί, κελιά για κάθε αρχείο)]. Το what(n) λέει πόσα είναι, με λόγια."""
    name = existing(folder, dirname)
    out_dir, taken, items, rows, total = os.path.join(folder, name), set(), [], [], 0
    for entries, cells in groups:
        pairs = []
        for e in entries:
            stem, ext = os.path.splitext(e.name)
            dst, n = os.path.join(out_dir, e.name), 2
            while dst.lower() in taken or os.path.exists(dst):
                dst, n = os.path.join(out_dir, f"{stem} {n}{ext}"), n + 1
            taken.add(dst.lower())
            pairs.append((e.path, dst))
            total += e.stat().st_size
        first = pairs[0][0]
        items.append({"name": os.path.basename(first), "src": first, "stamp": moves.stamp(first),
                      "more": [(p, moves.stamp(p)) for p, _ in pairs[1:]], "moves": pairs})
        rows += [{"cells": c, "warn": False} for c in cells]
    blocked = recycle.problem(folder, total) if to_bin and items else None
    to_bin = to_bin and not blocked
    n = len(rows)
    out = {"items": items, "skipped": skipped, "open": folder if to_bin else out_dir, "bin": to_bin, "confirm": None, "empty": empty,
           "summary": [[T("Βρέθηκαν"), what(n)], [T("Πιάνουν"), size(total)],
                       [T("Πού θα πάνε"), T("Στον Κάδο Ανακύκλωσης") if to_bin else T(t"Στον φάκελο «{name}»")], *summary,
                       [T("Αν το μετανιώσεις"), T("Τα επαναφέρεις από τον Κάδο") if to_bin else T("Πάτα «Αναίρεση» και γυρίζουν όλα όπως ήταν")]],
           "table": {"heads": heads, "rows": rows[:2000]},
           "warnings": [T(t"{blocked} Γι' αυτό θα πάνε στον φάκελο «{name}».")] if blocked else [],
           "run_label": T(t"Μάζεψε {what(n)}")}
    if n > 2000:
        out["warnings"].append(T(t"Στη λίστα φαίνονται τα 2000 πρώτα από τα {n}."))
    if to_bin and n:
        out["confirm"] = {"title": T(t"Ναι, στείλε στον Κάδο {what(n)}."), "text": T("Μπορείς να τα επαναφέρεις μέχρι να αδειάσεις τον Κάδο.")}
    return out


def prepare(plan, job):
    if not plan["bin"]:
        moves.prepare(plan, job)


def run(item, plan, job):
    if not plan["bin"]:
        moves.move_all(item["moves"])
        return T("πήγε στην άκρη")
    for path, _ in item["moves"]:
        if plan.get("stopped"):
            raise RuntimeError(T("έμεινε στη θέση του, γιατί ο Κάδος δεν είναι σίγουρος"))
        if not recycle.recycle(path):
            plan["stopped"] = True
            job.note(T(t"Δεν μπόρεσα να επιβεβαιώσω ότι το {os.path.basename(path)} μπήκε στον Κάδο. Σταμάτησα για τα υπόλοιπα."))
    return T("πήγε στον Κάδο")


undo = moves.undo

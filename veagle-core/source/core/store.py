"""Μικρές λίστες που κρατά ο χρήστης (υπενθυμίσεις, sites, μετρήσεις). Μένουν στον φάκελο δεδομένων του Veagle Core."""
import json
import os
import threading

from . import history
from .lang import T

NAMES = ("reminders", "sites", "devices", "speed", "outages", "stars", "recent", "panel", "motion", "sets")
OPEN = ("reminders", "devices", "stars", "recent", "panel", "motion")  # όσα γράφει η σελίδα. Τα υπόλοιπα τα γράφει μόνο το πρόγραμμα
_lock = threading.Lock()


def _path(name):
    if name not in NAMES:
        raise KeyError(name)
    return os.path.join(history.DATA, name + ".json")


def get(name):
    try:
        with open(_path(name), encoding="utf-8") as fp:
            data = json.load(fp)
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def put(name, items):
    path = _path(name)
    if len(text := json.dumps(items, ensure_ascii=False)) > 1_000_000:
        raise ValueError(T("Η λίστα είναι πολύ μεγάλη"))
    with _lock:
        os.makedirs(history.DATA, exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as fp:
            fp.write(text)
        os.replace(path + ".tmp", path)


def clean(name, items):
    """Μόνο ό,τι περιμένει η σελίδα, σε λογικό μέγεθος."""
    if name not in OPEN or not isinstance(items, list) or len(items) > 500:
        raise ValueError(T("Λάθος αίτημα"))
    fields = {"reminders": ("name", "date"), "devices": ("name", "mac")}.get(name, ("id",))
    out = []
    for item in items:
        row = {f: str(item.get(f, "")).strip()[:120] for f in fields} if isinstance(item, dict) else {}
        if not all(row.get(f) for f in fields):
            raise ValueError(T("Συμπλήρωσε και το όνομα και το δεύτερο πεδίο"))
        out.append(row)
    if name == "reminders":
        import datetime
        for row in out:
            try:
                datetime.date.fromisoformat(row["date"])
            except ValueError:
                raise ValueError(T("Διάλεξε ημερομηνία"))
    elif name == "devices":
        from .net import mac_of
        for row in out:
            row["mac"] = mac_of(row["mac"])
    return out

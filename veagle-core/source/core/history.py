"""Ιστορικό ενεργειών. Μένει μόνο σε αυτόν τον υπολογιστή."""
import datetime
import json
import os
import threading
import uuid

from .lang import T

DATA = os.environ.get("NEXUS_DATA") or os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "VeagleNexus")
LOG = os.path.join(DATA, "istoriko.txt")
_DIR = os.path.join(DATA, "history")
_lock = threading.Lock()


def _path(entry_id):
    if not (len(entry_id) == 32 and all(c in "0123456789abcdef" for c in entry_id)):
        raise ValueError("bad id")
    return os.path.join(_DIR, entry_id + ".json")


def save(entry):
    with _lock:
        os.makedirs(_DIR, exist_ok=True)
        path = _path(entry["id"])
        with open(path + ".tmp", "w", encoding="utf-8") as fp:
            json.dump(entry, fp, ensure_ascii=False)
            fp.flush()
            os.fsync(fp.fileno())
        os.replace(path + ".tmp", path)


def new(tool, title, folder):
    entry = {"id": uuid.uuid4().hex, "tool": tool, "title": title, "folder": folder,
             "when": datetime.datetime.now().isoformat(timespec="seconds"),
             "result": T("Δεν ολοκληρώθηκε"), "undo": None, "undone": False}
    save(entry)
    return entry


def get(entry_id):
    with open(_path(entry_id), encoding="utf-8") as fp:
        return json.load(fp)


def all_entries():
    out = []
    if os.path.isdir(_DIR):
        for name in os.listdir(_DIR):
            if name.endswith(".json"):
                try:
                    out.append(get(name[:-5]))
                except (OSError, ValueError):
                    continue
    return sorted(out, key=lambda e: e["when"], reverse=True)


def log(text):
    with _lock:
        os.makedirs(DATA, exist_ok=True)
        fresh = not os.path.exists(LOG)
        with open(LOG, "a", encoding="utf-8-sig" if fresh else "utf-8") as fp:
            fp.write(f"{datetime.datetime.now():%d/%m/%Y %H:%M:%S}  {text}\n")

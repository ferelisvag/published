"""Ομάδες με προγράμματα, αρχεία και σελίδες που ανοίγουν μαζί. Ανοίγουν μόνο όταν το ζητήσει ο χρήστης."""
import json
import os
import subprocess
import urllib.parse

from . import store
from .lang import T

APPS = "shell:AppsFolder\\"
MOST_SETS, MOST_ITEMS = 30, 20
_apps = {}


def apps():
    """Όσα έχει το μενού Έναρξη, και του Microsoft Store: {κωδικός: όνομα}."""
    command = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; ConvertTo-Json -Compress @(Get-StartApps | ForEach-Object { @{n=$_.Name;i=$_.AppID} })"
    try:
        text = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True, encoding="utf-8", errors="replace", timeout=40, creationflags=0x08000000).stdout
        found = {str(a["i"]): str(a["n"]) for a in json.loads(text) if a.get("i") and a.get("n")}
    except (OSError, ValueError, TypeError, subprocess.TimeoutExpired):
        raise ValueError(T("Δεν μπόρεσα να διαβάσω το μενού Έναρξη"))
    _apps.update(found)
    return found


def web(text):
    text = str(text).strip()
    if "://" not in text:
        text = "https://" + text
    try:
        parts = urllib.parse.urlsplit(text)
        ok = parts.scheme in ("http", "https") and parts.hostname and ("." in parts.hostname or parts.hostname == "localhost")
    except ValueError:
        ok = False
    if not ok or len(text) > 2000 or any(c.isspace() or c == '"' for c in text):
        raise ValueError(T("Αυτή δεν είναι σωστή διεύθυνση σελίδας"))
    return text


def save(sets, picked):
    """picked: οι διαδρομές που διάλεξε ο ίδιος ο χρήστης. Τίποτα άλλο δεν μπαίνει σε ομάδα."""
    if not isinstance(sets, list) or len(sets) > MOST_SETS:
        raise ValueError(T(t"Χωρούν έως {MOST_SETS} ομάδες"))
    known, out = {(i["kind"], i["value"]) for s in store.get("sets") for i in s["items"]}, []
    for s in sets:
        items = s.get("items") if isinstance(s, dict) else None
        name = str(s.get("name", "")).strip()[:60] if isinstance(s, dict) else ""
        if not name:
            raise ValueError(T("Γράψε ένα όνομα για την ομάδα"))
        if not isinstance(items, list) or not 0 < len(items) <= MOST_ITEMS:
            raise ValueError(T(t"Βάλε από 1 έως {MOST_ITEMS} πράγματα στην ομάδα"))
        row = []
        for i in items:
            kind, value, title = (str(i.get(k, "")) for k in ("kind", "value", "name")) if isinstance(i, dict) else ("", "", "")
            if kind == "web":
                value = title = web(value)
            elif kind == "app" and value in _apps:
                title = _apps[value]
            elif (kind, value) not in known and not (kind == "path" and value in picked):
                raise ValueError(T("Διάλεξέ το ξανά από το κουμπί"))
            if (kind, value) not in {(r["kind"], r["value"]) for r in row}:
                row.append({"kind": kind, "value": value, "name": title[:120] or value})
        out.append({"name": name, "items": row})
    store.put("sets", out)
    return out


def start(number):
    """Ανοίγει τα πάντα μιας ομάδας. Επιστρέφει όσα δεν άνοιξαν."""
    sets = store.get("sets")
    if type(number) is not int or not 0 <= number < len(sets):
        raise ValueError(T("Η ομάδα δεν υπάρχει πια"))
    failed = []
    for i in sets[number]["items"]:
        try:
            if i["kind"] == "path" and not os.path.exists(i["value"]):
                raise OSError
            os.startfile(APPS + i["value"] if i["kind"] == "app" else web(i["value"]) if i["kind"] == "web" else i["value"])
        except (OSError, ValueError):
            failed.append(i["name"])
    return {"opened": len(sets[number]["items"]) - len(failed), "failed": failed}

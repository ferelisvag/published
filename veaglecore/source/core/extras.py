"""Ποιες εργασίες ξεκινά η σελίδα και τι επιτρέπεται να της δώσει ο χρήστης."""
from . import folders, machine, net, prepare, reports
from .lang import T

FOLDER, DRIVE, YES, NAME = "folder", "drive", "yes", "name"
TASKS = {
    "old_files": (reports.old_files, {"folder": FOLDER, "years": (1, 30), "mb": (0, 100000)}),
    "long_paths": (reports.long_paths, {"folder": FOLDER, "length": (50, 400)}),
    "search_text": (reports.search_text, {"folder": FOLDER, "deep": YES, "words": 200}),
    "cameras": (reports.cameras, {"folder": FOLDER, "deep": YES}),
    "photo_map": (reports.photo_map, {"folder": FOLDER, "deep": YES}),
    "disk_speed": (machine.disk_speed, {"drive": DRIVE}),
    "real_size": (machine.real_size, {"drive": DRIVE, "sure": YES}),
    "holding": (machine.holding, {"drive": DRIVE}),
    "locked": (machine.locked, {"folder": FOLDER, "name": NAME}),
    "no_write": (machine.no_write, {"drive": DRIVE}),
    "compare": (folders.compare, {"a": FOLDER, "b": FOLDER, "exact": YES}),
    "listing": (folders.listing, {"folder": FOLDER, "deep": YES}),
    "before_format": (prepare.before_format, {"folder": FOLDER, "winget": YES, "keys": YES, "drivers": YES}),
    "programs": (machine.programs, {}),
    "updates": (machine.updates, {}),
    "drivers": (machine.save_drivers, {"folder": FOLDER}),
    "heat": (machine.heat, {}),
    "speed": (net.speed, {}),
    "sites": (net.sites, {"sites": 5000}),
    "dns": (net.dns, {}),
    "follow": (net.follow, {"url": 2000}),
    "wifi": (net.wifi, {}),
    "dead_links": (net.dead_links, {"url": 2000}),
}


def clean(kind, given, folder):
    """Ελέγχει ό,τι έστειλε η σελίδα. Το folder() δέχεται μόνο φάκελο που διάλεξε ο χρήστης."""
    if kind not in TASKS or not isinstance(given, dict):
        raise ValueError(T("Άγνωστο εργαλείο"))
    out = {}
    for name, rule in TASKS[kind][1].items():
        value = given.get(name)
        if rule == FOLDER:
            out[name] = folder({"folder": value})
        elif rule == YES:
            out[name] = value is True
        elif rule == NAME:  # ένα αρχείο μέσα στον φάκελο που διάλεξε, ή τίποτα
            value = value or ""
            if not isinstance(value, str) or value in (".", "..") or any(c in value for c in '\\/:*?"<>|') or len(value) > 255:
                raise ValueError(T("Λάθος αίτημα"))
            out[name] = value
        elif rule == DRIVE:
            if not isinstance(value, str) or len(value) != 3:
                raise ValueError(T("Διάλεξε πρώτα δίσκο"))
            out[name] = value
        elif isinstance(rule, tuple):
            try:
                out[name] = int(value)
            except (TypeError, ValueError):
                raise ValueError(T(t"Γράψε αριθμό από {rule[0]} έως {rule[1]}"))
            if not rule[0] <= out[name] <= rule[1]:
                raise ValueError(T(t"Γράψε αριθμό από {rule[0]} έως {rule[1]}"))
        else:
            if not isinstance(value, str) or not value.strip() or len(value) > rule:
                raise ValueError(T("Γράψε πρώτα κάτι στο πεδίο"))
            out[name] = value
    return out

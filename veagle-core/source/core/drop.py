"""Drag & drop: βρίσκει πού είναι αυτό που άφησε ο χρήστης πάνω στη σελίδα.

Ο browser δίνει μόνο το όνομα. Όταν όμως σέρνεις κάτι από παράθυρο των Windows, είναι διαλεγμένο εκεί.
"""
import os
import subprocess

from . import backup
from .lang import T


def _explorer(exe):
    if not exe:
        return [], []
    try:
        out = subprocess.run([exe, "--explorer"], capture_output=True, timeout=8).stdout.decode("utf-8")
    except (OSError, subprocess.TimeoutExpired):
        return [], []
    lines = [line.split("\t", 1) for line in out.splitlines() if "\t" in line]
    return [p for k, p in lines if k == "S"], [p for k, p in lines if k == "W"]


def _places():
    home = os.environ.get("PUBLIC")
    places = [backup.known_folder("desktop"), os.path.join(home, "Desktop") if home else None, backup.known_folder("downloads")]
    return [p for p in places if p]


def locate(exe, items):
    """items: [(όνομα, είναι φάκελος)]. Επιστρέφει τις πλήρεις διαδρομές, όλες από τον ίδιο φάκελο."""
    selected, windows = _explorer(exe)

    def exists(path, is_dir):
        return os.path.isdir(path) if is_dir else os.path.isfile(path)

    def parents(pool):
        """Φάκελοι που περιέχουν όλα όσα άφησε."""
        found = {}
        for folder in pool:
            if folder and os.path.isabs(folder) and all(exists(os.path.join(folder, n), d) for n, d in items):
                found.setdefault(os.path.normcase(os.path.abspath(folder)), os.path.abspath(folder))
        return list(found.values())

    chosen = {os.path.normcase(p) for p in selected}
    exact = [f for f in parents({os.path.dirname(p) for p in selected}) if all(os.path.normcase(os.path.join(f, n)) in chosen for n, _ in items)]
    found = exact or parents(windows + _places())
    if len(found) > 1:
        raise ValueError(T("Υπάρχει με το ίδιο όνομα σε πολλά ανοιχτά παράθυρα. Κλείσε τα άλλα ή πάτα το κουμπί για να το διαλέξεις."))
    if not found:
        raise ValueError(T("Δεν μπόρεσα να βρω πού βρίσκεται. Σύρε το από ανοιχτό παράθυρο των Windows ή πάτα το κουμπί για να το διαλέξεις."))
    return [os.path.join(found[0], n) for n, _ in items]

import os

from core import moves, photo
from core.lang import T, both, current

MONTHS = "Ιανουάριος Φεβρουάριος Μάρτιος Απρίλιος Μάιος Ιούνιος Ιούλιος Αύγουστος Σεπτέμβριος Οκτώβριος Νοέμβριος Δεκέμβριος".split()
scan, prepare, undo = photo.scan, moves.prepare, moves.undo


def _name(folder, when, by):
    if by == "year":
        return f"{when:%Y}"
    if by == "day":
        return f"{when:%Y-%m-%d}"
    names = [f"{when:%Y-%m} {name}" for name in both(MONTHS[when.month - 1])]
    return next((n for n in names if os.path.isdir(os.path.join(folder, n))), names[current() == "en"])


def preview(folder, options):
    moves.guard(folder)
    found, skipped = photo.dated_groups(folder, options["fallback"])
    groups, unsure = [], 0
    for when, _, sure, files in sorted(found, key=lambda f: f[:2]):
        target = os.path.join(folder, _name(folder, when, options["by"]))
        pairs = [(e.path, os.path.join(target, e.name)) for e in files]
        if os.path.isfile(target) or any(os.path.exists(b) for _, b in pairs):
            skipped += [{"name": e.name, "why": T("υπάρχει ήδη στον φάκελο της ημερομηνίας")} for e in files]
            continue
        groups.append((pairs, T("Από τη φωτογραφία") if sure else T("Από το αρχείο, ίσως δεν είναι σωστή"), not sure))
        unsure += not sure
    plan = moves.plan(folder, groups, skipped, T("Μόνο ο φάκελος. Οι φωτογραφίες μένουν ίδιες"), into=True)
    plan["table"]["heads"][2] = T("Από πού βγήκε η ημερομηνία")
    if unsure:
        plan["warnings"] = [T(t"Φωτογραφίες με ημερομηνία που ίσως δεν είναι σωστή: {unsure}. Είναι με κίτρινο στη λίστα.")]
    return plan


def run(item, plan, job):
    moves.move_all(item["moves"])
    return T("πήγε στο ") + os.path.basename(os.path.dirname(item["moves"][0][1]))

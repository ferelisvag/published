import os
import re

from core import moves
from core.lang import T

RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", re.I)
scan, prepare, undo = moves.files, moves.prepare, moves.undo


def _check(stem):
    if re.search(r'[<>:"/\\|?*\x00-\x1f]', stem):
        raise ValueError(T('Ένα όνομα δεν μπορεί να έχει τα σύμβολα < > : " / \\ | ? *'))
    return bool(stem.strip(" .")) and stem == stem.strip() and len(stem) <= 180 and not RESERVED.fullmatch(stem)


def preview(folder, options):
    moves.guard(folder)
    mode, text = options["mode"], options["text"]
    if mode == "replace" and not options["find"]:
        raise ValueError(T("Γράψε ποιες λέξεις να βρω στα ονόματα"))
    if mode != "replace" and not text.strip():
        raise ValueError(T("Γράψε το κείμενο που θέλεις στα ονόματα"))
    same = {}  # το DSC_1.NEF και το DSC_1.JPG παίρνουν το ίδιο νέο όνομα
    for e in scan(folder):
        same.setdefault(os.path.splitext(e.name)[0].lower(), []).append(e)
    taken = {e.name.lower() for e in os.scandir(folder)}
    ordered = sorted(same.values(), key=lambda files: moves.key(files[0].name))
    width, groups, skipped = max(3, len(str(len(ordered)))), [], []
    for i, files in enumerate(ordered, 1):
        files.sort(key=lambda e: e.name.lower())
        pairs, why = [], None
        for e in files:
            stem, ext = os.path.splitext(e.name)
            new = {"replace": lambda: re.sub(re.escape(options["find"]), lambda _: options["replace"], stem, flags=re.I).strip(),
                   "before": lambda: text.lstrip() + stem, "after": lambda: stem + text.rstrip(),
                   "number": lambda: f"{text.strip()} {i:0{width}d}"}[mode]()
            name = new + ext
            if new == stem:
                why = why or T("δεν αλλάζει κάτι στο όνομα")
            elif not _check(new):
                why = T("το νέο όνομα δεν επιτρέπεται στα Windows")
            elif name.lower() in taken and name.lower() != e.name.lower():
                why = T("υπάρχει ήδη αρχείο με το νέο όνομα")
            pairs.append((e.path, os.path.join(folder, name)))
        if why:
            skipped += [{"name": e.name, "why": why} for e in files]
        else:
            groups.append((pairs, T("Ίδιο είδος αρχείου"), False))
            taken |= {os.path.basename(b).lower() for _, b in pairs}
    plan = moves.plan(folder, groups, skipped, T("Μόνο το όνομα. Το περιεχόμενο μένει ίδιο"))
    plan["table"]["heads"].pop()
    for row in plan["table"]["rows"]:
        row["cells"].pop()
    return plan


def run(item, plan, job):
    moves.move_all(item["moves"])
    return T("έγινε ") + os.path.basename(item["moves"][0][1])

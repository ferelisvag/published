"""Αναφορές για φακέλους: παλιά αρχεία, μεγάλες διαδρομές, λέξη μέσα σε έγγραφα, μηχανές και φακοί, χάρτης. Μόνο διαβάζουν."""
import gzip
import html
import json
import math
import os
import re
import stat
import time
import unicodedata
import zipfile

from PIL import Image

from . import photo
from .backup import CLOUD_ONLY
from .lang import T
from .tidy import day, size

HIDDEN = stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM
WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
MOST = 2000


def walk(task, folder, deep=True, text=None):
    """Τα ορατά αρχεία του φακέλου και, αν θέλεις, όλων των υποφακέλων. Όσοι δεν διαβάζονται μετρώνται στο task.denied."""
    todo, task.denied, seen = [folder], 0, 0
    while todo:
        here = todo.pop()
        try:
            entries = list(os.scandir(here))
        except OSError:
            task.denied += 1
            continue
        for e in entries:
            try:
                st = e.stat(follow_symlinks=False)
                if st.st_file_attributes & HIDDEN or e.is_symlink() or e.is_junction():
                    continue
                if e.is_dir():
                    if deep and not e.name.startswith((".", "$")):
                        todo.append(e.path)
                    continue
            except OSError:
                continue
            seen += 1
            if seen % 200 == 0:
                task.step(text or T(t"Διάβασα {seen} αρχεία"))
            yield e, st


def notes(task, extra=()):
    out = [n for n in extra if n]
    if task.denied:
        out.append(T(t"{task.denied} φάκελοι δεν διαβάζονται, γιατί δεν το επιτρέπουν τα Windows."))
    return out


def cut(rows):
    return [T(t"Στη λίστα φαίνονται τα {MOST} πρώτα από τα {len(rows)}.")] if len(rows) > MOST else []


def old_files(task, args):
    limit, found, total = time.time() - args["years"] * 365.25 * 86400, [], 0
    for e, st in walk(task, args["folder"]):
        last = max(st.st_mtime, st.st_atime, st.st_birthtime)
        total += 1
        if last < limit and st.st_size >= args["mb"] * 1048576:
            found.append((st.st_size, last, e.path))
    found.sort(reverse=True)
    space = sum(f[0] for f in found)
    return {"facts": [[T("Αρχεία που έλεγξα"), str(total)], [T("Δεν τα άνοιξες"), str(len(found))], [T("Πιάνουν"), size(space)]],
            "notes": notes(task, [T("Τα Windows δεν σημειώνουν πάντα πότε ανοίγεις ένα αρχείο. Δες το πριν το σβήσεις.") if found else None, *cut(found)]),
            "tables": [{"heads": [T("Αρχείο"), T("Μέγεθος"), T("Τελευταία φορά")], "paths": [f[2] for f in found[:MOST]],
                        "rows": [[os.path.relpath(p, args["folder"]), size(s), day(when)] for s, when, p in found[:MOST]]}]}


def long_paths(task, args):
    found, total, longest = [], 0, 0
    for e, _ in walk(task, args["folder"]):
        total += 1
        longest = max(longest, len(e.path))
        if len(e.path) >= args["length"]:
            found.append(e.path)
    found.sort(key=len, reverse=True)
    return {"facts": [[T("Αρχεία που έλεγξα"), str(total)], [T("Έχουν μεγάλη διαδρομή"), str(len(found))], [T("Η μεγαλύτερη"), T(t"{longest} χαρακτήρες")]],
            "notes": notes(task, [T("Πάνω από 259 χαρακτήρες, πολλά προγράμματα δεν ανοίγουν και δεν αντιγράφουν το αρχείο. Δώσε πιο μικρό όνομα στους φακέλους ή φέρ' τους πιο κοντά στην αρχή του δίσκου.") if found else None, *cut(found)]),
            "tables": [{"heads": [T("Χαρακτήρες"), T("Διαδρομή")], "paths": found[:MOST], "warn": [i for i, p in enumerate(found[:MOST]) if len(p) > 259],
                        "rows": [[str(len(p)), p] for p in found[:MOST]]}]}


# --- Λέξη μέσα σε έγγραφα
PLAIN = {".txt", ".md", ".csv", ".log", ".htm", ".html", ".xml", ".json", ".srt", ".rtf"}
ZIPPED = {".docx": r"word/(document|footnotes|endnotes|header\d*|footer\d*|comments)\.xml", ".pptx": r"ppt/(slides|notesSlides)/[^/]+\.xml",
          ".xlsx": r"xl/(sharedStrings|worksheets/[^/]+|comments\d*)\.xml", ".odt": r"content\.xml", ".ods": r"content\.xml", ".odp": r"content\.xml"}
OLD = {".doc", ".xls", ".ppt"}


def fold(text):
    """Χωρίς τόνους, κεφαλαία και τελικό σίγμα. Κρατά το ίδιο μήκος, για να βρεθεί το σημείο στο αρχικό κείμενο."""
    return "".join((unicodedata.normalize("NFD", c)[0].lower() or c)[:1] for c in text).replace(chr(0x3C2), chr(0x3C3))


def decode(data):
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1253", "replace")


def texts(path, ext):
    """(σελίδα ή None, κείμενο)"""
    if ext == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(path)
        if reader.is_encrypted and not reader.decrypt(""):
            raise ValueError
        for i, page in enumerate(reader.pages, 1):
            yield i, page.extract_text() or ""
    elif ext in ZIPPED:
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                if re.fullmatch(ZIPPED[ext], name) and z.getinfo(name).file_size < 100_000_000:
                    xml = z.read(name).decode("utf-8", "replace")
                    xml = re.sub(r"</(?:w:p|a:p|text:p|text:h|si|c)>|<w:(?:br|tab)\b[^>]*/>", "\n", xml)
                    yield None, html.unescape(re.sub(r"<[^>]+>", "", xml))
    elif os.path.getsize(path) < 50_000_000:
        with open(path, "rb") as fp:
            text = decode(fp.read())
        yield None, html.unescape(re.sub(r"(?s)<(script|style)\b.*?</\1>|<[^>]+>", " ", text)) if ext in (".htm", ".html") else text


def search_text(task, args):
    words = fold(args["words"].strip())
    if len(words) < 2:
        raise ValueError(T("Γράψε τουλάχιστον δύο γράμματα"))
    pattern = re.compile(r"\s+".join(map(re.escape, words.split())))
    rows, paths, bad, scanned, old, checked = [], [], 0, 0, 0, 0
    files = [(e, os.path.splitext(e.name)[1].lower()) for e, st in walk(task, args["folder"], args["deep"]) if not st.st_file_attributes & CLOUD_ONLY]
    old = sum(ext in OLD for _, ext in files)
    files = [f for f in files if f[1] in PLAIN | set(ZIPPED) | {".pdf"}]
    for i, (e, ext) in enumerate(files):
        task.step(e.name, i, len(files))
        hits, first, length = 0, None, 0
        try:
            for page, text in texts(e.path, ext):
                task.check()
                length += len(text.strip())
                plain = fold(text)
                for m in pattern.finditer(plain):
                    hits += 1
                    if not first:
                        around = " ".join(text[max(0, m.start() - 50):m.end() + 70].split())
                        first = (page, around)
        except task_stop():
            raise
        except Exception:
            bad += 1
            continue
        checked += 1
        scanned += ext == ".pdf" and not length
        if hits:
            rows.append([os.path.relpath(e.path, args["folder"]), str(hits), (T(t"Σελίδα {first[0]}: ") if first[0] else "") + "…" + first[1] + "…"])
            paths.append(e.path)
    order = sorted(range(len(rows)), key=lambda i: -int(rows[i][1]))
    return {"facts": [[T("Έγγραφα που διάβασα"), str(checked)], [T("Το έχουν μέσα τους"), str(len(rows))]],
            "notes": notes(task, [T("Ψάχνει τις λέξεις στη σειρά που τις έγραψες. Δοκίμασε μόνο μία λέξη.") if not rows and " " in words else None, T(t"{scanned} PDF είναι σκαναρισμένες εικόνες. Εκεί δεν μπορώ να διαβάσω.") if scanned else None, T(t"{old} παλιά αρχεία (.doc, .xls, .ppt) δεν τα διαβάζω.") if old else None,
                                  T(t"{bad} αρχεία δεν άνοιξαν, ίσως έχουν κωδικό.") if bad else None, *cut(rows)]),
            "tables": [{"heads": [T("Αρχείο"), T("Φορές"), T("Πρώτο σημείο")], "rows": [rows[i] for i in order[:MOST]], "paths": [paths[i] for i in order[:MOST]]}]}


def task_stop():
    from .jobs import Cancelled
    return Cancelled


# --- Φωτογραφίες
def shots(task, folder, deep):
    """(αρχείο, μηχανή, λήψη, τοποθεσία) για κάθε φωτογραφία. Το RAW και το JPG της ίδιας λήψης μετρούν μία φορά."""
    files = {}
    for e, st in walk(task, folder, deep):
        stem, ext = os.path.splitext(e.path)
        if ext.lower() in photo.PHOTOS and not st.st_file_attributes & CLOUD_ONLY:
            old = files.get(stem.lower())
            if not old or os.path.splitext(old)[1].lower() in photo.RAW:
                files[stem.lower()] = e.path
    for i, path in enumerate(files.values()):
        task.step(os.path.basename(path), i, len(files))
        try:
            if os.path.splitext(path)[1].lower() in photo.RAW:
                yield path, *photo._raw_parts(path)
            else:
                with Image.open(path) as im:
                    yield path, *photo._image_parts(im)
        except Exception:
            yield path, {}, {}, {}


def _clean(value):
    return " ".join(str(value or "").replace("\0", " ").split())


def _number(value):
    try:
        value = value[0] if isinstance(value, (tuple, list)) else value
        return float(value)
    except (TypeError, ValueError, ZeroDivisionError, IndexError):
        return 0


def cameras(task, args):
    count, unknown = 0, 0
    tables = {"camera": {}, "lens": {}, "focal": {}, "iso": {}, "hour": {}}
    focal = [(0, 24, "έως 24 mm, πολύ ευρύς"), (24, 35, "24 έως 35 mm, ευρύς"), (35, 70, "35 έως 70 mm, κανονικός"), (70, 135, "70 έως 135 mm, για πορτρέτα"), (135, 9999, "πάνω από 135 mm, τηλεφακός")]
    iso = [(0, 200, "έως 200"), (200, 800, "200 έως 800"), (800, 3200, "800 έως 3200"), (3200, 1e9, "πάνω από 3200")]
    hours = [(5, 9, "05:00 έως 09:00"), (9, 17, "09:00 έως 17:00"), (17, 21, "17:00 έως 21:00"), (21, 29, "21:00 έως 05:00")]

    def add(name, key):
        tables[name][key] = tables[name].get(key, 0) + 1
    for path, base, sub, _ in shots(task, args["folder"], args["deep"]):
        count += 1
        model = _clean(base.get(0x0110))
        if not model:
            unknown += 1
            continue
        add("camera", model)
        lens = _clean(sub.get(0xA434))
        if not lens and (known := photo._nikon_lens(sub.get(0x927C))):
            lens = photo._lens_name(known)
        add("lens", lens or T("δεν το γράφει"))
        mm, light, when = _number(sub.get(0xA405)) or _number(sub.get(0x920A)), _number(sub.get(0x8827)), photo._parse_date(sub.get(0x9003))
        for name, ranges, value in (("focal", focal, mm), ("iso", iso, light)):
            label = next((text for low, high, text in ranges if low < value <= high), None)
            if label:
                add(name, T(label))
        if when:
            hour = when.hour if when.hour >= 5 else when.hour + 24
            add("hour", next(text for low, high, text in hours if low <= hour < high))
    known = count - unknown
    titles = [("camera", T("Μηχανή")), ("lens", T("Φακός")), ("focal", T("Εστιακή απόσταση")), ("iso", "ISO"), ("hour", T("Ώρα της ημέρας"))]
    return {"facts": [[T("Φωτογραφίες"), str(count)], [T("Γράφουν τη μηχανή"), str(known)]],
            "notes": notes(task, [T(t"{unknown} δεν γράφουν με ποια μηχανή τραβήχτηκαν, π.χ. screenshots ή όσες ήρθαν από Viber.") if unknown else None]),
            "tables": [{"title": title, "bar": True, "heads": [title, T("Φωτογραφίες"), T("Ποσοστό")],
                        "rows": [[k, str(n), f"{100 * n / sum(tables[name].values()):.0f}%"] for k, n in sorted(tables[name].items(), key=lambda x: -x[1])[:40]]}
                       for name, title in titles if tables[name]]}


def _degrees(value, ref):
    try:
        d, m, s = (float(x) for x in value)
        out = d + m / 60 + s / 3600
        ref = ref.decode("ascii", "ignore") if isinstance(ref, bytes) else str(ref or "")
        return -out if ref.strip("\0 ").upper() in ("S", "W") else out
    except (TypeError, ValueError, ZeroDivisionError):
        return None


class Cities:
    """Ο κοντινότερος τόπος, χωρίς internet. Ονόματα: GeoNames, CC BY 4.0."""

    def __init__(self):
        with gzip.open(os.path.join(WEB, "map", "cities.json.gz"), "rt", encoding="utf-8") as fp:
            data = json.load(fp)
        self.ccs, self.bands = data["ccs"], {}
        for row in data["rows"]:
            lat, lon, name, _, cc = row.split("|")[:5]
            self.bands.setdefault(math.floor(float(lat)), []).append((float(lat), float(lon), name, cc))

    def near(self, lat, lon):
        best, found, width = 1e9, None, math.cos(math.radians(lat))
        for band in range(math.floor(lat) - 1, math.floor(lat) + 2):
            for y, x, name, cc in self.bands.get(band, ()):
                turn = abs(x - lon)
                far = (y - lat) ** 2 + (min(turn, 360 - turn) * width) ** 2
                if far < best:
                    best, found = far, (name, cc)
        if not found or best > 0.8:
            return T("Μακριά από πόλη")
        cc = found[1]
        return f"{found[0]}, {self.ccs[int(cc)] if cc.isdigit() else cc}"


def photo_map(task, args):
    places, count, cities = {}, 0, None
    for path, _, sub, gps in shots(task, args["folder"], args["deep"]):
        count += 1
        lat, lon = _degrees(gps.get(2), gps.get(1)), _degrees(gps.get(4), gps.get(3))
        if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180) or not (lat or lon):
            continue
        cities = cities or Cities()
        spot = places.setdefault((round(lat, 2), round(lon, 2)), {"lat": lat, "lon": lon, "n": 0, "days": set(), "path": path})
        spot["n"] += 1
        when = photo._parse_date(sub.get(0x9003))
        if when:
            spot["days"].add(when.strftime("%Y-%m-%d"))
    groups = {}
    for i, spot in enumerate(places.values()):
        if i % 20 == 0:
            task.step(T("Βρίσκω τα ονόματα των τόπων"), i, len(places))
        spot["name"] = cities.near(spot["lat"], spot["lon"])
        group = groups.setdefault(spot["name"], {"n": 0, "days": set(), "lat": spot["lat"], "lon": spot["lon"], "path": spot["path"]})
        group["n"] += spot["n"]
        group["days"] |= spot["days"]
    order = sorted(groups.items(), key=lambda g: -g[1]["n"])
    located = sum(s["n"] for s in places.values())

    def when(days):
        days = [".".join(reversed(d.split("-"))) for d in sorted(days)]
        return "" if not days else days[0] if len(days) == 1 else f"{days[0]} – {days[-1]}"
    return {"facts": [[T("Φωτογραφίες"), str(count)], [T("Γράφουν τοποθεσία"), str(located)], [T("Τόποι"), str(len(groups))]],
            "notes": notes(task, [T("Καμία δεν γράφει πού τραβήχτηκε. Οι φωτογραφίες από Viber, Messenger και social χάνουν την τοποθεσία τους.") if count and not located else None]),
            "map": [[round(s["lat"], 4), round(s["lon"], 4), s["n"], s["name"]] for s in places.values()][:5000],
            "tables": [{"heads": [T("Τόπος"), T("Φωτογραφίες"), T("Πότε")], "rows": [[name, str(g["n"]), when(g["days"])] for name, g in order], "paths": [g["path"] for _, g in order],
                        "links": [f"https://www.openstreetmap.org/?mlat={g['lat']:.5f}&mlon={g['lon']:.5f}#map=14/{g['lat']:.5f}/{g['lon']:.5f}" for _, g in order]}] if order else []}

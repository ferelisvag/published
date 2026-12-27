"""Veagle Argos Pro — σταθερές, σχήμα ρυθμίσεων, φάκελοι και κοινά βοηθητικά.

ΟΛΕΣ οι γενικές ρυθμίσεις ορίζονται μία φορά, στο SCHEMA: από εκεί βγαίνουν οι αρχικές τιμές,
οι έλεγχοι και το παράθυρο «Ρυθμίσεις». Για νέα ρύθμιση αρκεί μία γραμμή εκεί.
"""
from __future__ import annotations

import copy
import json
import os
import sys
import time
import uuid

PRODUCT = "Argos Pro"
TAGLINE = "Panoptis"
APP_NAME = f"Veagle {PRODUCT}"
APP_VERSION = "1.0"
BRAND = "VEAGLE - ferelis.gr"
SITE_URL = "https://ferelis.gr"
MYTH_URL = "https://mythoi.org/argos-panoptis/"

if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
    RES_DIR = getattr(sys, "_MEIPASS", APP_DIR)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
    RES_DIR = APP_DIR
DATA_DIR = os.environ.get("VEAGLE_ARGOS_DIR") or APP_DIR      # άλλος φάκελος δεδομένων, για δοκιμές
CONFIG_PATH = os.path.join(DATA_DIR, "argos_pro_config.json")

# κάθε διάταξη: (γραμμές, στήλες, [(γραμμή, στήλη, ύψος, πλάτος), ...])
def _grid(r, c):
    return r, c, [(i, j, 1, 1) for i in range(r) for j in range(c)]


LAYOUTS = {
    "1x1": _grid(1, 1), "1x2": _grid(1, 2), "2x2": _grid(2, 2), "2x3": _grid(2, 3),
    "1+5": (3, 3, [(0, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (2, 0, 1, 1), (2, 1, 1, 1), (2, 2, 1, 1)]),
    "3x3": _grid(3, 3), "4x4": _grid(4, 4), "custom": _grid(2, 4),
}
LAYOUT_LABEL = {"1x1": "1×1", "1x2": "1×2", "2x2": "2×2", "2x3": "2×3", "1+5": "1+5", "3x3": "3×3",
                "4x4": "4×4", "custom": "▦"}
QUALITIES = ("auto", "hd", "sd")
MOTION_LEVELS = ("off", "low", "med", "high")
MOTION_LABEL = {"off": "ΚΙΝ ✕", "low": "ΚΙΝ 1", "med": "ΚΙΝ 2", "high": "ΚΙΝ 3"}
MASK_W, MASK_H = 32, 18                    # πλέγμα περιοχών που αγνοούνται

YES = {"on": "Ναι", "off": "Όχι"}

# ------------------------------------------------------------------ σχήμα ρυθμίσεων
# (κλειδί, τύπος, ετικέτα, αρχική τιμή, επιλογές)   τύποι: bool int float choice text folder time key action head
SCHEMA = [
    ("Εμφάνιση", [
        ("h1", "head", "Χρώματα", None, {}),
        ("theme", "choice", "Φόντο", "navy", {"opts": {"navy": "Σκούρο μπλε", "black": "Μαύρο", "grey": "Ανθρακί"}, "restart": True}),
        ("accent", "choice", "Χρώμα έμφασης", "red", {"opts": {"red": "Κόκκινο VEAGLE", "blue": "Μπλε", "green": "Πράσινο", "amber": "Κεχριμπαρί", "violet": "Μοβ"}, "restart": True}),
        ("h2", "head", "Πάνω σε κάθε κάμερα", None, {}),
        ("show_name", "bool", "Όνομα κάμερας", True, {}),
        ("show_quality_btn", "bool", "Κουμπί ποιότητας (AUTO / HD / SD)", True, {}),
        ("show_motion_btn", "bool", "Κουμπί ανίχνευσης κίνησης (ΚΙΝ)", True, {}),
        ("show_dot", "bool", "Κουκκίδα κατάστασης", True, {}),
        ("show_ptz", "bool", "Βελάκια περιστροφής όταν περνά το ποντίκι", True, {}),
        ("show_info", "bool", "Ανάλυση και καρέ όταν περνά το ποντίκι", True, {}),
        ("show_clock", "bool", "Ώρα και ημερομηνία", False, {}),
        ("clock_format", "text", "Μορφή ώρας", "%d/%m/%Y  %H:%M:%S", {"hint": "π.χ. %H:%M ή %d/%m/%Y  %H:%M:%S"}),
        ("name_size", "int", "Μέγεθος γραμμάτων ονόματος", 11, {"min": 8, "max": 28}),
        ("tile_gap", "int", "Κενό ανάμεσα στις κάμερες", 2, {"min": 0, "max": 20, "unit": "px"}),
        ("fill_tile", "bool", "Γέμισμα πλαισίου (κόβει λίγο τις άκρες της εικόνας)", False, {}),
        ("h3", "head", "Γραμμή εργαλείων", None, {}),
        ("bar_pages", "bool", "Αλλαγή σελίδας", True, {}),
        ("bar_volume", "bool", "Ένταση και σίγαση", True, {}),
        ("bar_rec", "bool", "Εγγραφή", True, {}),
        ("bar_snap", "bool", "Στιγμιότυπο", True, {}),
        ("bar_library", "bool", "Βιβλιοθήκη εγγραφών", True, {}),
        ("bar_site", "bool", "Σύνδεσμος ferelis.gr", True, {}),
    ]),
    ("Διατάξεις", [
        ("h1", "head", "Ποιες διατάξεις φαίνονται στη γραμμή", None, {}),
        ("lay_1x1", "bool", "1×1", True, {}),
        ("lay_1x2", "bool", "1×2", True, {}),
        ("lay_2x2", "bool", "2×2", True, {}),
        ("lay_2x3", "bool", "2×3", False, {}),
        ("lay_1+5", "bool", "1+5 (μία μεγάλη και πέντε μικρές)", False, {}),
        ("lay_3x3", "bool", "3×3 (εννέα κάμερες)", False, {}),
        ("lay_4x4", "bool", "4×4 (δεκαέξι κάμερες)", False, {}),
        ("lay_custom", "bool", "Δική μου διάταξη (▦)", False, {}),
        ("custom_rows", "int", "Δική μου: γραμμές", 2, {"min": 1, "max": 6}),
        ("custom_cols", "int", "Δική μου: στήλες", 4, {"min": 1, "max": 6}),
        ("h2", "head", "Ροές και απόδοση", None, {}),
        ("use_sub", "bool", "AUTO: ελαφριά ροή (SD) στο πλέγμα, HD μόνο στο 1×1", True, {}),
        ("grid_fps", "int", "Όριο καρέ ανά κάμερα στο πλέγμα", 0, {"min": 0, "max": 60, "unit": "fps", "hint": "0 = χωρίς όριο. Βάλε 8–12 αν ο υπολογιστής ζορίζεται με 9 ή 16 κάμερες."}),
        ("rtsp_transport", "choice", "Σύνδεση RTSP", "tcp", {"opts": {"tcp": "TCP (σταθερή)", "udp": "UDP (μικρότερη καθυστέρηση)"}}),
        ("h3", "head", "Αυτόματη εναλλαγή", None, {}),
        ("cycle_seconds", "int", "Αλλαγή σελίδας κάθε", 10, {"min": 3, "max": 3600, "unit": "δευτ."}),
        ("cycle_start", "bool", "Να ξεκινά μόνη της στο άνοιγμα", False, {}),
    ]),
    ("Κίνηση", [
        ("motion_enabled", "bool", "Λειτουργίες κίνησης (γενικός διακόπτης)", True, {"hint": "Η ευαισθησία ορίζεται σε κάθε κάμερα χωριστά, με το κουμπί ΚΙΝ ή από τις επιλογές της."}),
        ("motion_background", "bool", "Έλεγχος και στις κάμερες που δεν φαίνονται στην οθόνη", False, {"hint": "Κρατά ανοιχτή την ελαφριά ροή κάθε κάμερας που έχει ενεργή κίνηση."}),
        ("h1", "head", "Ευαισθησία: πόσο της εικόνας πρέπει να αλλάξει", None, {}),
        ("motion_low", "float", "ΚΙΝ 1 (χαμηλή)", 6.0, {"min": 0.1, "max": 60, "unit": "%"}),
        ("motion_med", "float", "ΚΙΝ 2 (μεσαία)", 3.0, {"min": 0.1, "max": 60, "unit": "%"}),
        ("motion_high", "float", "ΚΙΝ 3 (υψηλή)", 1.2, {"min": 0.1, "max": 60, "unit": "%"}),
        ("motion_pixel", "int", "Πόσο να διαφέρει κάθε σημείο", 22, {"min": 5, "max": 120}),
        ("motion_hits", "int", "Συνεχόμενοι έλεγχοι πριν μετρήσει ως κίνηση", 1, {"min": 1, "max": 10}),
        ("motion_interval", "int", "Έλεγχος κάθε", 200, {"min": 80, "max": 2000, "unit": "ms"}),
        ("motion_ignore_light", "bool", "Αγνόησε απότομη αλλαγή φωτός σε όλη την εικόνα", True, {}),
        ("h2", "head", "Ωράριο", None, {}),
        ("motion_schedule", "bool", "Κίνηση μόνο σε συγκεκριμένες ώρες", False, {}),
        ("motion_from", "time", "Από", "22:00", {}),
        ("motion_to", "time", "Έως", "07:00", {}),
        ("h3", "head", "Στην οθόνη", None, {}),
        ("motion_flash", "bool", "Κόκκινο περίγραμμα και ώρα κίνησης", True, {}),
        ("motion_last", "bool", "Ένδειξη τελευταίας κίνησης", True, {}),
        ("motion_popup", "bool", "Αυτόματη μεγέθυνση της κάμερας που βλέπει κίνηση", False, {}),
        ("motion_popup_secs", "int", "Διάρκεια μεγέθυνσης", 10, {"min": 3, "max": 300, "unit": "δευτ."}),
    ]),
    ("Εγγραφή", [
        ("h1", "head", "Στην κίνηση", None, {}),
        ("rec_motion", "bool", "Αυτόματη εγγραφή στην κίνηση", False, {}),
        ("rec_pre", "int", "Κράτα πριν από την κίνηση", 5, {"min": 0, "max": 30, "unit": "δευτ.", "hint": "Για να γίνει, η ροή εγγραφής μένει συνεχώς ανοιχτή."}),
        ("rec_post", "int", "Συνέχισε μετά την τελευταία κίνηση", 10, {"min": 3, "max": 300, "unit": "δευτ."}),
        ("rec_max", "int", "Μέγιστη διάρκεια ενός αρχείου κίνησης", 10, {"min": 1, "max": 120, "unit": "λεπτά"}),
        ("snap_motion", "bool", "Στιγμιότυπο στην κίνηση", False, {}),
        ("h2", "head", "Συνεχής εγγραφή", None, {}),
        ("rec_continuous", "bool", "Συνεχής εγγραφή όλων των καμερών", False, {"hint": "Μπορείς να την αλλάξεις ανά κάμερα. Πιάνει πολύ χώρο: όρισε όριο στην «Αποθήκευση»."}),
        ("h3", "head", "Αρχεία", None, {}),
        ("rec_quality", "choice", "Ποιότητα εγγραφής", "hd", {"opts": {"hd": "HD (κύρια ροή)", "sd": "SD (ελαφριά ροή)"}}),
        ("rec_audio", "bool", "Εγγραφή και του ήχου", True, {}),
        ("rec_split", "int", "Νέο αρχείο κάθε", 60, {"min": 1, "max": 720, "unit": "λεπτά"}),
        ("snap_quality", "int", "Ποιότητα στιγμιοτύπων", 92, {"min": 40, "max": 100, "unit": "%"}),
    ]),
    ("Ειδοποιήσεις", [
        ("notify", "bool", "Ειδοποίηση των Windows στην κίνηση", False, {}),
        ("sound", "bool", "Ήχος στην κίνηση", False, {}),
        ("sound_file", "file", "Δικός μου ήχος (.wav)", "", {"hint": "Κενό = ήχος των Windows"}),
        ("alert_gap", "int", "Όχι πάνω από μία ειδοποίηση ανά κάμερα κάθε", 30, {"min": 0, "max": 3600, "unit": "δευτ."}),
        ("notify_offline", "bool", "Ειδοποίηση όταν χαθεί κάμερα", False, {}),
        ("offline_secs", "int", "Αφού λείπει για", 60, {"min": 10, "max": 3600, "unit": "δευτ."}),
        ("h1", "head", "Ώρες ησυχίας", None, {}),
        ("quiet", "bool", "Χωρίς ήχο και ειδοποιήσεις σε συγκεκριμένες ώρες", False, {"hint": "Οι εγγραφές συνεχίζουν κανονικά."}),
        ("quiet_from", "time", "Από", "23:00", {}),
        ("quiet_to", "time", "Έως", "08:00", {}),
        ("test_alert", "action", "🔔  Δοκιμή ειδοποίησης", None, {}),
    ]),
    ("Αποθήκευση", [
        ("h1", "head", "Φάκελοι", None, {}),
        ("rec_dir", "folder", "Εγγραφές", "", {"hint": "Κενό = φάκελος recordings δίπλα στο πρόγραμμα"}),
        ("snap_dir", "folder", "Στιγμιότυπα", "", {"hint": "Κενό = φάκελος snapshots δίπλα στο πρόγραμμα"}),
        ("day_folders", "bool", "Ξεχωριστός υποφάκελος για κάθε ημέρα", False, {}),
        ("h2", "head", "Αυτόματη διαγραφή παλιών", None, {}),
        ("clean", "bool", "Διαγραφή παλιών αυτόματων εγγραφών", False, {"hint": "Σβήνονται ΟΡΙΣΤΙΚΑ μόνο εγγραφές κίνησης, συνεχείς και στιγμιότυπα κίνησης. Ποτέ όσα έγραψες με το χέρι ή κλείδωσες."}),
        ("clean_days", "int", "Κράτα τις τελευταίες", 14, {"min": 0, "max": 3650, "unit": "ημέρες", "hint": "0 = χωρίς όριο ημερών"}),
        ("clean_gb", "int", "Το πολύ", 50, {"min": 0, "max": 100000, "unit": "GB", "hint": "0 = χωρίς όριο χώρου"}),
        ("min_free_gb", "int", "Σταμάτα τις αυτόματες εγγραφές αν μείνουν λιγότερα από", 5, {"min": 0, "max": 10000, "unit": "GB"}),
    ]),
    ("Πρόγραμμα", [
        ("h1", "head", "Άνοιγμα και κλείσιμο", None, {}),
        ("start_fullscreen", "bool", "Άνοιγμα σε πλήρη οθόνη", False, {}),
        ("start_minimized", "bool", "Άνοιγμα δίπλα στο ρολόι", False, {}),
        ("autostart", "bool", "Να ξεκινά μαζί με τα Windows", False, {}),
        ("close_to", "choice", "Όταν πατάω το ✕", "quit", {"opts": {"quit": "Κλείνει το πρόγραμμα", "tray": "Συνεχίζει δίπλα στο ρολόι"}}),
        ("on_top", "bool", "Πάντα πάνω από τα άλλα παράθυρα", False, {}),
        ("keep_awake", "bool", "Να μην κοιμάται ο υπολογιστής όσο τρέχει", False, {}),
        ("h2", "head", "Ρυθμίσεις", None, {}),
        ("export", "action", "⇪  Εξαγωγή ρυθμίσεων (χωρίς κάμερες)", None, {}),
        ("import", "action", "⇩  Εισαγωγή ρυθμίσεων", None, {}),
        ("reset", "action", "↺  Επαναφορά αρχικών ρυθμίσεων", None, {}),
    ]),
    ("Πλήκτρα", [
        ("k_1x1", "key", "Διάταξη 1×1", 0x31, {}), ("k_1x2", "key", "Διάταξη 1×2", 0x32, {}),
        ("k_2x2", "key", "Διάταξη 2×2", 0x34, {}), ("k_2x3", "key", "Διάταξη 2×3", 0x36, {}),
        ("k_1+5", "key", "Διάταξη 1+5", 0x35, {}), ("k_3x3", "key", "Διάταξη 3×3", 0x39, {}),
        ("k_4x4", "key", "Διάταξη 4×4", 0x30, {}), ("k_custom", "key", "Δική μου διάταξη", 0x37, {}),
        ("k_prev", "key", "Προηγούμενη σελίδα", 0x25, {}), ("k_next", "key", "Επόμενη σελίδα", 0x27, {}),
        ("k_full", "key", "Πλήρης οθόνη", 0x7A, {}), ("k_snap", "key", "Στιγμιότυπο", 0x53, {}),
        ("k_rec", "key", "Εγγραφή", 0x52, {}), ("k_mute", "key", "Σίγαση", 0x4D, {}),
        ("k_cycle", "key", "Αυτόματη εναλλαγή", 0x43, {}), ("k_library", "key", "Βιβλιοθήκη", 0x4C, {}),
        ("k_settings", "key", "Ρυθμίσεις", 0x4F, {}), ("k_motion", "key", "Παύση/συνέχεια λειτουργιών κίνησης", 0x4B, {}),
    ]),
]
FIELDS = {k: (t, d, o) for _, rows in SCHEMA for k, t, _l, d, o in rows if t not in ("head", "action")}

# ανά κάμερα: "" = όπως οι γενικές ρυθμίσεις
CAM_OVERRIDES = [
    ("rec_motion", "Εγγραφή στην κίνηση"), ("rec_continuous", "Συνεχής εγγραφή"),
    ("snap_motion", "Στιγμιότυπο στην κίνηση"), ("notify", "Ειδοποίηση Windows"),
    ("sound", "Ήχος"), ("motion_popup", "Αυτόματη μεγέθυνση"),
]


def valid(key, v):
    """Η τιμή αν είναι σωστή, αλλιώς η αρχική."""
    typ, default, o = FIELDS[key]
    try:
        if typ == "bool":
            return v if isinstance(v, bool) else default
        if typ in ("int", "key"):
            v = int(float(v))
            return min(max(v, o.get("min", v)), o.get("max", v))
        if typ == "float":
            v = float(str(v).replace(",", "."))
            return min(max(v, o["min"]), o["max"]) if v == v else default
        if typ == "choice":
            return v if v in o["opts"] else default
        if typ == "time":
            h, m = str(v).strip().split(":")
            return f"{int(h):02d}:{int(m):02d}" if 0 <= int(h) < 24 and 0 <= int(m) < 60 else default
        return str(v)
    except (ValueError, TypeError, OverflowError):
        return default


def defaults() -> dict:
    return {k: d for k, (_t, d, _o) in FIELDS.items()}


def fix_camera(c: dict) -> dict:
    c.setdefault("id", uuid.uuid4().hex[:8])
    c.setdefault("name", "Κάμερα")
    if c.get("quality") not in QUALITIES:
        c["quality"] = "auto"
    if c.get("motion") not in MOTION_LEVELS:
        c["motion"] = "off"
    return c


def normalize(cfg: dict) -> dict:
    for k in FIELDS:
        cfg[k] = valid(k, cfg.get(k, FIELDS[k][1]))
    if cfg.get("layout") not in LAYOUTS:
        cfg["layout"] = "2x2"
    cfg["cameras"] = [fix_camera(c) for c in cfg.get("cameras") or [] if isinstance(c, dict)]
    LAYOUTS["custom"] = _grid(cfg["custom_rows"], cfg["custom_cols"])
    return cfg


def load_config() -> dict:
    cfg = {**defaults(), "cameras": [], "layout": "2x2", "page": 0, "geometry": "1280x780",
           "volume": 70, "muted": False, "group": ""}
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("όχι αντικείμενο")
        cfg.update(data)
    except FileNotFoundError:
        pass
    except Exception as e:  # χαλασμένο αρχείο: κράτα αντίγραφο, ξεκίνα καθαρά
        try:
            os.replace(CONFIG_PATH, CONFIG_PATH + ".bad")
        except OSError:
            pass
        print("config error:", e)
    return normalize(cfg)


def write_json(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def save_config(cfg: dict) -> str | None:
    try:
        write_json(CONFIG_PATH, cfg)
        return None
    except OSError as e:
        return str(e)


def export_settings(cfg) -> dict:
    """Μόνο οι γενικές ρυθμίσεις: ποτέ κάμερες, διευθύνσεις ή κωδικοί."""
    return {"app": APP_NAME, "settings": {k: cfg[k] for k in FIELDS}}


def import_settings(cfg, data):
    s = data.get("settings") if isinstance(data, dict) else None
    if not isinstance(s, dict):
        raise ValueError("Δεν είναι αρχείο ρυθμίσεων του Argos Pro")
    for k in FIELDS:
        if k in s and k != "autostart":
            cfg[k] = valid(k, s[k])
    normalize(cfg)


def cameras_from_argos(path) -> list[dict]:
    """Διαβάζει τις κάμερες του απλού Argos. Το αρχείο του δεν αλλάζει."""
    with open(path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    keep = ("id", "name", "address", "user", "password", "main", "sub", "quality", "motion", "ptz")
    return [fix_camera({k: copy.deepcopy(c[k]) for k in keep if k in c})
            for c in data.get("cameras", []) if isinstance(c, dict)]


def cam_opt(cfg, cam, key):
    """Ρύθμιση κάμερας, ή η γενική αν δεν έχει δική της."""
    v = cam.get("opt_" + key, "")
    return v == "on" if v in ("on", "off") else cfg[key]


def in_window(start: str, end: str, now: float | None = None) -> bool:
    """Αν η ώρα είναι μέσα στο διάστημα. Περνά και τα μεσάνυχτα. Ίδιες ώρες = όλο το 24ωρο."""
    t = time.localtime(now)
    cur = t.tm_hour * 60 + t.tm_min
    a, b = (int(x[:2]) * 60 + int(x[3:]) for x in (start, end))
    if a == b:
        return True
    return a <= cur < b if a < b else (cur >= a or cur < b)


def rec_dir(cfg):
    return cfg.get("rec_dir") or os.path.join(DATA_DIR, "recordings")


def snap_dir(cfg):
    return cfg.get("snap_dir") or os.path.join(DATA_DIR, "snapshots")


def media_path(cfg, kind, cam_name, tag, ext) -> str:
    d = rec_dir(cfg) if kind == "rec" else snap_dir(cfg)
    if cfg.get("day_folders"):
        d = os.path.join(d, time.strftime("%Y-%m-%d"))
    os.makedirs(d, exist_ok=True)
    base = os.path.join(d, f"{safe_name(cam_name)}_{time.strftime('%Y-%m-%d_%H-%M-%S')}{tag}")
    p, n = base + ext, 2
    while os.path.exists(p):
        p, n = f"{base}_{n}{ext}", n + 1
    return p


def safe_name(s: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in (s or "cam"))


def friendly_error(e: Exception) -> str:
    m = str(e)
    low = m.lower()
    if "401" in m or "unauthorized" in low or "403" in m:
        return "Λάθος χρήστης ή κωδικός"
    if "404" in m or "not found" in low:
        return "Λάθος διεύθυνση ροής (404)"
    if "timed out" in low or "timeout" in low or "10060" in m:
        return "Δεν απαντά η κάμερα"
    if "refused" in low or "10061" in m:
        return "Η κάμερα αρνήθηκε τη σύνδεση"
    if "no such file" in low:
        return "Δεν βρέθηκε η ροή"
    return "Δεν συνδέεται"


# ------------------------------------------------------------------ χρώματα (από τις ρυθμίσεις, στο άνοιγμα)
_boot = load_config() if os.path.exists(CONFIG_PATH) else defaults()
BG, PANEL, PANEL2, LINE = {"navy": ("#0d1117", "#161b22", "#21262d", "#30363d"),
                           "black": ("#000000", "#0c0c0c", "#1c1c1c", "#303030"),
                           "grey": ("#1b1b1d", "#252528", "#333337", "#47474c")}[_boot["theme"]]
ACCENT, ACCENT_HOVER = {"red": ("#e02b2b", "#f04444"), "blue": ("#1f6feb", "#388bfd"), "green": ("#238636", "#2ea043"),
                        "amber": ("#b26a00", "#cc7a00"), "violet": ("#8250df", "#9a6bea")}[_boot["accent"]]
FG, DIM, OK, WARN, BAD = "#e6edf3", "#8b949e", "#3fb950", "#d29922", "#f85149"
MAX_ZOOM = 8.0

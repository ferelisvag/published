"""Αντίγραφο ασφαλείας προς μία κατεύθυνση. Δεν σβήνει ποτέ: ό,τι άλλαξε πηγαίνει στις «Παλιές εκδόσεις».

Τα αντίγραφα είναι απλά αρχεία. Ανοίγουν από τον Explorer, χωρίς το Veagle Core.
"""
import ctypes
import datetime
import hashlib
import json
import mmap
import os
import shutil
import threading
import uuid
from ctypes import wintypes

from . import history
from .lang import T, both, current, existing
from .jobs import Stop

TOP, OLD = "Αντίγραφα VeagleCore", "Παλιές εκδόσεις"
BEFORE = "Αντίγραφα Veagle Nexus"  # το όνομα ως τις 20/12/2026. Όποιο αντίγραφο υπάρχει, συνεχίζει εκεί
PART = ".nexus-part"
CHUNK = 4 << 20
CLOUD_ONLY = 0x400000 | 0x1000  # RECALL_ON_DATA_ACCESS, OFFLINE: αν τα διαβάσουμε, θα κατέβουν όλα
SKIP_FILES = {"thumbs.db", "desktop.ini", "ntuser.dat", "ntuser.ini", "pagefile.sys", "hiberfil.sys", "swapfile.sys"}
SKIP_DIRS = {"$recycle.bin", "system volume information"}
KNOWN = {
    "documents": ("Έγγραφα", "{FDD39AD0-238F-46AF-ADB4-6C85480369C7}"),
    "pictures": ("Εικόνες", "{33E28130-4E1E-4676-835A-98395C3BC3BB}"),
    "desktop": ("Επιφάνεια εργασίας", "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}"),
    "videos": ("Βίντεο", "{18989B1D-99B5-455B-841C-AB7C74E4DDFC}"),
    "music": ("Μουσική", "{4BD8D571-6D19-48D3-BE97-422220080E43}"),
    "downloads": ("Λήψεις", "{374DE290-123F-4565-9164-39C4925E467B}"),
}
_lock = threading.Lock()
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateFileW.restype = wintypes.HANDLE
k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
k32.CloseHandle.argtypes = [wintypes.HANDLE]
k32.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
k32.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
BAD_HANDLE = ctypes.c_void_p(-1).value


# ---------------------------------------------------------------- Windows
def lp(path):
    """Μορφή που δέχεται και διαδρομές πάνω από 260 χαρακτήρες."""
    path = os.path.abspath(path)
    if path.startswith("\\\\?\\"):
        return path
    return "\\\\?\\UNC\\" + path[2:] if path.startswith("\\\\") else "\\\\?\\" + path


def known_folder(name):
    class Guid(ctypes.Structure):
        _fields_ = [("raw", ctypes.c_byte * 16)]
    guid, out = Guid(), ctypes.c_wchar_p()
    ctypes.windll.ole32.CLSIDFromString(KNOWN[name][1], ctypes.byref(guid))
    if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(out)):
        return None
    path = out.value
    ctypes.windll.ole32.CoTaskMemFree(out)
    return path if path and os.path.isdir(path) else None


def volume(path):
    """(γράμμα, σειριακός, όνομα, σύστημα αρχείων) ή None για δίκτυο και ό,τι δεν είναι συνδεδεμένο."""
    drive = os.path.splitdrive(os.path.abspath(path))[0]
    if len(drive) != 2 or k32.GetDriveTypeW(drive + "\\") not in (2, 3):
        return None
    serial, label, system = wintypes.DWORD(), ctypes.create_unicode_buffer(261), ctypes.create_unicode_buffer(261)
    if not k32.GetVolumeInformationW(drive + "\\", label, 261, ctypes.byref(serial), None, None, system, 261):
        return None
    return drive, serial.value, label.value, system.value


def physical_disks(path):
    """Οι πραγματικοί δίσκοι πίσω από ένα γράμμα, ή κενό αν δεν μαθαίνεται."""
    drive = os.path.splitdrive(os.path.abspath(path))[0]
    if len(drive) != 2:
        return set()
    handle = k32.CreateFileW("\\\\.\\" + drive, 0, 3, None, 3, 0, None)
    if handle in (None, BAD_HANDLE):
        return set()
    try:
        out, got = (ctypes.c_byte * 1024)(), wintypes.DWORD()
        if not k32.DeviceIoControl(handle, 0x560000, None, 0, out, 1024, ctypes.byref(got), None):
            return set()
        raw = bytes(out)
        return {int.from_bytes(raw[8 + i * 24:12 + i * 24], "little") for i in range(int.from_bytes(raw[:4], "little"))}
    finally:
        k32.CloseHandle(handle)


def _hash_from_disk(path):
    """Διαβάζει από τον ίδιο τον δίσκο και όχι από τη μνήμη των Windows, ώστε ο έλεγχος να σημαίνει κάτι."""
    digest = hashlib.blake2b()
    handle = k32.CreateFileW(path, 0x80000000, 1, None, 3, 0x20000000 | 0x08000000, None)  # NO_BUFFERING, SEQUENTIAL
    if handle not in (None, BAD_HANDLE):
        try:
            with mmap.mmap(-1, CHUNK) as page:  # στοιχισμένη μνήμη, όπως τη ζητά το NO_BUFFERING
                buffer, got = (ctypes.c_char * CHUNK).from_buffer(page), wintypes.DWORD()
                view = memoryview(page)
                try:
                    while k32.ReadFile(handle, buffer, CHUNK, ctypes.byref(got), None):
                        if not got.value:
                            return digest.digest()
                        digest.update(view[:got.value])
                finally:
                    view.release()
                    del buffer
        finally:
            k32.CloseHandle(handle)
    digest = hashlib.blake2b()  # μερικοί δίσκοι δικτύου δεν το υποστηρίζουν: κανονική ανάγνωση
    with open(path, "rb") as fp:
        while data := fp.read(CHUNK):
            digest.update(data)
    return digest.digest()


# ---------------------------------------------------------------- λίστα αντιγράφων
def _file():
    return os.path.join(history.DATA, "backups.json")


def load():
    try:
        with open(_file(), encoding="utf-8") as fp:
            return json.load(fp)
    except FileNotFoundError:
        return []


def _save(sets):
    os.makedirs(history.DATA, exist_ok=True)
    with open(_file() + ".tmp", "w", encoding="utf-8") as fp:
        json.dump(sets, fp, ensure_ascii=False, indent=1)
        fp.flush()
        os.fsync(fp.fileno())
    os.replace(_file() + ".tmp", _file())


def get(set_id):
    for s in load():
        if s["id"] == set_id:
            return s
    raise ValueError(T("Αυτό το αντίγραφο δεν υπάρχει πια στη λίστα"))


def update(set_id, **values):
    with _lock:
        sets = load()
        for s in sets:
            if s["id"] == set_id:
                s.update(values)
        _save(sets)


def remove(set_id):
    with _lock:
        _save([s for s in load() if s["id"] != set_id])


def _inside(path, root):
    path, root = (os.path.normcase(os.path.realpath(p)).rstrip("\\") + "\\" for p in (path, root))
    return path.startswith(root)


def create(sources, dest):
    if not sources:
        raise ValueError(T("Διάλεξε τουλάχιστον έναν φάκελο για αντίγραφο"))
    if not dest:
        raise ValueError(T("Διάλεξε πού θα πάει το αντίγραφο"))
    windows = os.environ.get("SystemRoot", "C:\\Windows")
    labels, entries = {name.lower() for name in both(OLD)}, []
    for i, path in enumerate(sources):
        if _inside(windows, path) or _inside(path, windows):
            raise ValueError(T("Δεν γίνεται αντίγραφο ολόκληρου του δίσκου των Windows. Διάλεξε τους φακέλους με τα αρχεία σου."))
        if _inside(dest, path) or _inside(path, dest):
            raise ValueError(T("Το αντίγραφο δεν μπορεί να είναι μέσα στον ίδιο φάκελο. Διάλεξε άλλο μέρος."))
        if any(_inside(path, other) or _inside(other, path) for other in sources[:i]):
            raise ValueError(T(t"Ο φάκελος «{path}» περιέχεται ήδη σε άλλον που διάλεξες"))
        name = os.path.basename(path.rstrip("\\")) or T("Δίσκος ") + path[:1]
        label, n = name, 2
        while label.lower() in labels:
            label, n = f"{name} {n}", n + 1
        labels.add(label.lower())
        entries.append({"path": path, "label": label})
    disk = volume(dest)
    new = {"id": uuid.uuid4().hex, "sources": entries, "dest": dest, "serial": disk and disk[1], "disk": disk and disk[2],
           "computer": os.environ.get("COMPUTERNAME", "PC"), "last": None, "result": None}
    with _lock:
        _save([*load(), new])
    return new


def locate(s):
    """Ο φάκελος προορισμού τώρα. Ο εξωτερικός δίσκος βρίσκεται από τον αριθμό του, ακόμα κι αν άλλαξε γράμμα."""
    dest = s["dest"]
    if s["serial"] is None:
        return dest if os.path.isdir(dest) else None
    here = volume(dest)
    if here and here[1] == s["serial"]:
        return dest if os.path.isdir(dest) else None
    for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        other = volume(letter + ":\\")
        if other and other[1] == s["serial"]:
            moved = letter + dest[1:]
            return moved if os.path.isdir(moved) else None
    return None


def home(s, dest):
    places = [os.path.join(dest, name, s["computer"]) for name in (*both(TOP), *both(BEFORE))]  # αντίγραφο που ξεκίνησε στην άλλη γλώσσα συνεχίζει εκεί
    return next((p for p in places if os.path.isdir(p)), os.path.join(dest, T(TOP), s["computer"]))


# ---------------------------------------------------------------- σύγκριση
def _same_time(a, b, fat):
    gap = abs(a - b)
    return gap <= 2 or fat and abs(gap - 3600) <= 2  # το FAT32 γράφει τοπική ώρα: μία ώρα διαφορά στη θερινή


def _walk(source, target, skipped):
    """(σχετική διαδρομή, entry, υπάρχον αντίγραφο ή None) για κάθε αρχείο."""
    stack = [""]
    while stack:
        rel = stack.pop()
        try:
            entries = list(os.scandir(os.path.join(source, rel)))
        except OSError:
            if not rel:
                raise
            skipped.append({"name": rel, "why": T("τα Windows δεν επιτρέπουν την ανάγνωση του φακέλου")})
            continue
        try:
            there = {e.name.lower(): e for e in os.scandir(os.path.join(target, rel))}
        except (FileNotFoundError, NotADirectoryError):
            there = {}
        for e in entries:
            path, low = os.path.join(rel, e.name), e.name.lower()
            if e.is_symlink() or e.is_junction():
                skipped.append({"name": path, "why": T("είναι συντόμευση προς άλλον φάκελο")})
            elif e.is_dir(follow_symlinks=False):
                if low not in SKIP_DIRS:
                    stack.append(path)
            elif low not in SKIP_FILES and not low.startswith(("~$", "ntuser.dat")) and not low.endswith(PART):
                yield path, e, there.get(low)


def gb(size):
    for unit, step in (("GB", 2 ** 30), ("MB", 2 ** 20)):
        if size >= step:
            return f"{size / step:.1f} {unit}".replace(".", "." if current() == "en" else ",")
    return f"{max(1, round(size / 1e3))} KB" if size else "0 KB"


def preview(set_id):
    s = get(set_id)
    dest = locate(s)
    if not dest:
        raise ValueError(T(t"Δεν βρίσκω τον προορισμό{T(t' στον δίσκο «{s["disk"]}»') if s['disk'] else ''} ({s['dest']}). Σύνδεσε τον δίσκο ή έλεγξε το δίκτυο και ξαναδοκίμασε."))
    disk = volume(dest)
    fat = bool(disk and disk[3].upper() in ("FAT", "FAT32"))
    base = home(s, dest)
    items, skipped, rows, same, size, changed = [], [], [], 0, 0, 0
    missing = []
    for source in s["sources"]:
        root, target = lp(source["path"]), lp(os.path.join(base, source["label"]))
        if not os.path.isdir(root):
            missing.append(source["path"])
            continue
        for rel, e, old in _walk(root, target, skipped):
            name = os.path.join(source["label"], rel)
            try:
                st = e.stat(follow_symlinks=False)
                old_st = old.stat() if old else None
            except OSError:
                skipped.append({"name": name, "why": T("δεν διαβάζεται")})
                continue
            if old_st and old.is_file() and old_st.st_size == st.st_size and _same_time(old_st.st_mtime, st.st_mtime, fat):
                same += 1
            elif st.st_file_attributes & CLOUD_ONLY:
                skipped.append({"name": name, "why": T("βρίσκεται μόνο στο cloud (π.χ. OneDrive), όχι σε αυτόν τον υπολογιστή")})
            elif fat and st.st_size >= 1 << 32:
                skipped.append({"name": name, "why": T("είναι πάνω από 4 GB και ο δίσκος προορισμού (FAT32) δεν το χωρά")})
            else:
                items.append({"name": name, "src": os.path.join(root, rel), "dst": os.path.join(target, rel), "rel": name, "size": st.st_size,
                              "stamp": (st.st_size, st.st_mtime_ns)})
                size += st.st_size
                changed += bool(old)
                if len(rows) < 300:
                    rows.append({"cells": [name, T("Άλλαξε") if old else T("Νέο"), gb(st.st_size)], "warn": False})
    if missing and len(missing) == len(s["sources"]):
        raise ValueError(T("Δεν βρίσκω τους φακέλους που θέλεις να αντιγράψεις: ") + ", ".join(missing))
    free = shutil.disk_usage(dest).free
    if size + (50 << 20) > free:
        raise ValueError(T(t"Δεν χωράει. Χρειάζονται {gb(size)} και ο προορισμός έχει ελεύθερα {gb(free)}. Άδειασε χώρο ή διάλεξε μεγαλύτερο δίσκο."))
    warnings = [T(t"Αυτοί οι φάκελοι δεν βρέθηκαν και δεν θα αντιγραφούν τώρα: {', '.join(missing)}")] if missing else []
    if any(physical_disks(x["path"]) & physical_disks(dest) for x in s["sources"]):
        warnings.append(T("Το αντίγραφο είναι στον ίδιο δίσκο με τα αρχικά. Αν χαλάσει ο δίσκος, χάνονται και τα δύο. Προτίμησε εξωτερικό δίσκο."))
    cloud = sum("cloud" in x["why"] for x in skipped)
    if cloud:
        warnings.append(T(t"Αρχεία που είναι μόνο στο cloud και δεν θα αντιγραφούν: {cloud}. Για να μπουν, κατέβασέ τα πρώτα στον υπολογιστή."))
    if len(skipped) > 1000:
        counts = {}
        for x in skipped:
            counts[x["why"]] = counts.get(x["why"], 0) + 1
        skipped = [{"name": T(t"{n} αρχεία ή φάκελοι"), "why": why} for why, n in counts.items()]
    n = len(items)
    if not n and not missing:
        finished(s["id"], 0, 0)
    return {"items": items, "skipped": skipped, "open": base, "base": base, "set": s["id"], "dest": dest, "quiet": True, "confirm": None,
            "summary": [[T("Θα αντιγραφούν"), T(t"{n} αρχεία, {gb(size)}")],
                        [T("Από αυτά"), T(t"{n - changed} νέα και {changed} που άλλαξαν")],
                        [T("Υπάρχουν ήδη στο αντίγραφο"), T(t"{same} αρχεία")],
                        [T("Πού θα πάνε"), base], [T("Ελεύθερος χώρος μετά"), gb(free - size)],
                        [T("Τι σβήνεται"), T(t"Τίποτα. Η παλιά μορφή όσων άλλαξαν μένει στον φάκελο «{existing(base, OLD)}»")]],
            "table": {"heads": [T("Αρχείο") + (T(t" (τα πρώτα 300 από τα {n})") if n > 300 else ""), T("Τι είναι"), T("Μέγεθος")], "rows": rows},
            "warnings": warnings, "run_label": T(t"Αντιγραφή {n} αρχείων") if n != 1 else T("Αντιγραφή 1 αρχείου"),
            "empty": [T("Το αντίγραφο είναι ενημερωμένο"), T(t"Και τα {same} αρχεία υπάρχουν ήδη στο αντίγραφο.") if not skipped else
                      T(t"{same} αρχεία υπάρχουν ήδη στο αντίγραφο. Δες παρακάτω ποια δεν μπορούν να αντιγραφούν.")]}


# ---------------------------------------------------------------- εκτέλεση
def prepare(plan, job):
    os.makedirs(lp(plan["base"]), exist_ok=True)
    plan["old"] = os.path.join(lp(plan["base"]), existing(plan["base"], OLD), f"{datetime.datetime.now():%Y-%m-%d %H%M%S}")


def run(item, plan, job):
    try:
        return _copy(item, plan, job)
    except OSError as error:
        if error.errno == 28:
            raise Stop(T("Ο δίσκος προορισμού γέμισε. Όσα αντιγράφηκαν μένουν."))
        if not os.path.isdir(plan["dest"]):
            raise Stop(T("Χάθηκε η σύνδεση με τον προορισμό. Σύνδεσέ τον ξανά και ξεκίνα πάλι: θα συνεχίσει από εκεί που έμεινε."))
        raise


def _copy(item, plan, job):
    dst, part = item["dst"], item["dst"] + PART
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    digest, done, total = hashlib.blake2b(), 0, item["size"]
    try:
        with open(item["src"], "rb") as src, open(part, "wb") as out:
            while data := src.read(CHUNK):
                digest.update(data)
                out.write(data)
                done += len(data)
                job.step(item["name"] + (f" ({done * 100 // total}%)" if total > 20 * CHUNK else ""))
            out.flush()
            os.fsync(out.fileno())
        after = os.stat(item["src"])
        if (after.st_size, after.st_mtime_ns) != tuple(item["stamp"]) or done != total:
            raise RuntimeError(T("το αρχείο άλλαξε την ώρα της αντιγραφής"))
        if _hash_from_disk(part) != digest.digest():
            raise RuntimeError(T("το αντίγραφο δεν γράφτηκε σωστά, ίσως ο δίσκος έχει πρόβλημα"))
        os.utime(part, ns=(after.st_atime_ns, after.st_mtime_ns))
        if os.path.lexists(dst):
            old = os.path.join(plan["old"], item["rel"])
            os.makedirs(os.path.dirname(old), exist_ok=True)
            os.rename(dst, old)
        os.rename(part, dst)
    finally:
        if os.path.exists(part):
            os.remove(part)
    return gb(total)


def finished(set_id, failed, done):
    update(set_id, last=datetime.datetime.now().isoformat(timespec="seconds"),
           result=T(t"{failed} αρχεία δεν αντιγράφηκαν") if failed else (T(t"Αντιγράφηκαν {done} αρχεία") if done else T("Ήταν ήδη ενημερωμένο")))


def finish(plan, job):
    finished(plan["set"], len(job.failed), len(job.done))
    from . import tray  # η υπενθύμιση του βοηθού μετράει από εδώ
    tray.backup_changed()

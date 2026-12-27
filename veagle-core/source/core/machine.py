"""Ο υπολογιστής: ταχύτητα και αληθινή χωρητικότητα δίσκων, προγράμματα, ενημερώσεις, οδηγοί, θερμοκρασίες."""
import ctypes
import datetime
import json
import mmap
import os
import random
import re
import shutil
import struct
import subprocess
import time
import winreg
from ctypes import wintypes

import psutil

from . import companions, history
from .jobs import Cancelled
from .lang import T
from .tidy import size

HIDE = 0x08000000
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateFileW.restype = wintypes.HANDLE
k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
k32.CloseHandle.argtypes = [wintypes.HANDLE]
for name in ("ReadFile", "WriteFile"):
    getattr(k32, name).argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p]
k32.SetFilePointerEx.argtypes = [wintypes.HANDLE, ctypes.c_int64, ctypes.c_void_p, wintypes.DWORD]
k32.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p]
k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
ntdll = ctypes.WinDLL("ntdll")
ntdll.NtQueryInformationFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, wintypes.ULONG, ctypes.c_int]
BAD = ctypes.c_void_p(-1).value
BLOCK = 4 << 20
REMOVABLE = {7: "USB", 12: "SD", 13: "MMC"}
TEST = re.compile(r"(nexus|veagle)-test-\d{4}\.bin")


class Raw:
    """Αρχείο που γράφεται και διαβάζεται απευθείας από τον δίσκο, χωρίς τη μνήμη των Windows στη μέση."""

    def __init__(self, path, temporary=False):
        access, how = (0xC0000000, 1) if temporary else (0x80000000, 3)
        self.handle = k32.CreateFileW(path, access, 0 if temporary else 1, None, how, 0x20000000 | (0x84000000 if temporary else 0), None)
        if self.handle in (None, BAD):
            raise ctypes.WinError(ctypes.get_last_error())
        self.map = mmap.mmap(-1, BLOCK)  # η μνήμη του ξεκινά σε στρογγυλή διεύθυνση, όπως ζητούν τα Windows
        self.view = (ctypes.c_char * BLOCK).from_buffer(self.map)

    def _io(self, call, length):
        done = wintypes.DWORD()
        if not call(self.handle, self.view, length, ctypes.byref(done), None):
            raise ctypes.WinError(ctypes.get_last_error())
        return done.value

    def read(self, length=BLOCK):
        return self._io(k32.ReadFile, length)

    def write(self, length=BLOCK):
        return self._io(k32.WriteFile, length)

    def seek(self, at):
        k32.SetFilePointerEx(self.handle, at, None, 0)

    def close(self):
        k32.CloseHandle(self.handle)
        del self.view
        self.map.close()


def _query(device, prop, length=1024):
    handle = k32.CreateFileW(device, 0, 3, None, 3, 0, None)
    if handle in (None, BAD):
        return None
    try:
        ask, out, got = struct.pack("<III", prop, 0, 0), ctypes.create_string_buffer(length), wintypes.DWORD()
        return out.raw[:got.value] if k32.DeviceIoControl(handle, 0x2D1400, ask, len(ask), out, length, ctypes.byref(got), None) else None
    finally:
        k32.CloseHandle(handle)


def _model(data):
    out = []
    for at in (12, 16):  # κατασκευαστής, μοντέλο
        start = struct.unpack_from("<I", data, at)[0] if data and len(data) > 32 else 0
        if start:
            out.append(data[start:data.index(b"\0", start)].decode("ascii", "ignore").strip())
    return " ".join(x for x in out if x)


def drives():
    """Οι δίσκοι με γράμμα, και ποιοι είναι στικάκια ή κάρτες."""
    out = []
    for part in psutil.disk_partitions():
        try:
            use = shutil.disk_usage(part.mountpoint)
        except OSError:
            continue
        info = _query("\\\\.\\" + part.mountpoint[:2], 0)
        bus = struct.unpack_from("<I", info, 28)[0] if info and len(info) > 32 else 0
        out.append({"path": part.mountpoint, "name": _model(info) or part.mountpoint, "free": use.free, "total": use.total, "stick": bus in REMOVABLE})
    return out


def users_of(path):
    """Ποιες διεργασίες έχουν ανοιχτό αυτό το αρχείο ή τον φάκελο. None αν δεν απαντά ο δίσκος. Δεν ανοίγει το περιεχόμενο."""
    handle = k32.CreateFileW(path, 0x80, 7, None, 3, 0x02200000, None)
    if handle in (None, BAD):
        return None
    try:
        status, out = (ctypes.c_void_p * 2)(), ctypes.create_string_buffer(1 << 14)
        if ntdll.NtQueryInformationFile(handle, status, out, len(out), 47):  # FileProcessIdsUsingFileInformation
            return None
        count = min(struct.unpack_from("<I", out)[0], (len(out) - 8) // 8)
        return {pid for pid in struct.unpack_from(f"<{count}Q", out, 8) if pid != os.getpid()}
    finally:
        k32.CloseHandle(handle)


def _refused():
    """Τι σημείωσαν τα Windows τις τελευταίες 24 ώρες, όταν αρνήθηκαν μια αφαίρεση: [(ώρα, πρόγραμμα)]."""
    command = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-Kernel-PnP';Id=225;"
               "StartTime=(Get-Date).AddDays(-1)} -MaxEvents 20 -ErrorAction SilentlyContinue | ForEach-Object { $_.TimeCreated.ToString('HH:mm') + '|' + $_.Properties[2].Value }")
    try:
        text = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True, encoding="utf-8", errors="replace", timeout=30, creationflags=HIDE).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    return list(dict.fromkeys((when, path.split("\\")[-1].strip()) for when, _, path in (line.partition("|") for line in text.splitlines()) if path.strip()))


def _advice(name):
    name = name.lower()
    if name == "explorer.exe":
        return T("Κλείσε τα ανοιχτά παράθυρα φακέλων.")
    if name in ("msmpeng.exe", "searchindexer.exe", "searchprotocolhost.exe", "system"):
        return T("Είναι των Windows. Περίμενε ένα λεπτό και δοκίμασε ξανά.")
    if name in ("cmd.exe", "powershell.exe", "pwsh.exe", "windowsterminal.exe"):
        return T("Κλείσε το παράθυρο με τις εντολές.")
    return T("Αποθήκευσε ό,τι έχεις ανοιχτό σε αυτό και κλείσ' το.")


def busy(path):
    """Γρήγορο κοίταγμα: το έχει κάποιος ανοιχτό; Ζητά για μια στιγμή να το έχει μόνο του, χωρίς να διαβάσει ή να αλλάξει κάτι. None αν δεν ξέρω."""
    for access in (0x10000, 0x80000000):  # αν δεν επιτρέπεται το πρώτο, π.χ. σε κλειδωμένο στικάκι, δοκιμάζω το δεύτερο
        handle = k32.CreateFileW(path, access, 0, None, 3, 0x02200000, None)
        if handle not in (None, BAD):
            k32.CloseHandle(handle)
            return False
        if ctypes.get_last_error() == 32:
            return True
    return None


def _holders(task, root):
    """{διεργασία: τι κρατά} για έναν δίσκο, φάκελο ή αρχείο, αν πρόλαβα να τα κοιτάξω όλα, και αν κάτι είναι πιασμένο χωρίς να ξέρω από ποιον."""
    found, seen, stack, start, unknown = {}, 0, [root], time.monotonic(), False

    def look(path):
        nonlocal unknown
        taken = busy(path)
        if taken is False and path != root:
            return
        pids = users_of(path)  # αργεί, γι' αυτό μόνο για όσα είναι πιασμένα
        unknown = unknown or bool(taken and not pids)
        for pid in pids or ():
            found.setdefault(pid, path)
    while stack:
        here = stack.pop()
        look(here)
        try:
            entries = list(os.scandir(here)) if os.path.isdir(here) else []
        except OSError:
            continue
        for e in entries:
            seen += 1
            if seen % 50 == 0:
                task.step(T(t"Κοιτάζω τα αρχεία: {seen}"))
            try:
                inside = e.is_dir(follow_symlinks=False) and not e.is_junction()
            except OSError:
                continue
            if inside:
                stack.append(e.path)
            else:
                look(e.path)
        if time.monotonic() - start > 40:
            break
    # Προγράμματα που τρέχουν από εκεί μέσα ή δουλεύουν σε αυτόν τον φάκελο. Τα ανοιχτά αρχεία τους αργούν πολύ, οπότε μόνο αν δεν απαντά ο δίσκος, π.χ. δικτύου.
    slow, everyone, base = not found and users_of(root) is None, list(psutil.process_iter()), root.lower().rstrip("\\") + "\\"
    for i, p in enumerate(everyone):
        task.step(T("Ρωτάω τα προγράμματα που τρέχουν"), i, len(everyone))
        if p.pid == os.getpid() or p.pid in found:
            continue
        for ask in (p.exe, p.cwd, *([lambda p=p: [f.path for f in p.open_files()]] if slow else [])):
            try:
                answer = ask()
            except (psutil.Error, OSError):
                continue
            hit = next((x for x in ([answer] if isinstance(answer, str) else answer or ()) if x and (x.lower().rstrip("\\") + "\\").startswith(base)), None)
            if hit:
                found[p.pid] = hit
                break
    return found, not stack, unknown


def _held_rows(found, root, itself):
    rows = {}
    for pid, path in found.items():
        try:
            name = psutil.Process(pid).name()
        except psutil.Error:
            continue
        same = path.lower().rstrip("\\") == root.lower().rstrip("\\")
        rows.setdefault((name, path), [name, itself if same else os.path.relpath(path, root), _advice(name)])
    return sorted(rows.values(), key=lambda r: r[0].lower())


def _held_table(rows):
    return [{"title": T("Το κρατούν τώρα"), "heads": [T("Πρόγραμμα"), T("Τι έχει ανοιχτό"), T("Τι να κάνεις")], "rows": rows}] if rows else []


def holding(task, args):
    """Ποιο πρόγραμμα κρατά το στικάκι. Μόνο κοιτάζει: δεν κλείνει τίποτα και δεν αφαιρεί τον δίσκο."""
    root = _drive(args["drive"], stick=True)["path"]
    found, whole, unknown = _holders(task, root)
    task.step(T("Διαβάζω τι σημείωσαν τα Windows"))
    refused, rows = _refused(), _held_rows(found, root, T("Ο ίδιος ο δίσκος"))
    notes = [T("Κλείσε τα προγράμματα του πίνακα και πάτα «Ξανά».")] if rows else [
        T("Κάτι το κρατά, αλλά τα Windows δεν λένε ποιο πρόγραμμα. Κλείσε όσα έχεις ανοιχτά και δοκίμασε ξανά.")] if unknown else [
        T("Αυτή τη στιγμή δεν βλέπω πρόγραμμα να το κρατά. Κάνε τώρα «Ασφαλή κατάργηση» από το εικονίδιο δίπλα στο ρολόι."),
        T("Αν τα Windows αρνηθούν, έλα πίσω και πάτα «Ξανά». Συνήθως σημειώνουν ποιο πρόγραμμα έφταιγε και θα το δεις εδώ.")]
    if not whole:
        notes.append(T("Έχει πάρα πολλά αρχεία και δεν τα κοίταξα όλα."))
    notes.append(T("Αν δεν βγαίνει με τίποτα, κλείσε τον υπολογιστή και βγάλ' το όταν σβήσει."))
    tables = _held_table(rows)
    if refused:
        notes.append(T("Ο πίνακας με τις αρνήσεις αφορά όλες τις συσκευές, όχι μόνο αυτόν τον δίσκο."))
        tables.append({"title": T("Αρνήσεις των Windows, τελευταίες 24 ώρες"), "heads": [T("Ώρα"), T("Πρόγραμμα")], "rows": [list(r) for r in refused]})
    return {"facts": [[T("Δίσκος"), root], [T("Προγράμματα που τον κρατούν"), str(len({r[0] for r in rows}))]], "notes": notes, "tables": tables}


def may_delete(path):
    """Τι θα απαντούσαν τα Windows σε μια διαγραφή: 0 ναι, 5 δεν επιτρέπεται, 32 το κρατά άλλος. Ζητά μόνο το δικαίωμα, δεν σβήνει."""
    handle = k32.CreateFileW(path, 0x10000, 7, None, 3, 0x02200000, None)
    if handle in (None, BAD):
        return ctypes.get_last_error()
    k32.CloseHandle(handle)
    return 0


def locked(task, args):
    """Γιατί δεν σβήνεται ή δεν μετακινείται ένα αρχείο ή φάκελος. Μόνο κοιτάζει."""
    target = os.path.abspath(os.path.join(args["folder"], args["name"]) if args["name"] else args["folder"])
    if not os.path.exists(target):
        raise ValueError(T("Δεν υπάρχει πια σε αυτό το σημείο"))
    folder, answer = os.path.isdir(target), may_delete(target)
    found, whole, unknown = _holders(task, target)
    rows, notes = _held_rows(found, target, T("Ο ίδιος ο φάκελος") if folder else os.path.basename(target)), []
    windows = os.environ["SystemRoot"].lower()
    if (target.lower() + "\\").startswith(windows + "\\") or len(os.path.splitdrive(target)[1]) < 2:
        notes.append(T("Αυτό το χρειάζονται τα Windows. Μην το σβήσεις."))
    elif rows:
        notes.append(T("Κλείσε τα προγράμματα του πίνακα και δοκίμασε ξανά."))
    elif answer == 32 or unknown:
        notes.append(T("Κάτι το κρατά, αλλά τα Windows δεν λένε ποιο πρόγραμμα. Κάνε επανεκκίνηση και δοκίμασε πριν ανοίξεις οτιδήποτε."))
    elif answer == 5:
        notes.append(T("Δεν το κρατά πρόγραμμα. Δεν έχεις δικαίωμα να το σβήσεις: ανήκει σε άλλον χρήστη ή στα Windows. Αν δεν ξέρεις τι είναι, άφησέ το."))
    else:
        notes.append(T("Αυτή τη στιγμή δεν βλέπω κάτι να το κρατά. Δοκίμασε τώρα να το σβήσεις ή να το μετακινήσεις."))
    if not folder and os.stat(target).st_file_attributes & 1:
        notes.append(T("Είναι σημειωμένο «Μόνο για ανάγνωση». Δεξί κλικ, Ιδιότητες, και ξετσέκαρέ το."))
    if len(target) > 259:
        notes.append(T("Η διαδρομή του είναι πολύ μεγάλη. Δώσε πιο μικρό όνομα στον φάκελο που το έχει."))
    if not whole:
        notes.append(T("Έχει πάρα πολλά αρχεία και δεν τα κοίταξα όλα."))
    return {"facts": [[T("Φάκελος") if folder else T("Αρχείο"), target], [T("Προγράμματα που το κρατούν"), str(len({r[0] for r in rows}))]], "notes": notes, "tables": _held_table(rows)}


# --- Στικάκι που δεν δέχεται αρχεία
def _policy(path, name):
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            return winreg.QueryValueEx(key, name)[0] == 1
    except OSError:
        return False


def forbidden():
    """Απαγορεύουν τα ίδια τα Windows την εγγραφή σε στικάκια;"""
    rules, disks = r"SOFTWARE\Policies\Microsoft\Windows\RemovableStorageDevices", r"\{53f5630d-b6bf-11d0-94f2-00a0c91efb8b}"
    return (_policy(r"SYSTEM\CurrentControlSet\Control\StorageDevicePolicies", "WriteProtect") or _policy(rules, "Deny_All") or _policy(rules + disks, "Deny_Write")
            or _policy(r"SYSTEM\CurrentControlSet\Policies\Microsoft\FVE", "RDVDenyWriteAccess"))


def _volume(root):
    """(σύστημα αρχείων, είναι μόνο για ανάγνωση)"""
    kind, flags = ctypes.create_unicode_buffer(64), wintypes.DWORD()
    if not k32.GetVolumeInformationW(ctypes.c_wchar_p(root), None, 0, None, None, ctypes.byref(flags), kind, 64):
        return "", False
    return kind.value, bool(flags.value & 0x80000)


def protected(device):
    """Λέει ο ίδιος ο δίσκος ότι είναι κλειδωμένος; (διακόπτης ή χαλασμένη μνήμη)"""
    handle = k32.CreateFileW(device, 0, 3, None, 3, 0, None)
    if handle in (None, BAD):
        return False
    try:
        got = wintypes.DWORD()
        return not k32.DeviceIoControl(handle, 0x70024, None, 0, None, 0, ctypes.byref(got), None) and ctypes.get_last_error() == 19
    finally:
        k32.CloseHandle(handle)


def try_write(root):
    """Γράφει ένα μικρό αρχείο, το διαβάζει πίσω και τα Windows το σβήνουν μόλις κλείσει. Επιστρέφει τον κωδικό λάθους ή 0."""
    data, path = os.urandom(65536), os.path.join(root, f"veagle-test-{random.randrange(9000, 9999)}.bin")
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_RDWR | os.O_BINARY | os.O_TEMPORARY)
        try:
            os.write(fd, data)
            os.fsync(fd)
            os.lseek(fd, 0, os.SEEK_SET)
            return 0 if os.read(fd, len(data)) == data else 23
        finally:
            os.close(fd)
    except OSError as error:
        return error.winerror or {28: 112, 13: 5, 30: 19}.get(error.errno, -1)


def no_write(task, args):
    """Γιατί ένα στικάκι δεν δέχεται αρχεία."""
    drive = _drive(args["drive"], stick=True)
    root, free = drive["path"], drive["free"]
    task.step(T("Ρωτάω τα Windows για τον δίσκο"))
    kind, readonly = _volume(root)
    rules, switch = forbidden(), protected("\\\\.\\" + root[:2])
    task.step(T("Δοκιμάζω να γράψω ένα μικρό αρχείο"))
    error = try_write(root) if free > 1 << 20 else 112
    notes = []
    if not error:
        result = T("Γράφει κανονικά")
        notes.append(T("Έγραψα ένα μικρό αρχείο, το διάβασα πίσω και σβήστηκε. Το στικάκι δέχεται αρχεία."))
        if kind.upper() in ("FAT", "FAT32"):
            notes.append(T(t"Είναι σε μορφή {kind}, που δεν δέχεται αρχείο πάνω από 4 GB. Αν σου λέει ότι το αρχείο είναι πολύ μεγάλο, αυτό φταίει. Με μορφή exFAT λύνεται, αλλά η αλλαγή σβήνει ό,τι έχει μέσα: αντίγραψέ τα πρώτα αλλού."))
        notes.append(T("Αν δεν δέχεται ένα συγκεκριμένο αρχείο, δες αν χωρά και αν έχει πολύ μεγάλο όνομα."))
    elif rules:
        result = T("Το απαγορεύουν τα Windows")
        notes.append(T("Ο υπολογιστής έχει κανόνα που δεν αφήνει εγγραφή σε στικάκια. Σε υπολογιστή δουλειάς τον βάζει ο διαχειριστής: ρώτησέ τον. Το στικάκι δεν φταίει."))
    elif switch or readonly or error == 19:
        result = T("Είναι κλειδωμένο")
        notes += [T("Δες αν έχει μικρό διακόπτη στο πλάι, με λουκέτο ή τη λέξη Lock. Οι κάρτες SD τον έχουν στον προσαρμογέα. Σπρώξ' τον από την άλλη και βάλ' το ξανά."),
                  T("Δοκίμασέ το σε άλλη θύρα και σε άλλον υπολογιστή."),
                  T("Αν δεν έχει διακόπτη και κάνει παντού το ίδιο, μάλλον η μνήμη του τελειώνει και κλείδωσε μόνο του για να μη χαθούν τα αρχεία. Αντίγραψέ τα αλλού σήμερα και πάρε άλλο.")]
    elif error in (112, 39):
        result = T("Είναι γεμάτο")
        notes.append(T("Δεν έχει χώρο. Μετακίνησε κάτι αλλού και άδειασε και τον Κάδο, γιατί όσα σβήνεις από εξωτερικό δίσκο μπορεί να μένουν εκεί."))
    elif error == 5:
        result = T("Δεν έχεις δικαίωμα")
        notes.append(T("Ο δίσκος δεν αφήνει τον δικό σου χρήστη να γράψει στην αρχή του. Δοκίμασε μέσα σε έναν φάκελό του, ή ζήτα από όποιον τον ετοίμασε να σου δώσει δικαίωμα."))
    else:
        result = T("Μάλλον έχει χαλάσει")
        notes.append(T(t"Τα Windows απάντησαν με λάθος {error}. Αντίγραψε πρώτα τα αρχεία σου αλλού. Μετά: δεξί κλικ στον δίσκο, Ιδιότητες, Εργαλεία, Έλεγχος."))
    return {"facts": [[T("Αποτέλεσμα"), result], [T("Δίσκος"), f"{root[:2]} {drive['name']}"], [T("Ελεύθερος χώρος"), size(free)], *([[T("Μορφή"), kind]] if kind else [])], "notes": notes, "tables": []}


def _drive(path, stick=False):
    drive = next((d for d in drives() if d["path"] == path), None)
    if not drive:
        raise ValueError(T("Ο δίσκος δεν βρέθηκε. Έλεγξε ότι είναι συνδεδεμένος."))
    if stick and not drive["stick"]:
        raise ValueError(T("Αυτός ο έλεγχος γίνεται μόνο σε στικάκια, κάρτες και δίσκους USB."))
    return drive


def _mb(amount, seconds):
    return amount / 1e6 / max(seconds, 1e-6)


def disk_speed(task, args):
    drive = _drive(args["drive"])
    temp = os.environ.get("TEMP", "")
    here = temp if os.path.splitdrive(temp)[0].lower() == drive["path"][:2].lower() and os.path.isdir(temp) else drive["path"]
    if drive["free"] < 2 << 30:
        raise ValueError(T("Χρειάζονται τουλάχιστον 2 GB ελεύθερα για τη δοκιμή."))
    raw = Raw(os.path.join(here, f"nexus-speed-{os.getpid()}-{random.randrange(10**6)}.tmp"), temporary=True)  # τα Windows το σβήνουν μόλις κλείσει
    try:
        raw.map[:] = os.urandom(BLOCK)
        blocks, start = 0, time.perf_counter()
        while blocks < 256 and (blocks < 8 or time.perf_counter() - start < 10):
            task.step(T("Μετράω πόσο γρήγορα γράφει"), blocks, 512)
            raw.write()
            blocks += 1
        wrote = _mb(blocks * BLOCK, time.perf_counter() - start)
        raw.seek(0)
        start = time.perf_counter()
        for i in range(blocks):
            task.step(T("Μετράω πόσο γρήγορα διαβάζει"), 256 + i, 512)
            raw.read()
        read = _mb(blocks * BLOCK, time.perf_counter() - start)
        task.step(T("Μετράω μικρά κομμάτια σε τυχαία σημεία"), 500, 512)
        small, start = 0, time.perf_counter()
        while time.perf_counter() - start < 2:
            raw.seek(random.randrange(blocks * 1024) * 4096)
            raw.read(4096)
            small += 1
        each = small / (time.perf_counter() - start)
    finally:
        raw.close()
    kind = (T("Πολύ γρήγορος. Έτσι είναι οι δίσκοι NVMe.") if read > 1200 else T("Γρήγορος. Έτσι είναι οι δίσκοι SSD.") if read > 280 and each > 1500 else
            T("Μέτριος. Έτσι είναι οι μηχανικοί δίσκοι και τα καλά στικάκια.") if read > 70 else T("Αργός. Συνηθισμένο σε απλά στικάκια και σε παλιά θύρα USB."))
    return {"facts": [[T("Δίσκος"), f"{drive['path']}  {drive['name']}"], [T("Διαβάζει"), f"{read:.0f} MB/s"], [T("Γράφει"), f"{wrote:.0f} MB/s"],
                      [T("Μικρά κομμάτια"), T(t"{each:.0f} το δευτερόλεπτο")], [T("Με λίγα λόγια"), kind]],
            "notes": [T("Αν τρέχει κάτι άλλο την ίδια ώρα, ο αριθμός βγαίνει μικρότερος. Κάν' το δύο φορές για σιγουριά.")], "tables": []}


def _fill(base, index):
    data = bytearray(base)
    stamp = struct.pack("<QQ", index, index ^ 0x5645414743454E58)
    for at in range(0, BLOCK, 4096):
        data[at:at + 16] = stamp
    return bytes(data)


def real_size(task, args):
    """Γεμίζει τον ελεύθερο χώρο ενός άδειου στικακιού και διαβάζει πίσω ό,τι έγραψε."""
    drive = _drive(args["drive"], stick=True)
    root = drive["path"]
    others = [e.name for e in os.scandir(root) if e.name.lower() not in ("system volume information", "$recycle.bin") and not TEST.fullmatch(e.name)]
    if others:  # ένα ψεύτικο στικάκι γράφει πάνω σε ό,τι έχει ήδη μέσα
        raise ValueError(T(t"Το {root} έχει μέσα αρχεία, π.χ. «{others[0]}». Αντίγραψέ τα αλλού και άδειασέ το πρώτα. Αν είναι ψεύτικο, η δοκιμή θα τα χαλούσε."))
    if args.get("sure") is not True:
        raise ValueError(T("Χρειάζεται επιβεβαίωση"))
    mine = [os.path.join(root, e.name) for e in os.scandir(root) if TEST.fullmatch(e.name)]  # από δοκιμή που κόπηκε στη μέση
    for path in mine:
        os.remove(path)
    free = shutil.disk_usage(root).free
    blocks, per, made, good, problem = int(free * args.get("part", 1) - 16 * 1048576) // BLOCK, 256, [], 0, None
    if blocks < 1:
        raise ValueError(T("Δεν υπάρχει ελεύθερος χώρος για δοκιμή."))
    base, written = os.urandom(BLOCK), 0
    start = time.perf_counter()
    try:
        try:
            for first in range(0, blocks, per):
                path = os.path.join(root, f"veagle-test-{first // per:04d}.bin")
                made.append(path)
                with open(path, "xb", buffering=0) as fp:
                    for i in range(first, min(first + per, blocks)):
                        task.step(T(t"Γράφω: {size(i * BLOCK)} από {size(blocks * BLOCK)}"), i, blocks * 2)
                        fp.write(_fill(base, i))
                        written += 1
                    os.fsync(fp.fileno())
        except Cancelled:
            raise
        except OSError as error:
            problem = T(t"Σταμάτησε να γράφει στα {size(written * BLOCK)}: {error.strerror}")
        wrote = _mb(written * BLOCK, time.perf_counter() - start)
        start, read = time.perf_counter(), 0
        try:
            for n, path in enumerate(made):
                raw = Raw(path)
                try:
                    for i in range(n * per, min((n + 1) * per, written)):
                        task.step(T(t"Διαβάζω πίσω: {size(i * BLOCK)} από {size(written * BLOCK)}"), blocks + i, blocks * 2)
                        read += 1
                        if raw.read() == BLOCK and raw.map[:] == _fill(base, i):
                            good += 1
                finally:
                    raw.close()
        except Cancelled:
            raise
        except OSError as error:
            problem = problem or T(t"Δεν διαβάζεται πια μετά τα {size(good * BLOCK)}: {error.strerror}")
        speed = _mb(read * BLOCK, time.perf_counter() - start)
    finally:
        left = 0
        for path in made:
            try:
                os.remove(path)
            except OSError:
                left += os.path.exists(path)
    fine = good == blocks
    history.log(T(t"Έλεγχος χωρητικότητας {root} {drive['name']}: σωστά {size(good * BLOCK)} από {size(blocks * BLOCK)}"))
    return {"facts": [[T("Δίσκος"), f"{root}  {drive['name']}"], [T("Λέει ότι είναι"), size(drive["total"])], [T("Δοκίμασα"), size(blocks * BLOCK)], [T("Κράτησε σωστά"), size(good * BLOCK)],
                      [T("Ταχύτητα"), T(t"γράφει {wrote:.0f} MB/s, διαβάζει {speed:.0f} MB/s")],
                      [T("Αποτέλεσμα"), T("Είναι αληθινό. Ό,τι έγραψα, το διάβασα πίσω ίδιο.") if fine else T("Κάτι δεν πάει καλά. Είναι ψεύτικο ή χαλασμένο. Μην το εμπιστευτείς για αρχεία.")]],
            "notes": [n for n in (problem, T("Μερικά αρχεία «veagle-test» έμειναν στο στικάκι. Σβήσ' τα εσύ.") if left else None) if n], "tables": []}


# --- Προγράμματα
def _installed():
    found = {}
    path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    for root, view in ((winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY), (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY), (winreg.HKEY_CURRENT_USER, 0)):
        try:
            key = winreg.OpenKey(root, path, 0, winreg.KEY_READ | view)
        except OSError:
            continue
        with key:
            for i in range(winreg.QueryInfoKey(key)[0]):
                values = {}
                with winreg.OpenKey(key, winreg.EnumKey(key, i)) as item:
                    for name in ("DisplayName", "DisplayVersion", "Publisher", "InstallDate", "SystemComponent", "ParentKeyName", "ReleaseType", "EstimatedSize"):
                        try:
                            values[name] = winreg.QueryValueEx(item, name)[0]
                        except OSError:
                            pass
                title = str(values.get("DisplayName") or "").strip()
                if title and values.get("SystemComponent") != 1 and not values.get("ParentKeyName") and not values.get("ReleaseType"):
                    found.setdefault((title.lower(), str(values.get("DisplayVersion", ""))), (title, values))
    return sorted(found.values(), key=lambda f: f[0].lower())


def programs(task, args):
    rows = []
    for title, v in _installed():
        when = str(v.get("InstallDate", ""))
        rows.append([title, str(v.get("DisplayVersion", "")), str(v.get("Publisher", "")), f"{when[6:8]}/{when[4:6]}/{when[:4]}" if re.fullmatch(r"\d{8}", when) else ""])
    return {"facts": [[T("Προγράμματα"), str(len(rows))], [T("Υπολογιστής"), os.environ.get("COMPUTERNAME", "")]],
            "notes": [T("Αποθήκευσε τη λίστα κάπου εκτός αυτού του υπολογιστή. Κωδικοί και άδειες προγραμμάτων δεν περιέχονται."), T("Οι εφαρμογές του Microsoft Store δεν είναι εδώ. Ξαναμπαίνουν από τη Βιβλιοθήκη του Store.")],
            "tables": [{"heads": [T("Πρόγραμμα"), T("Έκδοση"), T("Εταιρεία"), T("Μπήκε")], "rows": rows}], "save": T("Προγράμματα")}


def parse_winget(text):
    """Οι στήλες του winget, σε όποια γλώσσα κι αν γράφει: τις βρίσκει από τη γραμμή με τις επικεφαλίδες πριν τις παύλες."""
    rows, starts = [], None
    lines = [line.split("\r")[-1].rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    for i, line in enumerate(lines):
        if re.fullmatch(r"-{20,}", line) and i:
            starts = [m.start() for m in re.finditer(r"\S+(?: \S+)*", lines[i - 1])]
            continue
        if starts is None or len(starts) < 4:
            continue
        if not line or len(line) <= starts[3]:
            starts = None
            continue
        ends = [*starts[1:], len(line)]
        cells = [line[a:b].strip() for a, b in zip(starts, ends)]
        if cells[1] and " " not in cells[1] and cells[3]:
            rows.append(cells[:4])
    return rows


def updates(task, args):
    exe = shutil.which("winget")
    if not exe:
        raise ValueError(T("Λείπει το winget της Microsoft. Στα Windows 11 υπάρχει ήδη. Στα Windows 10 μπαίνει από το Microsoft Store, με το όνομα «Εγκατάσταση εφαρμογής»."))
    task.step(T("Ρωτάω τη Microsoft για νεότερες εκδόσεις. Θέλει έως ένα λεπτό."))
    process = subprocess.Popen([exe, "upgrade", "--include-unknown", "--source", "winget", "--disable-interactivity"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=HIDE)
    try:
        out, start = None, time.monotonic()
        while out is None:
            try:
                out = process.communicate(timeout=0.5)[0]
            except subprocess.TimeoutExpired:
                task.check()
                if time.monotonic() - start > 180:
                    raise ValueError(T("Η Microsoft δεν απάντησε. Έλεγξε το internet και δοκίμασε ξανά."))
    finally:
        if process.poll() is None:
            process.kill()
    rows = parse_winget(out.decode("utf-8", "replace"))
    if not rows and process.returncode not in (0, 0x8A15002B, 0x8A15002B - (1 << 32), 0x8A150014, 0x8A150014 - (1 << 32)):
        raise ValueError(T("Το winget δεν απάντησε σωστά. Έλεγξε το internet και δοκίμασε ξανά."))
    return {"facts": [[T("Έχουν νεότερη έκδοση"), str(len(rows))]],
            "notes": [T("Άνοιξε κάθε πρόγραμμα και ενημέρωσέ το από μέσα, ή αντίγραψε την εντολή του και τρέξ' την στο Τερματικό. Εδώ δεν αλλάζει τίποτα.") if rows else T("Όσα προγράμματα γνωρίζει η Microsoft είναι στην τελευταία έκδοση.")],
            "tables": [{"heads": [T("Πρόγραμμα"), T("Έχεις"), T("Υπάρχει")], "rows": [[r[0], r[2], r[3]] for r in rows], "copy": [f"winget upgrade --id {r[1]} --exact" if "…" not in r[1] else "" for r in rows]}] if rows else []}


def save_drivers(task, args):
    name = T("Οδηγοί") + datetime.datetime.now().strftime(" %Y-%m-%d %H%M")
    out = os.path.join(args["folder"], name)
    if len(os.path.splitdrive(out)[0]) != 2:
        raise ValueError(T("Διάλεξε φάκελο σε δίσκο του υπολογιστή ή σε USB, όχι στο δίκτυο."))
    os.mkdir(out)
    task.step(T("Τα Windows ζητούν άδεια. Πάτα Ναι για να ξεκινήσει."))
    process = companions.run_as_admin(os.path.join(os.environ["SystemRoot"], "System32", "pnputil.exe"), f'/export-driver * "{out}"', os.environ["SystemRoot"])
    if not process:
        os.rmdir(out)
        raise ValueError(T("Δεν δόθηκε άδεια. Δεν έγινε τίποτα."))
    try:
        while k32.WaitForSingleObject(process, 500) == 0x102:
            # Το pnputil τρέχει ως διαχειριστής και δεν μπορώ να το σταματήσω στη μέση, γι' αυτό δεν κοιτάζω την ακύρωση.
            task.text = T(t"Αντιγράφω οδηγούς: {sum(e.is_dir() for e in os.scandir(out))}")
        code = wintypes.DWORD()
        k32.GetExitCodeProcess(process, ctypes.byref(code))
    finally:
        k32.CloseHandle(process)
    count = total = 0
    for root, _, files in os.walk(out):
        count += any(f.lower().endswith(".inf") for f in files)
        total += sum(os.path.getsize(os.path.join(root, f)) for f in files)
    if not count:
        try:
            os.rmdir(out)
        except OSError:
            pass
        raise ValueError(T(t"Τα Windows δεν έδωσαν τους οδηγούς (κωδικός {code.value})."))
    history.log(T(t"Αντίγραφο οδηγών: {count} στον φάκελο {out}"))
    return {"facts": [[T("Οδηγοί"), str(count)], [T("Πιάνουν"), size(total)]],
            "notes": [T("Κράτα τον φάκελο σε εξωτερικό δίσκο. Αν μετά από νέα εγκατάσταση λείπει κάποιος οδηγός: Διαχείριση συσκευών, δεξί κλικ στη συσκευή, Ενημέρωση προγράμματος οδήγησης, Αναζήτηση στον υπολογιστή μου, και δείξε αυτόν τον φάκελο.")]
            + ([T(t"Μερικοί δεν αντιγράφηκαν (κωδικός {code.value}).")] if code.value else []),
            "tables": [{"heads": [T("Φάκελος")], "rows": [[out]], "paths": [out]}]}


# --- Θερμοκρασίες
def _nvme_heat(device):
    """Θερμοκρασία δίσκου NVMe από το δελτίο υγείας του. Τα Windows το δίνουν και χωρίς δικαιώματα διαχειριστή."""
    handle = k32.CreateFileW(device, 0, 3, None, 3, 0, None)
    if handle in (None, BAD):
        return None
    try:
        ask = struct.pack("<II", 49, 0) + struct.pack("<10I", 3, 2, 2, 0, 40, 512, 0, 0, 0, 0)
        data, got = ctypes.create_string_buffer(ask, 1024), wintypes.DWORD()
        if not k32.DeviceIoControl(handle, 0x2D1400, data, 1024, data, 1024, ctypes.byref(got), None) or got.value < 64:
            return None
        return struct.unpack_from("<H", data.raw, 8 + struct.unpack_from("<I", data.raw, 24)[0] + 1)[0] - 273
    finally:
        k32.CloseHandle(handle)


def disk_heat():
    out = []
    for n in range(16):
        nvme = _nvme_heat(f"\\\\.\\PhysicalDrive{n}")
        if nvme is not None and -20 < nvme < 150:
            out.append((_model(_query(f"\\\\.\\PhysicalDrive{n}", 0)) or T(t"Δίσκος {n}"), nvme, 75))
            continue
        data = _query(f"\\\\.\\PhysicalDrive{n}", 52)
        if not data or len(data) < 40 or not struct.unpack_from("<H", data, 12)[0]:
            continue
        limit, heat = struct.unpack_from("<h", data, 10)[0], struct.unpack_from("<h", data, 26)[0]
        if -20 < heat < 150:
            out.append((_model(_query(f"\\\\.\\PhysicalDrive{n}", 0)) or T(t"Δίσκος {n}"), heat, limit if 40 < limit < 120 else 70))
    return out


def _nvidia():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    try:
        text = subprocess.run([exe, "--query-gpu=name,temperature.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=15, creationflags=HIDE).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [(a.strip(), int(b), 85) for a, _, b in (line.rpartition(",") for line in text.splitlines()) if b.strip().isdigit()]


def _zones():
    """Ό,τι λέει η μητρική στα Windows. Σε πολλούς υπολογιστές δεν λέει τίποτα ή μένει πάντα ίδιο."""
    command = "Get-CimInstance Win32_PerfFormattedData_Counters_ThermalZoneInformation | Select-Object Name,HighPrecisionTemperature | ConvertTo-Json -Compress"
    try:
        text = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True, text=True, timeout=30, creationflags=HIDE).stdout
        data = json.loads(text or "[]")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []
    data = data if isinstance(data, list) else [data]
    return [(T("Μητρική: ") + str(d["Name"]).split(".")[-1], round(d["HighPrecisionTemperature"] / 10 - 273.15), 90) for d in data if 2730 < (d.get("HighPrecisionTemperature") or 0) < 4000]


def heat(task, args):
    rows, hot = [], []
    for read, text in ((disk_heat, T("Ρωτάω τους δίσκους")), (_nvidia, T("Ρωτάω την κάρτα γραφικών")), (_zones, T("Ρωτάω τη μητρική"))):
        task.step(text)
        for name, value, limit in read():
            if value >= limit:
                hot.append(len(rows))
            rows.append([name, f"{value} °C", T("Ζεστό") if value >= limit else T("Εντάξει")])
    return {"facts": [[T("Μετρήσεις"), str(len(rows))]], "notes": [
        T("Τα Windows δεν δίνουν τη θερμοκρασία κάθε πυρήνα του επεξεργαστή. Αυτή θέλει ειδικό οδηγό, που δεν βάζω στον υπολογιστή σου."),
        T("Οι δίσκοι NVMe λένε τη θερμοκρασία τους. Οι πιο παλιοί, SATA και USB, συνήθως όχι."),
        *([T("Κάτι είναι ζεστό. Καθάρισε τη σκόνη από τις εισόδους αέρα και δες ότι γυρίζουν οι ανεμιστήρες.")] if hot else [])],
        "tables": [{"heads": [T("Τι"), T("Θερμοκρασία"), T("Κατάσταση")], "rows": rows, "warn": hot}] if rows else []}

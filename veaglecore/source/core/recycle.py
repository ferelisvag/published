"""Κάδος Ανακύκλωσης. Ποτέ οριστική διαγραφή: αν ο Κάδος δεν είναι σίγουρος, δεν πειράζουμε τίποτα."""
import ctypes
import os
import shutil
import winreg
from ctypes import wintypes

from send2trash import send2trash

from .lang import T

DRIVE_FIXED = 3
_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\BitBucket\Volume"


class _Info(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("size", ctypes.c_int64), ("items", ctypes.c_int64)]


def _root(path):
    return os.path.splitdrive(os.path.abspath(path))[0] + "\\"


def _query(root):
    info = _Info(cbSize=ctypes.sizeof(_Info))
    if ctypes.windll.shell32.SHQueryRecycleBinW(root, ctypes.byref(info)) != 0:
        return None
    return info.size, info.items


def _volume_settings(root):
    buf = ctypes.create_unicode_buffer(60)
    if not ctypes.windll.kernel32.GetVolumeNameForVolumeMountPointW(root, buf, 60):
        return {}
    guid = buf.value[buf.value.find("{"):buf.value.find("}") + 1]
    values = {}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _KEY + "\\" + guid) as key:
            for name in ("NukeOnDelete", "MaxCapacity"):
                try:
                    values[name] = winreg.QueryValueEx(key, name)[0]
                except OSError:
                    pass
    except OSError:
        pass
    return values


def problem(folder, total_bytes):
    """Γιατί ΔΕΝ μπορεί να χρησιμοποιηθεί ο Κάδος εδώ, ή None αν όλα είναι καλά."""
    root = _root(folder)
    if ctypes.windll.kernel32.GetDriveTypeW(root) != DRIVE_FIXED:
        return T("Αυτός ο φάκελος είναι σε στικάκι ή δίκτυο, όπου δεν υπάρχει Κάδος Ανακύκλωσης.")
    settings = _volume_settings(root)
    if settings.get("NukeOnDelete"):
        return T("Ο Κάδος είναι απενεργοποιημένος σε αυτόν τον δίσκο, άρα τα αρχεία θα χάνονταν οριστικά.")
    used = _query(root)
    if used is None:
        return T("Δεν μπόρεσα να διαβάσω τον Κάδο σε αυτόν τον δίσκο.")
    capacity = settings.get("MaxCapacity")
    capacity = capacity * 1024 * 1024 if capacity else shutil.disk_usage(root).total * 0.05
    if used[0] + total_bytes > capacity:
        return (T("Τα αρχεία δεν χωράνε στον Κάδο αυτού του δίσκου. Όταν γεμίζει, τα Windows σβήνουν "
                "οριστικά τα παλιότερα."))
    return None


def recycle(path):
    """Στέλνει ένα αρχείο στον Κάδο και επιβεβαιώνει ότι όντως μπήκε εκεί."""
    root = _root(path)
    before = _query(root)
    send2trash(os.path.abspath(path))
    after = _query(root)
    if os.path.exists(path):
        raise RuntimeError(T("το αρχείο δεν μετακινήθηκε στον Κάδο"))
    return bool(before and after and after[1] > before[1])

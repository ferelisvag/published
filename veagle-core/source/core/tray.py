"""Το εικονίδιο δίπλα στο ρολόι (tray/NexusTray.cs) και ο προαιρετικός βοηθός παρασκηνίου."""
import ctypes
import datetime
import filecmp
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import winreg
from ctypes import wintypes

from . import backup, history
from .lang import T

RUN_KEY, RUN_NAME = r"Software\Microsoft\Windows\CurrentVersion\Run", "VeagleNexusHelper"
CHECKS = ("disk", "downloads", "backup")
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
for _f in ("OpenMutexW", "OpenEventW", "OpenProcess"):
    getattr(k32, _f).restype = wintypes.HANDLE
k32.CloseHandle.argtypes = k32.SetEvent.argtypes = [wintypes.HANDLE]
k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]


def _name(what):
    value = 2166136261
    # bytes.lower(): μόνο τα λατινικά, όπως ακριβώς και στο NexusTray.cs (το ελληνικό τελικό «ς» θα διέφερε)
    for b in history.DATA.encode().lower():
        value = (value ^ b) * 16777619 & 0xFFFFFFFF
    return f"Local\\VeagleNexus{what}{value:08x}"


def _read(file):
    try:
        with open(os.path.join(history.DATA, file), encoding="utf-8") as fp:
            return dict(line.rstrip("\n").split("=", 1) for line in fp if "=" in line)
    except OSError:
        return {}


def _write(file, values):
    os.makedirs(history.DATA, exist_ok=True)
    path = os.path.join(history.DATA, file)
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as fp:
        fp.writelines(f"{k}={str(v).replace(chr(10), ' ')}\n" for k, v in values.items())
    for _ in range(20):
        try:
            return os.replace(path + ".tmp", path)
        except PermissionError:  # το διαβάζει εκείνη τη στιγμή το εικονίδιο
            time.sleep(0.05)
    raise PermissionError(path)


def _signal(what):
    handle = k32.OpenEventW(2, False, _name(what))
    if handle:
        k32.SetEvent(handle)
        k32.CloseHandle(handle)
    return bool(handle)


def visible():
    """Υπάρχει εικονίδιο τώρα, από αυτό το Veagle Core ή από τον βοηθό;"""
    handle = k32.OpenMutexW(0x100000, False, _name("Tray"))
    if handle:
        k32.CloseHandle(handle)
    return bool(handle)


def _wait(state, seconds=5):
    end = time.time() + seconds
    while visible() != state and time.time() < end:
        time.sleep(0.05)
    return visible() == state


# ---------------------------------------------------------------- ποιο Veagle Core είναι ανοιχτό
def alive(pid):
    handle = k32.OpenProcess(0x1000, False, pid)
    if not handle:
        return False
    code = wintypes.DWORD()
    k32.GetExitCodeProcess(handle, ctypes.byref(code))
    k32.CloseHandle(handle)
    return code.value == 259


def _ask(url, name):
    request = urllib.request.Request(url + "api/" + name, b"{}")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=3) as answer:
        return json.load(answer)


def other_nexus(version):
    """Η διεύθυνση ενός Veagle Core που τρέχει ήδη, ή None. Παλιότερη έκδοση κλείνει, εκτός αν έχει δουλειά."""
    session = _read("session.txt")
    try:
        pid, url = int(session["pid"]), session["url"]
        if not alive(pid):
            return None
        if _ask(url, "start")["version"] == version:
            return url
        try:
            _ask(url, "quit")
        except urllib.error.HTTPError:
            return url
        for _ in range(100):
            if not alive(pid):
                return None
            time.sleep(0.1)
        return url
    except (KeyError, ValueError, OSError):
        return None


class Icon:
    """Το εικονίδιο όσο είναι ανοιχτό αυτό το Veagle Core."""

    def __init__(self, root):
        # στον κώδικα το χτίζει το build.py μέσα στο build/
        self.exe = next((p for p in (os.path.join(root, "tray", "NexusTray.exe"), os.path.join(root, "build", "tray", "NexusTray.exe"))
                         if os.path.isfile(p)), None)
        self.process, self.url = None, None

    def start(self, url):
        self.url = url
        self._session()
        if getattr(sys, "frozen", False):
            settings = _read("agent.txt")
            settings["exe"] = sys.executable
            _write("agent.txt", settings)
        try:
            self._refresh_helper()
            self._child()
        except OSError as error:
            history.log(T(t"Το εικονίδιο δεν ξεκίνησε: {error!r}"))

    def _session(self, **more):
        _write("session.txt", {"pid": os.getpid(), "url": self.url, **more})

    def _child(self):
        if self.exe and not visible():
            self.process = _launch([self.exe, "--nexus", str(os.getpid())])

    def say(self, text):
        self._session(note=text)
        return _signal("Note")

    def stop(self):
        try:
            os.remove(os.path.join(history.DATA, "session.txt"))
        except OSError:
            pass
        if self.process and self.process.poll() is None:
            _signal("Stop")
            try:
                self.process.wait(5)
            except subprocess.TimeoutExpired:
                self.process.kill()

    # ------------------------------------------------------------ βοηθός
    def _installed(self):
        return os.path.join(history.DATA, "agent", "NexusTray.exe")

    def _refresh_helper(self):
        """Μετά από νέα έκδοση του Veagle Core ανανεώνεται και ο βοηθός, αν τον έχει ανοίξει ο χρήστης."""
        target = self._installed()
        if self.exe and _read("agent.txt").get("on") == "1" and not (os.path.isfile(target) and filecmp.cmp(self.exe, target, False)):
            was = visible()
            self._install()
            if was:
                self._background()

    def _install(self):
        _signal("Stop")
        _wait(False)
        os.makedirs(os.path.dirname(self._installed()), exist_ok=True)
        for _ in range(40):
            try:
                return shutil.copyfile(self.exe, self._installed())
            except PermissionError:  # τα Windows αργούν λίγο να αφήσουν το αρχείο μετά το κλείσιμο
                time.sleep(0.1)
        raise ValueError(T("Ο βοηθός δεν μπόρεσε να εγκατασταθεί. Ίσως τον εμποδίζει το antivirus."))

    def _background(self):
        _launch([self._installed(), "--background"])
        if not _wait(True):
            raise ValueError(T("Ο βοηθός δεν ξεκίνησε. Ίσως τον εμποδίζει το antivirus."))

    def settings(self):
        s = _read("agent.txt")
        return {"on": s.get("on") == "1", "running": s.get("on") == "1" and visible() and not (self.process and self.process.poll() is None),
                "auto": s.get("on") == "1" and _autostart() is not None, "possible": bool(self.exe), "usage": usage(),
                **{k: s.get(k, "1") == "1" for k in CHECKS}}

    def configure(self, on, auto, checks):
        if not self.exe:
            raise ValueError(T("Ο βοηθός υπάρχει μόνο στο κανονικό πρόγραμμα"))
        s = _read("agent.txt")
        s.update({"on": int(on), **{k: int(checks[k]) for k in CHECKS}, "backup_last": last_backup()})
        _write("agent.txt", s)
        _signal("Stop")
        _wait(False)
        if on:
            self._install()
            _set_autostart(f'"{self._installed()}" --background' if auto else None)
            self._background()
        else:
            _set_autostart(None)
            self._child()
        history.log(T("Βοηθός στην μπάρα: ") + (T("ανοιχτός") + (T(", ξεκινά με τα Windows") if auto else "") if on else T("κλειστός")))


def _launch(args):
    frozen = getattr(sys, "_MEIPASS", None)
    if frozen:
        k32.SetDllDirectoryW(None)
    try:
        # Καθαρό περιβάλλον, ώστε ό,τι ανοίξει αργότερα το εικονίδιο να μη νομίζει ότι είναι μέσα στο Veagle Core.
        env = {k: v for k, v in os.environ.items() if not k.startswith(("_PYI", "_MEI"))}
        return subprocess.Popen(args, env=env, cwd=os.environ.get("SystemRoot"), close_fds=True)
    finally:
        if frozen:
            k32.SetDllDirectoryW(frozen)


def last_backup():
    """Η παλιότερη από τις τελευταίες ενημερώσεις, για την υπενθύμιση."""
    return min((s["last"] for s in backup.load() if s["last"]), default="")


def backup_changed():
    s = _read("agent.txt")
    if s.get("on") == "1":
        s["backup_last"] = last_backup()
        _write("agent.txt", s)


def _autostart():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return winreg.QueryValueEx(key, RUN_NAME)[0]
    except OSError:
        return None


def _set_autostart(command):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if command:
            winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, RUN_NAME)
            except FileNotFoundError:
                pass


def usage():
    """Μετρήσεις του βοηθού τις τελευταίες 24 ώρες: μνήμη και δευτερόλεπτα επεξεργαστή."""
    rows, since = [], datetime.datetime.now() - datetime.timedelta(hours=24)
    try:
        with open(os.path.join(history.DATA, "agent-usage.csv"), encoding="utf-8-sig") as fp:
            for line in fp:
                when, pid, private, _, cpu, cores = line.strip().split(",")
                if datetime.datetime.fromisoformat(when) >= since:
                    rows.append((datetime.datetime.fromisoformat(when), pid, float(private), float(cpu), int(cores)))
    except (OSError, ValueError):
        pass
    if not rows:
        return None
    cpu, seconds, before = 0.0, 0.0, {}
    for when, pid, _, total, _ in rows:
        if pid in before:
            cpu += max(0, total - before[pid][1])
            seconds += (when - before[pid][0]).total_seconds()
        before[pid] = (when, total)
    return {"now": round(rows[-1][2]), "max": round(max(r[2] for r in rows)), "cpu": round(cpu, 1), "hours": round(seconds / 3600, 1),
            "percent": round(100 * cpu / seconds / rows[-1][4], 3) if seconds else None}

"""Τα Veagle PC Pulse, Toolkit και PC Check, που ταξιδεύουν μέσα στο Veagle Core. Κανένα δεν ξεκινά μόνο του."""
import ctypes
import glob
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from ctypes import wintypes

from . import history
from .lang import T, current

NO_WINDOW = 0x08000000
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateJobObjectW.restype = wintypes.HANDLE
k32.CreateFileW.restype = wintypes.HANDLE
k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
k32.CloseHandle.argtypes = [wintypes.HANDLE]
k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
k32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]


class _Basic(ctypes.Structure):
    _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("LimitFlags", wintypes.DWORD), ("c", ctypes.c_size_t),
                ("d", ctypes.c_size_t), ("e", wintypes.DWORD), ("f", ctypes.c_size_t), ("g", wintypes.DWORD), ("h", wintypes.DWORD)]


class _Extended(ctypes.Structure):
    _fields_ = [("basic", _Basic), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]


def _new_job():
    """Ομάδα διεργασιών: αν κλείσει το Veagle Core, με όποιον τρόπο, κλείνουν κι αυτές."""
    job = k32.CreateJobObjectW(None, None)
    info = _Extended()
    info.basic.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE
    if not job or not k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
        raise ctypes.WinError(ctypes.get_last_error())
    return job


def find_pwsh():
    """Το PowerShell 7, μόνο από τα γνωστά σημεία εγκατάστασης."""
    local = os.environ.get("LOCALAPPDATA", "")
    for path in (os.path.join(os.environ.get("ProgramW6432") or os.environ.get("ProgramFiles", ""), "PowerShell", "7", "pwsh.exe"),
                 os.path.join(local, "Microsoft", "WindowsApps", "pwsh.exe")):
        if os.path.lexists(path):
            return path
    return None


class Local:
    """Πρόγραμμα με δική του σελίδα στο 127.0.0.1 (Eye, Toolkit)."""
    title = ""
    fixed_language = False  # True: για άλλη γλώσσα πρέπει να ξεκινήσει από την αρχή

    def __init__(self, root):
        self.root, self.process, self.job, self.url = root, None, None, None
        self.language = None  # σε ποια γλώσσα ξεκίνησε
        self.lock = threading.Lock()

    def running(self):
        return bool(self.process and self.process.poll() is None)

    def open(self, where=""):
        with self.lock:
            if not self.running() or self.fixed_language and self.language != current():
                self.stop()
                self.language = current()
                self._start()
                history.log(T(t"Άνοιξε το {self.title}"))
        webbrowser.open(self.address() + where)

    def address(self):
        return self.url

    def _spawn(self, args, **extra):
        self.job = _new_job()
        frozen = getattr(sys, "_MEIPASS", None)
        if frozen:  # τα προγράμματα που ανοίγουμε δεν πρέπει να ψάχνουν DLL στον φάκελο του .exe
            k32.SetDllDirectoryW(None)
        try:
            self.process = subprocess.Popen(args, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, **extra)
        finally:
            if frozen:
                k32.SetDllDirectoryW(frozen)
        if not k32.AssignProcessToJobObject(self.job, int(self.process._handle)):
            error = ctypes.WinError(ctypes.get_last_error())
            self.process.kill()
            raise error

    def stop(self):
        if self.job:
            k32.TerminateJobObject(self.job, 0)
            k32.CloseHandle(self.job)
        if self.process:
            try:
                self.process.wait(5)
            except subprocess.TimeoutExpired:
                pass
        self.process = self.job = self.url = None


class Eye(Local):
    title = "Veagle PC Pulse"

    def address(self):
        return f"{self.url}&lang={current()}"

    def _start(self):
        token = secrets.token_urlsafe(18)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        me = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, os.path.join(os.path.dirname(self.root), "app.py")]
        self._spawn([*me, "--run-eye", str(port)], env=dict(os.environ, NEXUS_EYE_TOKEN=token),
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        address = f"http://127.0.0.1:{port}/{token}"
        for _ in range(150):
            if not self.running():
                break
            try:
                with urllib.request.urlopen(address + "/api/info", timeout=2) as answer:
                    if json.load(answer)["name"] in ("Veagle PC Pulse", "Veagle Eye"):  # το δεύτερο είναι το όνομα ως τις 27/12/2026
                        self.url = f"http://127.0.0.1:{port}/?t={token}"
                        return
            except (OSError, ValueError, KeyError):
                time.sleep(0.2)
        self.stop()
        raise ValueError(T("Το Veagle PC Pulse δεν ξεκίνησε. Δοκίμασε ξανά."))


def run_eye(root, port):
    """Τρέχει μέσα στη δεύτερη διεργασία του ίδιου .exe, χωρίς αλλαγές στον κώδικα του Eye."""
    import importlib.util
    from pathlib import Path
    token = os.environ.pop("NEXUS_EYE_TOKEN")
    spec = importlib.util.spec_from_file_location("veagle_eye", os.path.join(root, "eye", "veagle_eye.py"))
    eye = importlib.util.module_from_spec(spec)
    sys.modules["veagle_eye"] = eye
    spec.loader.exec_module(eye)
    eye.STATIC = Path(root, "eye", "static")
    eye.secrets.token_urlsafe = lambda n=None: token
    sys.argv = ["veagle_eye", "--port", str(int(port)), "--no-browser", "--no-tray"]
    return eye.main()


class Toolkit(Local):
    title = "Veagle Toolkit"
    fixed_language = True

    def _start(self):
        pwsh = find_pwsh()
        if not pwsh:
            raise ValueError(T("Λείπει το PowerShell 7"))
        self._spawn([pwsh, "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                     os.path.join(self.root, "toolkit", *(["en"] if self.language == "en" else []), "veagle.ps1"), "-NoBrowser"],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        ready, stream = threading.Event(), self.process.stdout

        def read():  # διαβάζει μέχρι το τέλος, αλλιώς το πρόγραμμα θα κολλούσε όταν γεμίσει ο σωλήνας
            for line in stream:
                match = re.search(rb"http://127\.0\.0\.1:\d+/[0-9a-f]{32}/", line)
                if match and not ready.is_set():
                    self.url = match.group().decode()
                    ready.set()
            ready.set()
        threading.Thread(target=read, daemon=True).start()
        ready.wait(45)
        if not self.url:
            self.stop()
            raise ValueError(T("Το Veagle Toolkit δεν ξεκίνησε. Δοκίμασε ξανά."))


class _Shell(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND), ("lpVerb", wintypes.LPCWSTR),
                ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR), ("lpDirectory", wintypes.LPCWSTR),
                ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE), ("lpIDList", ctypes.c_void_p),
                ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY), ("dwHotKey", wintypes.DWORD),
                ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]


def run_as_admin(exe, parameters, folder):
    """Ζητά άδεια από τα Windows. Επιστρέφει None αν ο χρήστης πει όχι."""
    ctypes.windll.ole32.CoInitializeEx(None, 2)
    try:
        info = _Shell(cbSize=ctypes.sizeof(_Shell), fMask=0x40 | 0x100, lpVerb="runas", lpFile=exe,
                      lpParameters=parameters, lpDirectory=folder, nShow=1)
        shell = ctypes.WinDLL("shell32", use_last_error=True)
        if shell.ShellExecuteExW(ctypes.byref(info)):
            return info.hProcess
        if ctypes.get_last_error() == 1223:
            return None
        raise ctypes.WinError(ctypes.get_last_error())
    finally:
        ctypes.windll.ole32.CoUninitialize()


def _read(path):
    with open(path, "rb") as fp:
        return fp.read()


def report_page(content, language):
    """Η αναφορά ανοίγει στη γλώσσα του Veagle Core. Αν έχεις πατήσει το κουμπί γλώσσας μέσα της, ισχύει αυτό."""
    old = b"(/^el\\b/i.test(navigator.language || ''))"
    if content.count(old) != 1:
        raise ValueError("report language")
    return content.replace(old, b"(true)" if language == "el" else b"(false)")


class PcCheck:
    """Οι αναφορές μένουν στον φάκελο δεδομένων του Veagle Core, για να συγκρίνονται μεταξύ τους."""

    def __init__(self, root):
        self.source = os.path.join(root, "pc_check", "app")
        self.home = os.path.join(history.DATA, "PC-Check")
        self.state, self.message, self.entry_id = "idle", "", None
        self.lock = threading.Lock()

    def running(self):
        return self.state in ("asking", "running")

    def reports(self):
        return sorted(glob.glob(os.path.join(glob.escape(self.home), "Reports", "*", "report.html")))

    def last(self):
        found = self.reports()
        if not found:
            return None
        stamp = os.path.basename(os.path.dirname(found[-1]))
        match = re.fullmatch(r"(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)\d\d", stamp)
        return "{2}/{1}/{0}, {3}:{4}".format(*match.groups()) if match else stamp

    def open_last(self):
        found = self.reports()
        if not found:
            raise ValueError(T("Δεν υπάρχει ακόμα αναφορά"))
        os.startfile(found[-1])

    def start(self, quick):
        with self.lock:
            if self.running():
                raise ValueError(T("Ο έλεγχος τρέχει ήδη"))
            self.state, self.message = "asking", ""
        threading.Thread(target=self._run, args=(quick,), daemon=True).start()

    def _install(self):
        """Αντιγράφει τα αρχεία και τα κλειδώνει: όσο τρέχουν ως διαχειριστής, κανείς δεν μπορεί να τα αλλάξει."""
        target, locks = os.path.join(self.home, "app"), []
        os.makedirs(target, exist_ok=True)
        try:
            for name in ("collector.ps1", "template.html"):
                content, copy = _read(os.path.join(self.source, name)), os.path.join(target, name)
                if name == "template.html":
                    content = report_page(content, current())
                if not os.path.exists(copy) or _read(copy) != content:
                    with open(copy, "wb") as fp:
                        fp.write(content)
                handle = k32.CreateFileW(copy, 0x80000000, 1, None, 3, 0, None)  # οι άλλοι μόνο διαβάζουν
                if handle in (None, ctypes.c_void_p(-1).value):
                    raise ctypes.WinError(ctypes.get_last_error())
                locks.append(handle)
                if _read(copy) != content:
                    raise RuntimeError(T("τα αρχεία του ελέγχου άλλαξαν"))
            return os.path.join(target, "collector.ps1"), locks
        except Exception:
            self._unlock(locks)
            raise

    @staticmethod
    def _unlock(locks):
        for handle in locks:
            k32.CloseHandle(handle)

    def _run(self, quick):
        locks = []
        try:
            before = set(self.reports())
            script, locks = self._install()
            shell = os.path.join(os.environ["SystemRoot"], "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
            handle = run_as_admin(shell, f'-NoProfile -ExecutionPolicy Bypass -File "{script}" -NoOpen' + (" -Quick" if quick else ""),
                                  os.path.join(os.environ["SystemRoot"], "System32"))
            if not handle:
                self.state, self.message = "stopped", T("Δεν δόθηκε άδεια, οπότε ο έλεγχος δεν ξεκίνησε.")
                return
            self.state = "running"
            entry = history.new("pc_check", T("Έλεγχος υγείας (γρήγορος)") if quick else T("Έλεγχος υγείας"), self.home)
            self.entry_id = entry["id"]
            k32.WaitForSingleObject(handle, 0xFFFFFFFF)
            k32.CloseHandle(handle)
            fresh = sorted(set(self.reports()) - before)
            entry["result"] = T("Η αναφορά αποθηκεύτηκε") if fresh else T("Σταμάτησε πριν τελειώσει")
            if fresh:
                entry["folder"] = os.path.dirname(fresh[-1])
            history.save(entry)
            history.log(f"{entry['title']}: {entry['result']}")
            if fresh:
                self.state, self.message = "done", T("Ο έλεγχος τελείωσε. Η αναφορά άνοιξε στον browser σου.")
                os.startfile(fresh[-1])
            else:
                self.state, self.message = "stopped", T("Ο έλεγχος σταμάτησε πριν τελειώσει και δεν έβγαλε αναφορά.")
        except Exception as error:
            history.log(T(t"Έλεγχος υγείας, σφάλμα: {error!r}"))
            self.state, self.message = "stopped", T("Ο έλεγχος δεν ολοκληρώθηκε. Λεπτομέρειες στο αρχείο καταγραφής.")
        finally:
            self._unlock(locks)


def meters():
    import psutil
    disk = psutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\")
    return {"cpu": round(psutil.cpu_percent(interval=0.3)), "ram": round(psutil.virtual_memory().percent), "disk": round(disk.percent),
            "free": round(disk.free / 2 ** 30)}

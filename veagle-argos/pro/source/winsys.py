"""Windows: εικονίδιο δίπλα στο ρολόι, ειδοποιήσεις, ήχος, εκκίνηση μαζί με τα Windows. Μόνο ctypes."""
from __future__ import annotations

from lang import T
import ctypes
import os
import sys
import threading
from ctypes import wintypes as w

from base import APP_NAME

WIN = sys.platform == "win32"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "VeagleArgosPro"

if WIN:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    LRESULT = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

    class WNDCLASS(ctypes.Structure):
        _fields_ = [("style", w.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                    ("cbWndExtra", ctypes.c_int), ("hInstance", w.HINSTANCE), ("hIcon", w.HICON),
                    ("hCursor", w.HANDLE), ("hbrBackground", w.HBRUSH), ("lpszMenuName", w.LPCWSTR),
                    ("lpszClassName", w.LPCWSTR)]

    class NOTIFYICONDATA(ctypes.Structure):
        _fields_ = [("cbSize", w.DWORD), ("hWnd", w.HWND), ("uID", w.UINT), ("uFlags", w.UINT),
                    ("uCallbackMessage", w.UINT), ("hIcon", w.HICON), ("szTip", w.WCHAR * 128),
                    ("dwState", w.DWORD), ("dwStateMask", w.DWORD), ("szInfo", w.WCHAR * 256),
                    ("uVersion", w.UINT), ("szInfoTitle", w.WCHAR * 64), ("dwInfoFlags", w.DWORD),
                    ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", w.HICON)]

    user32.DefWindowProcW.restype = LRESULT
    user32.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    user32.CreateWindowExW.restype = w.HWND
    user32.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + [
        w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
    user32.LoadImageW.restype = w.HANDLE
    user32.LoadImageW.argtypes = [w.HINSTANCE, w.LPCWSTR, w.UINT, ctypes.c_int, ctypes.c_int, w.UINT]
    user32.CreatePopupMenu.restype = w.HMENU
    user32.AppendMenuW.argtypes = [w.HMENU, w.UINT, ctypes.c_size_t, w.LPCWSTR]
    user32.TrackPopupMenu.argtypes = [w.HMENU, w.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.LPVOID]
    user32.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    user32.SetForegroundWindow.argtypes = [w.HWND]
    user32.DestroyMenu.argtypes = [w.HMENU]
    user32.DestroyWindow.argtypes = [w.HWND]
    user32.GetMessageW.argtypes = [ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT]
    shell32.Shell_NotifyIconW.argtypes = [w.DWORD, ctypes.POINTER(NOTIFYICONDATA)]
    kernel32.GetModuleHandleW.restype = w.HMODULE
    kernel32.GetModuleHandleW.argtypes = [w.LPCWSTR]


class Tray:
    """on(cmd): καλείται από άλλο νήμα με 'show', 'motion', 'quit' ή 'balloon'."""
    CB, QUIT = 0x8001, 0x8002
    CLASS = "VeagleArgosProTray"

    def __init__(self, icon_path, on):
        self.on = on
        self.icon_path = icon_path
        self.hwnd = None
        self.lock = threading.Lock()
        self.ready = threading.Event()
        self.ok = False
        if WIN:
            threading.Thread(target=self._loop, daemon=True).start()
            self.ready.wait(3)

    def _data(self, flags):
        d = NOTIFYICONDATA()
        d.cbSize = ctypes.sizeof(d)
        d.hWnd, d.uID, d.uFlags = self.hwnd, 1, flags
        d.uCallbackMessage, d.hIcon, d.szTip = self.CB, self.hicon, APP_NAME
        return d

    def _loop(self):
        try:
            inst = kernel32.GetModuleHandleW(None)
            self._proc = WNDPROC(self._wnd)          # κράτα αναφορά, αλλιώς το μαζεύει ο GC
            wc = WNDCLASS(lpfnWndProc=self._proc, hInstance=inst, lpszClassName=self.CLASS)
            user32.RegisterClassW(ctypes.byref(wc))
            self.hwnd = user32.CreateWindowExW(0, self.CLASS, APP_NAME, 0, 0, 0, 0, 0, None, None, inst, None)
            self.hicon = user32.LoadImageW(None, self.icon_path, 1, 0, 0, 0x10 | 0x40)
            self.taskbar = user32.RegisterWindowMessageW("TaskbarCreated")
            self.ok = bool(shell32.Shell_NotifyIconW(0, ctypes.byref(self._data(7))))
        finally:
            self.ready.set()
        msg = w.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.DispatchMessageW(ctypes.byref(msg))

    def _wnd(self, h, m, wp, lp):
        if m == self.CB:
            if lp in (0x0202, 0x0203):
                self.on("show")
            elif lp == 0x0405:
                self.on("balloon")
            elif lp == 0x0205:
                self._menu()
            return 0
        if m == self.QUIT:
            shell32.Shell_NotifyIconW(2, ctypes.byref(self._data(0)))
            user32.DestroyWindow(h)
            user32.PostQuitMessage(0)
            return 0
        if m == getattr(self, "taskbar", None):       # ξαναξεκίνησε η Εξερεύνηση
            shell32.Shell_NotifyIconW(0, ctypes.byref(self._data(7)))
        return user32.DefWindowProcW(h, m, wp, lp)

    def _menu(self):
        menu = user32.CreatePopupMenu()
        cmds = {1: ("show", T("Άνοιγμα")), 2: ("motion", T("Παύση / συνέχεια κίνησης")), 3: ("quit", T("Έξοδος"))}
        for i, (_c, label) in cmds.items():
            user32.AppendMenuW(menu, 0, i, label)
        pt = w.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(self.hwnd)
        r = user32.TrackPopupMenu(menu, 0x0100 | 0x0002, pt.x, pt.y, 0, self.hwnd, None)
        user32.DestroyMenu(menu)
        if r in cmds:
            self.on(cmds[r][0])

    def notify(self, title, text) -> bool:
        if not self.ok:
            return False
        with self.lock:
            d = self._data(0x10)
            d.szInfoTitle, d.szInfo, d.dwInfoFlags = title[:63], text[:255], 0x10     # χωρίς δικό του ήχο
            return bool(shell32.Shell_NotifyIconW(1, ctypes.byref(d)))

    def close(self):
        if self.hwnd:
            user32.PostMessageW(self.hwnd, self.QUIT, 0, 0)
            self.hwnd = None
            self.ok = False


def play_sound(path=""):
    if not WIN:
        return
    import winsound
    try:
        if path and os.path.isfile(path):
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        else:
            winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS | winsound.SND_ASYNC)
    except RuntimeError:
        pass


def autostart_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return f'"{pyw}" "{os.path.join(os.path.dirname(os.path.abspath(__file__)), "argos_pro.py")}"'


def set_autostart(on: bool) -> str | None:
    if not WIN:
        return T("Μόνο σε Windows")
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if on:
                winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, autostart_command())
            else:
                try:
                    winreg.DeleteValue(k, RUN_NAME)
                except FileNotFoundError:
                    pass
        return None
    except OSError as e:
        return str(e)


def keep_awake(on: bool):
    """Καλείται πάντα από το ίδιο νήμα (UI). Η οθόνη μπορεί να σβήνει, ο υπολογιστής όχι."""
    if WIN:
        kernel32.SetThreadExecutionState(ctypes.c_uint(0x80000000 | (0x00000001 if on else 0)))


_mutex = None


def first_instance(folder: str) -> bool:
    """False αν τρέχει ήδη από τον ίδιο φάκελο (και τότε φέρνει μπροστά εκείνο)."""
    global _mutex
    if not WIN:
        return True
    import hashlib
    tag = hashlib.sha1(os.path.normcase(os.path.realpath(folder)).encode()).hexdigest()[:12]
    kernel32.CreateMutexW.restype = w.HANDLE
    kernel32.CreateMutexW.argtypes = [w.LPVOID, w.BOOL, w.LPCWSTR]
    Tray.CLASS = "VeagleArgosPro_" + tag
    _mutex = kernel32.CreateMutexW(None, False, "Local\\VeagleArgosPro_" + tag)
    if ctypes.get_last_error() != 183:          # ERROR_ALREADY_EXISTS
        return True
    user32.FindWindowW.restype = w.HWND
    user32.FindWindowW.argtypes = [w.LPCWSTR, w.LPCWSTR]
    h = user32.FindWindowW(Tray.CLASS, None)
    if h:
        user32.AllowSetForegroundWindow(w.DWORD(0xFFFFFFFF))
        user32.PostMessageW(h, Tray.CB, 0, 0x0202)
    return False

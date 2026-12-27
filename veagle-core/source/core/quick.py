"""Γρήγορες κινήσεις: ρυθμίσεις των Windows, χρονόμετρο τερματισμού, «μην κοιμάσαι»."""
import ctypes
import os
import subprocess
import threading
import time

from . import history
from .lang import T

# id: (τίτλος, εξήγηση, τι ανοίγει). Ανοίγουν μόνο, δεν αλλάζουν τίποτα.
WINDOWS = {
    "startup": ("Τι ανοίγει μαζί με τα Windows", "Κλείσε όσα δεν χρειάζεσαι, για πιο γρήγορη εκκίνηση", "ms-settings:startupapps"),
    "taskmgr": ("Διαχείριση εργασιών", "Δες τι βαραίνει τον υπολογιστή ή κλείσε κάτι που κόλλησε", "taskmgr.exe"),
    "apps": ("Απεγκατάσταση προγραμμάτων", "Βγάλε προγράμματα που δεν χρησιμοποιείς", "ms-settings:appsfeatures"),
    "storage": ("Χώρος στον δίσκο", "Δες τι πιάνει χώρο και σβήσε προσωρινά αρχεία", "ms-settings:storagesense"),
    "update": ("Ενημερώσεις των Windows", "Έλεγξε αν υπάρχουν καινούριες", "ms-settings:windowsupdate"),
    "security": ("Ασφάλεια και ιοί", "Η προστασία που έχουν ήδη τα Windows", "windowsdefender:"),
    "network": ("Internet και Wi-Fi", "Σύνδεση, δίκτυα και κατάσταση", "ms-settings:network-status"),
    "bluetooth": ("Bluetooth και συσκευές", "Σύνδεσε ακουστικά, ποντίκι ή κινητό", "ms-settings:bluetooth"),
    "printers": ("Εκτυπωτές", "Πρόσθεσε ή έλεγξε εκτυπωτή", "ms-settings:printers"),
    "sound": ("Ήχος", "Διάλεξε ηχεία, ακουστικά ή μικρόφωνο", "ms-settings:sound"),
    "display": ("Οθόνη", "Μέγεθος γραμμάτων, φωτεινότητα, δεύτερη οθόνη", "ms-settings:display"),
    "defaults": ("Με ποιο πρόγραμμα ανοίγει τι", "Για παράδειγμα, ποιος browser ανοίγει τα links", "ms-settings:defaultapps"),
    "notifications": ("Ειδοποιήσεις", "Κλείσε όσες σε ενοχλούν", "ms-settings:notifications"),
    "snip": ("Φωτογραφία της οθόνης", "Διάλεξε ένα κομμάτι της οθόνης και αντιγράφεται", "ms-screenclip:"),
}


def open_windows(name):
    if name not in WINDOWS:
        raise ValueError(T("Άγνωστη ρύθμιση"))
    target = WINDOWS[name][2]
    if target.endswith(".exe"):
        target = os.path.join(os.environ["SystemRoot"], "System32", target)
    os.startfile(target)


class Awake:
    """Όσο είναι ανοιχτό, δεν σβήνει η οθόνη και δεν κοιμάται ο υπολογιστής. Χάνεται μόλις κλείσει το Veagle Core."""

    def __init__(self):
        self._off = None

    @property
    def on(self):
        return bool(self._off)

    def set(self, on):
        if on and not self._off:
            self._off = threading.Event()
            threading.Thread(target=self._hold, args=(self._off,), daemon=True).start()
        elif not on and self._off:
            self._off.set()
            self._off = None

    @staticmethod
    def _hold(off):  # τα Windows το κρατούν ανά νήμα, γι' αυτό το ίδιο νήμα το ανοίγει και το κλείνει
        state = ctypes.windll.kernel32.SetThreadExecutionState
        state(ctypes.c_uint(0x80000000 | 0x1 | 0x2))
        off.wait()
        state(ctypes.c_uint(0x80000000))


class Shutdown:
    """Τερματισμός με χρονόμετρο. Χωρίς /f: αν κάτι δεν έχει αποθηκευτεί, τα Windows ρωτούν πρώτα."""

    def __init__(self, busy):
        self.busy, self.at, self._stop, self.message = busy, None, None, ""
        self.lock = threading.Lock()

    def left(self):
        at = self.at
        return max(0, round(at - time.time())) if at else None

    def start(self, minutes):
        if isinstance(minutes, bool) or not isinstance(minutes, int) or not 1 <= minutes <= 720:
            raise ValueError(T("Γράψε από 1 έως 720 λεπτά"))
        self.cancel()
        with self.lock:
            self.message, self.at, self._stop = "", time.time() + minutes * 60, threading.Event()
            threading.Thread(target=self._wait, args=(self._stop, self.at), daemon=True).start()
        history.log(T(t"Χρονόμετρο τερματισμού: {minutes} λεπτά"))

    def cancel(self):
        with self.lock:
            if self._stop:
                self._stop.set()
                history.log(T("Χρονόμετρο τερματισμού: ακυρώθηκε"))
            self.at = self._stop = None

    def _wait(self, stop, at):
        last = time.time()
        while not stop.wait(1):
            now = time.time()
            slept, last = now - last > 60, now
            if now < at:
                continue
            with self.lock:
                if stop.is_set():
                    return
                if slept:  # ο υπολογιστής κοιμόταν όταν έληξε: μην τον κλείσεις μόλις ξυπνήσει
                    self.at = self._stop = None
                    self.message = T("Ο υπολογιστής κοιμόταν όταν τελείωσε ο χρόνος, γι' αυτό δεν έκλεισε.")
                    return
                if self.busy():  # περίμενε να τελειώσει η εργασία που τρέχει
                    continue
                self.at = self._stop = None
                self.message = T("Ζητήθηκε τερματισμός. Αν κάτι δεν έχει αποθηκευτεί, τα Windows θα σε ρωτήσουν.")
            history.log(T("Χρονόμετρο τερματισμού: κλείνει ο υπολογιστής"))
            try:
                subprocess.run([os.path.join(os.environ["SystemRoot"], "System32", "shutdown.exe"), "/s", "/t", "0"],
                               creationflags=0x08000000, check=True)
            except (OSError, subprocess.CalledProcessError) as error:
                self.message = T("Τα Windows δεν δέχτηκαν τον τερματισμό.")
                history.log(T(t"Χρονόμετρο τερματισμού, σφάλμα: {error!r}"))
            return

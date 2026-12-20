"""Εργασίες που μετράνε ή ψάχνουν κάτι και δείχνουν αποτέλεσμα. Τρέχει μία τη φορά, με πρόοδο και ακύρωση.

Κάθε εργασία είναι μια συνάρτηση f(task, args) που επιστρέφει {"facts", "notes", "tables", …} για τη σελίδα.
"""
import os
import subprocess
import threading
import traceback

from . import history
from .jobs import Cancelled, explain
from .lang import T


class Task:
    def __init__(self, kind, function, args):
        self.kind, self.function, self.args = kind, function, args
        self.text, self.done, self.total = "", 0, 0
        self.finished, self.cancelled, self.error, self.result = False, False, None, None
        self.paths = set()
        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self.thread.start()

    def cancel(self):
        self._stop.set()

    def check(self):
        if self._stop.is_set():
            raise Cancelled

    def step(self, text, done=0, total=0):
        self.check()
        self.text, self.done, self.total = text, done, total

    def wait(self, seconds):
        if self._stop.wait(seconds):
            raise Cancelled

    def _run(self):
        try:
            self.result = self.function(self, self.args)
            for table in self.result.get("tables", []):
                self.paths.update(p for p in table.get("paths") or [] if p)
        except Cancelled:
            self.cancelled = True
        except (ValueError, RuntimeError, OSError) as error:
            self.error = explain(error) if not isinstance(error, OSError) or error.errno == 28 else T("Κάτι δεν διαβάζεται: ") + str(error.strerror or error)
        except Exception:
            history.log(T("Εσωτερικό σφάλμα: ") + traceback.format_exc())
            self.error = T("Κάτι πήγε στραβά. Λεπτομέρειες στο αρχείο καταγραφής.")
        finally:
            self.finished = True

    def state(self):
        return {"kind": self.kind, "text": self.text, "done": self.done, "total": self.total, "finished": self.finished,
                "cancelled": self.cancelled, "error": self.error, "result": self.result if self.finished else None}

    def show(self, path):
        """Ανοίγει τον Explorer, μόνο για κάτι που υπάρχει στο αποτέλεσμα."""
        if path not in self.paths or '"' in path:
            raise ValueError(T("Δεν υπάρχει στο αποτέλεσμα"))
        if os.path.isdir(path):
            os.startfile(path)
        elif os.path.isfile(path):
            subprocess.Popen(f'explorer.exe /select,"{path}"')
        else:
            raise ValueError(T("Το αρχείο δεν υπάρχει πια"))

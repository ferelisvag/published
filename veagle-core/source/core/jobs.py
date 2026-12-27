"""Εκτέλεση ενός εργαλείου στο παρασκήνιο, με πρόοδο και ακύρωση."""
import os
import threading

from . import history
from .lang import T


class Cancelled(Exception):
    pass


class Stop(Exception):
    """Δεν έχει νόημα να συνεχίσουν τα υπόλοιπα αρχεία, π.χ. αποσυνδέθηκε ο δίσκος."""


class Job:
    def __init__(self, tool, module, title, folder, plan):
        self.tool, self.module, self.title, self.folder, self.plan = tool, module, title, folder, plan
        self.total, self.index, self.current = len(plan["items"]), 0, ""
        self.done, self.skipped, self.failed, self.notes = [], list(plan["skipped"]), [], []
        self.cancelled = False
        self.finished = False
        self.error = None
        self._cancel = threading.Event()
        self.entry = history.new(tool, title, folder)

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def cancel(self):
        self._cancel.set()

    def step(self, text):
        """Για εργαλεία που φτιάχνουν ένα αποτέλεσμα από πολλά αρχεία: πρόοδος και ευκαιρία για ακύρωση."""
        if self._cancel.is_set():
            raise Cancelled
        self.current = text

    def set_undo(self, undo):
        """Γράφεται ΠΡΙΝ από τις αλλαγές, ώστε η αναίρεση να υπάρχει ακόμα κι αν κλείσει ο υπολογιστής."""
        self.entry["undo"] = undo
        history.save(self.entry)

    def note(self, text):
        if text not in self.notes:
            self.notes.append(text)
            history.log(f"{self.title}: {text}")

    def _run(self):
        history.log(T(t"{self.title}: ξεκίνησε στον φάκελο {self.folder}"))
        try:
            prepare = getattr(self.module, "prepare", None)
            if prepare:
                prepare(self.plan, self)
            for item in self.plan["items"]:
                if self._cancel.is_set():
                    self.cancelled = True
                    break
                self.current = item["name"]
                try:
                    for path, stamp in [(item["src"], item["stamp"]), *item.get("more", [])]:
                        stat = os.stat(path)
                        if (stat.st_size, stat.st_mtime_ns) != tuple(stamp):
                            raise RuntimeError(T("το αρχείο άλλαξε μετά την προεπισκόπηση"))
                    message = self.module.run(item, self.plan, self)
                    self.done.append({"name": item["name"], "why": message})
                    if not self.plan.get("quiet"):
                        history.log(f"  OK  {item['name']}: {message}")
                except Cancelled:
                    self.cancelled = True
                    break
                except Stop:
                    raise
                except Exception as error:
                    self.failed.append({"name": item["name"], "why": explain(error)})
                    history.log(T(t"  ΣΦΑΛΜΑ  {item['name']}: {error!r}"))
                self.index += 1
            finish = getattr(self.module, "finish", None)
            if finish and not self.cancelled:
                finish(self.plan, self)
        except Exception as error:
            self.error = explain(error)
            history.log(T(t"  ΣΦΑΛΜΑ: {error!r}"))
        parts = [T(t"Έγιναν {len(self.done)}")]
        if self.skipped:
            parts.append(T(t"προσπεράστηκαν {len(self.skipped)}"))
        if self.failed:
            parts.append(T(t"απέτυχαν {len(self.failed)}"))
        if self.cancelled:
            parts.append(T("ακυρώθηκε στη μέση"))
        self.entry["result"] = self.error or ", ".join(parts)
        if not self.done:
            self.entry["undo"] = None
        try:
            history.save(self.entry)
            history.log(f"{self.title}: {self.entry['result']}")
        finally:
            self.finished = True

    def state(self):
        out = {"total": self.total, "index": self.index, "current": self.current, "finished": self.finished,
               "cancelling": self._cancel.is_set(), "cancelled": self.cancelled, "error": self.error,
               "notes": self.notes, "title": self.title, "tool": self.tool,
               "counts": {"done": len(self.done), "skipped": len(self.skipped), "failed": len(self.failed)}}
        if self.finished:
            out.update(skipped=self.skipped, failed=self.failed, undo=bool(self.entry["undo"]),
                       history_id=self.entry["id"], open=self.plan["open"], next=self.plan.get("next"))
        return out


def explain(error):
    if isinstance(error, FileExistsError):
        return T("υπάρχει ήδη αρχείο με αυτό το όνομα")
    if isinstance(error, FileNotFoundError):
        return T("το αρχείο δεν βρέθηκε")
    if isinstance(error, PermissionError):
        return T("τα Windows δεν επιτρέπουν την αλλαγή, ίσως το αρχείο είναι ανοιχτό αλλού")
    if isinstance(error, OSError) and error.errno == 28:
        return T("ο δίσκος γέμισε")
    if type(error).__name__ == "LibRawFileUnsupportedError":
        return T("δεν είναι φωτογραφία που αναγνωρίζω, ή η μηχανή είναι πολύ καινούρια")
    if type(error).__module__.startswith("rawpy"):
        return T("το αρχείο φαίνεται χαλασμένο")
    if isinstance(error, (RuntimeError, ValueError, Stop)) and str(error):
        return str(error)
    return T("το αρχείο δεν διαβάζεται")

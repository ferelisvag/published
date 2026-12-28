"""Ευρετήριο εγγραφών/στιγμιοτύπων και αυτόματος καθαρισμός.

Κανόνας ασφαλείας: σβήνεται ΜΟΝΟ αρχείο που (α) το έγραψε το ίδιο το πρόγραμμα, (β) είναι αυτόματο
(κίνηση ή συνεχές), (γ) δεν είναι κλειδωμένο και (δ) βρίσκεται μέσα στους φακέλους του προγράμματος.
"""
from __future__ import annotations

from lang import T
import json
import os
import re
import threading
import time

from base import DATA_DIR, rec_dir, snap_dir, write_json

INDEX = os.path.join(DATA_DIR, "argos_pro_library.json")
AUTO = ("motion", "continuous", "motion_snap")
KIND_LABEL = {"motion": T("Κίνηση"), "continuous": T("Συνεχής"), "manual": T("Με το χέρι"), "motion_snap": T("Φωτό κίνησης"),
              "snap": T("Στιγμιότυπο"), "unknown": T("Άλλο")}
_STAMP = re.compile(r"^(.*)_(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)")


def _norm(p):
    return os.path.normcase(os.path.realpath(p))


def inside(path, folder) -> bool:
    try:
        return os.path.commonpath([_norm(path), _norm(folder)]) == _norm(folder)
    except ValueError:                 # άλλος δίσκος
        return False


class Library:
    def __init__(self, cfg):
        self.cfg = cfg
        self.lock = threading.RLock()
        self.items: dict[str, dict] = {}          # path → {kind, cam, name, t0, t1, locked}
        try:
            with open(INDEX, encoding="utf-8") as f:
                data = json.load(f)
            self.items = {p: d for p, d in data.items() if isinstance(d, dict)}
        except FileNotFoundError:
            pass
        except Exception:
            # χαλασμένο ευρετήριο: κράτα αντίγραφο. Χωρίς εγγραφή εδώ, τίποτα δεν σβήνεται αυτόματα.
            try:
                os.replace(INDEX, INDEX + ".bad")
            except OSError:
                pass

    def _save(self):
        try:
            write_json(INDEX, self.items)
        except OSError as e:
            print("library:", e)

    def add(self, path, kind, cam, t0, t1):
        with self.lock:
            self.items[os.path.abspath(path)] = {"kind": kind, "cam": cam.get("id"), "name": cam.get("name", ""),
                                                 "t0": t0, "t1": t1, "locked": False}
            self._save()

    def set_locked(self, path, on):
        with self.lock:
            d = self.items.setdefault(path, self._guess(path))
            d["locked"] = bool(on)
            self._save()

    @staticmethod
    def _guess(path) -> dict:
        m = _STAMP.match(os.path.basename(path))
        st = os.stat(path) if os.path.exists(path) else None
        t0 = st.st_mtime if st else 0
        if m:
            try:
                t0 = time.mktime(time.strptime(m.group(2), "%Y-%m-%d_%H-%M-%S"))
            except (ValueError, OverflowError):
                pass
        return {"kind": "unknown", "cam": None, "name": (m.group(1) if m else os.path.basename(path)).replace("_", " "),
                "t0": t0, "t1": max(t0, st.st_mtime) if st else t0, "locked": False}

    def scan(self) -> list[dict]:
        """Ό,τι υπάρχει στους φακέλους, νεότερα πρώτα. Αγνοεί όσα χάθηκαν."""
        out = []
        with self.lock:
            known = dict(self.items)
        seen = set()
        for root, exts in ((rec_dir(self.cfg), (".mp4",)), (snap_dir(self.cfg), (".jpg",))):
            for d, _dirs, files in os.walk(root):
                for n in files:
                    p = os.path.abspath(os.path.join(d, n))
                    if not n.lower().endswith(exts) or p in seen:
                        continue
                    seen.add(p)
                    try:
                        size = os.path.getsize(p)
                    except OSError:
                        continue
                    out.append({**(known.get(p) or self._guess(p)), "path": p, "size": size})
        return sorted(out, key=lambda x: x["t0"], reverse=True)

    def delete(self, path) -> str | None:
        """Διαγραφή κατ' εντολή του χρήστη."""
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        except OSError as e:
            return str(e)
        with self.lock:
            self.items.pop(path, None)
            self._save()
        return None

    # ---------------------------------------------------------------- καθαρισμός
    def plan_cleanup(self, now=None, busy=()) -> list[str]:
        """Ποια αρχεία θα σβηστούν με τις τωρινές ρυθμίσεις (παλιότερα πρώτα)."""
        if not self.cfg.get("clean"):
            return []
        now = now or time.time()
        busy = {os.path.abspath(b) for b in busy}
        roots = (rec_dir(self.cfg), snap_dir(self.cfg))
        autos = []
        with self.lock:
            for p, d in self.items.items():
                if (d.get("kind") in AUTO and not d.get("locked") and p not in busy
                        and any(inside(p, r) for r in roots) and os.path.isfile(p)):
                    autos.append((d.get("t0") or 0, os.path.getsize(p), p))
        autos.sort()
        doomed = []
        days = self.cfg.get("clean_days", 0)
        if days > 0:
            limit = now - days * 86400
            doomed = [a for a in autos if a[0] < limit]
            autos = [a for a in autos if a[0] >= limit]
        gb = self.cfg.get("clean_gb", 0)
        if gb > 0:
            total = sum(a[1] for a in autos)
            while autos and total > gb * 1024 ** 3:
                a = autos.pop(0)
                total -= a[1]
                doomed.append(a)
        return [p for _t, _s, p in doomed]

    def cleanup(self, busy=()) -> int:
        n = 0
        with self.lock:
            for p in self.plan_cleanup(busy=busy):
                try:
                    os.remove(p)
                except OSError:
                    continue
                self.items.pop(p, None)
                n += 1
            # ξέχασε όσα αρχεία δεν υπάρχουν πια (μόνο αν υπάρχει ο φάκελός τους: μπορεί να βγήκε ο δίσκος)
            gone = [p for p in self.items if os.path.isdir(os.path.dirname(p)) and not os.path.exists(p)]
            for p in gone:
                del self.items[p]
            if n or gone:
                self._save()
        return n

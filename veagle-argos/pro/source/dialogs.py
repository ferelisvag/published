"""Παράθυρα: Σχετικά, κάμερες, επιλογές κάμερας, ρυθμίσεις, περιοχές κίνησης, ρυθμίσεις συσκευής."""
from __future__ import annotations

from lang import T
import json
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

import av
from PIL import Image, ImageTk

import drivers
import onvif_lite as onvif
import winsys
from base import (ACCENT, APP_NAME, APP_VERSION, BAD, BRAND, CAM_OVERRIDES, CONFIG_PATH, DIM, FG, MASK_H, MASK_W,
                  MOTION_LABEL, MYTH_URL, OK, PANEL2, PRODUCT, SCHEMA, TAGLINE, WARN, defaults, export_settings,
                  fix_camera, friendly_error, import_settings, rec_dir, save_config, snap_dir, valid, write_json)
from drivers import BRANDS
from ui import Dialog, Scroll, combo, flat_button, open_folder, open_site, open_url, run_bg, set_button_bg


ABOUT_BG = "#141414"

MYTH_TEXT = (
    T("«Ο Άργος Πανόπτης αποτελεί μία από τις πιο εμβληματικές μορφές της αρχαίας ελληνικής μυθολογίας. "
    "Γνωστός ως ο γίγαντας με τα εκατό μάτια, ο Άργος προσωποποιεί την απόλυτη εγρήγορση, την αδιάκοπη "
    "επιτήρηση και την πανταχού παρούσα γνώση. Το προσωνύμιό του, Πανόπτης (αυτός που βλέπει τα πάντα), "
    "δεν είναι απλώς περιγραφικό· είναι ο πυρήνας της μυθικής του ταυτότητας.»")
)

DISCLAIMER_TEXT = (
    T("Το Veagle Argos Pro παρέχεται «ως έχει», δωρεάν και χωρίς καμία εγγύηση λειτουργίας, διαθεσιμότητας "
    "ή καταλληλότητας για συγκεκριμένο σκοπό. Ο δημιουργός δεν ευθύνεται για οποιαδήποτε ζημία, απώλεια "
    "δεδομένων ή εικόνας, ή για γεγονότα που δεν καταγράφηκαν.\n\n"
    "Είναι εργαλείο προβολής και καταγραφής για προσωπική, οικιακή χρήση. Δεν αντικαθιστά επαγγελματικό σύστημα "
    "ασφαλείας ή συναγερμού.\n\n"
    "Ο χρήστης είναι αποκλειστικά υπεύθυνος για τη νόμιμη χρήση των καμερών και των εγγραφών, και για τον "
    "σεβασμό της ιδιωτικότητας τρίτων (ΓΚΠΔ / GDPR): όχι λήψη δημόσιων χώρων, γειτόνων ή προσώπων χωρίς "
    "ενημέρωση, και κατάλληλη ειδοποίηση όπου απαιτείται.\n\n"
    "Οι αυτόματες εγγραφές και οι ειδοποιήσεις δουλεύουν μόνο όσο τρέχει το πρόγραμμα και ο υπολογιστής είναι "
    "ανοιχτός. Η αυτόματη διαγραφή, αν την ενεργοποιήσεις, σβήνει οριστικά.\n\n"
    "Δεν στέλνονται δεδομένα στο διαδίκτυο. Οι ρυθμίσεις και οι κωδικοί των καμερών αποθηκεύονται μόνο "
    "τοπικά, στο αρχείο argos_pro_config.json δίπλα στο πρόγραμμα, σε απλό κείμενο: φύλαξε το στικάκι.\n\n"
    "Οι ρυθμίσεις συσκευών Tapo γίνονται με την ανεπίσημη βιβλιοθήκη pytapo (άδεια MIT). "
    "Τα ONVIF, TP-Link, Tapo, Hikvision και Reolink είναι εμπορικά σήματα των κατόχων τους. Το κείμενο για τον Άργο Πανόπτη "
    "παρατίθεται με αναφορά στην πηγή του (mythoi.org).")
)


class AboutDialog(Dialog):
    def __init__(self, app):
        super().__init__(app.root, T("Σχετικά με το {0}").format(APP_NAME))
        self.app = app
        self.configure(bg=ABOUT_BG)
        self.body.destroy()
        b = tk.Frame(self, bg=ABOUT_BG, padx=30, pady=22)
        b.pack(fill="both", expand=True)
        if "wordmark" in app.images:
            tk.Label(b, image=app.images["wordmark"], bg=ABOUT_BG).pack()
        tk.Label(b, text=PRODUCT, fg=FG, bg=ABOUT_BG, font=("Segoe UI Semibold", 20)).pack(pady=(10, 0))
        tk.Label(b, text=f"{TAGLINE.upper()}  ·  v{APP_VERSION} BETA", fg=DIM, bg=ABOUT_BG,
                 font=("Segoe UI", 8)).pack(pady=(0, 10))

        tabs = tk.Frame(b, bg=ABOUT_BG)
        tabs.pack(pady=(0, 10))
        self.page = tk.Frame(b, bg=ABOUT_BG, width=540, height=300)
        self.page.pack(fill="both")
        self.page.pack_propagate(False)
        self.tab_btns = {}
        for key, label in (("about", T("Το πρόγραμμα")), ("myth", T("Ο Άργος Πανόπτης")), ("terms", T("Όροι χρήσης"))):
            btn = flat_button(tabs, label, lambda k=key: self.show_tab(k))
            btn.pack(side="left", padx=3)
            self.tab_btns[key] = btn

        link = tk.Label(b, text=BRAND, fg=ACCENT, bg=ABOUT_BG, font=("Segoe UI Semibold", 11, "underline"),
                        cursor="hand2")
        link.pack(pady=(12, 0))
        link.bind("<Button-1>", open_site)
        tk.Label(b, text="built with Claude", fg="#6e7681", bg=ABOUT_BG, font=("Segoe UI", 8)).pack(pady=(4, 14))
        flat_button(b, T("Κλείσιμο"), self.destroy).pack()
        self.show_tab("about")
        self.show(app.root)

    def _text(self, text, **kw):
        opts = dict(fg=DIM, bg=ABOUT_BG, font=("Segoe UI", 10), justify="left", wraplength=530, anchor="w")
        opts.update(kw)
        lbl = tk.Label(self.page, text=text, **opts)
        lbl.pack(fill="x", pady=(0, 8))
        return lbl

    def show_tab(self, key):
        for k, b in self.tab_btns.items():
            set_button_bg(b, ACCENT if k == key else PANEL2)
        for w in self.page.winfo_children():
            w.destroy()
        app = self.app
        if key == "about":
            self._text(T("Φορητό πρόγραμμα προβολής και καταγραφής καμερών ONVIF / RTSP για το σπίτι. Χωρίς εγκατάσταση, "
                       "χωρίς cloud: όλα μένουν στο τοπικό δίκτυο."), fg=FG)
            self._text(
                T("κλικ   επιλογή κάμερας + ήχος (ξανά κλικ: αποεπιλογή)\n"
                "διπλό κλικ   μεγέθυνση σε 1×1 και πίσω\n"
                "δεξί κλικ   μενού κάμερας: κίνηση, περιοχές, θέσεις, ρυθμίσεις συσκευής\n"
                "ροδέλα   ζουμ · σύρσιμο   μετακίνηση εικόνας · δεξί κλικ με ζουμ   επαναφορά\n"
                "σύρσιμο χωρίς ζουμ   αλλαγή σειράς καμερών\n"
                "AUTO / HD / SD και ΚΙΝ   ποιότητα και ευαισθησία κίνησης ανά κάμερα\n"
                "βελάκια στο πλαίσιο   περιστροφή κάμερας (PTZ)\n"
                "Τα πλήκτρα φαίνονται και αλλάζουν στις Ρυθμίσεις → Πλήκτρα."),
                font=("Segoe UI", 9))
            row = tk.Frame(self.page, bg=ABOUT_BG)
            row.pack(anchor="w", pady=(4, 0))
            flat_button(row, T("📁  Στιγμιότυπα"), lambda: open_folder(snap_dir(app.cfg))).pack(side="left", padx=(0, 6))
            flat_button(row, T("📁  Εγγραφές"), lambda: open_folder(rec_dir(app.cfg))).pack(side="left")
        elif key == "myth":
            self._text(MYTH_TEXT, fg=FG, font=("Georgia", 11, "italic"))
            src = tk.Label(self.page, text=T("Πηγή: mythoi.org — Άργος Πανόπτης"), fg=ACCENT, bg=ABOUT_BG,
                           font=("Segoe UI", 9, "underline"), cursor="hand2", anchor="e")
            src.pack(fill="x")
            src.bind("<Button-1>", lambda e: open_url(MYTH_URL))
            self._text(T("\nΓι' αυτό το όνομα: ένα πρόγραμμα που βλέπει από πολλά μάτια μαζί, χωρίς να κοιμάται."),
                       font=("Segoe UI", 9))
        else:
            txt = tk.Text(self.page, bg=ABOUT_BG, fg=DIM, font=("Segoe UI", 9), wrap="word", relief="flat",
                          highlightthickness=0, bd=0, height=14, padx=2)
            sb = ttk.Scrollbar(self.page, orient="vertical", command=txt.yview)
            txt.configure(yscrollcommand=sb.set)
            txt.insert("1.0", DISCLAIMER_TEXT)
            txt.configure(state="disabled")
            sb.pack(side="right", fill="y")
            txt.pack(side="left", fill="both", expand=True)


class ManagerDialog(Dialog):
    def __init__(self, app):
        super().__init__(app.root, T("Κάμερες"))
        self.app = app
        b = self.body
        ttk.Label(b, text=T("Οι κάμερές μου"), font=("Segoe UI Semibold", 13)).grid(row=0, column=0, sticky="w")
        ttk.Label(b, text=T("Η σειρά εδώ είναι η σειρά στο πλέγμα (ή σύρε τα πλαίσια). Διπλό κλικ για επεξεργασία."),
                  style="Dim.TLabel").grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 10))

        self.tree = ttk.Treeview(b, columns=("name", "addr", "streams", "motion", "group", "ptz"), show="headings", height=12,
                                 selectmode="browse")
        for col, txt, w in (("name", T("Όνομα"), 160), ("addr", T("Διεύθυνση"), 210), ("streams", T("Ροές"), 80), ("motion", T("Κίνηση"), 80), ("group", T("Ομάδα"), 130),
                            ("ptz", "PTZ", 50)):
            self.tree.heading(col, text=txt)
            self.tree.column(col, width=w)
        self.tree.grid(row=2, column=0, sticky="nsew")
        self.tree.bind("<Double-1>", lambda e: self.edit())

        side = ttk.Frame(b)
        side.grid(row=2, column=1, sticky="n", padx=(12, 0))
        for text, cmd, bg in (
            (T("🔍  Αναζήτηση στο δίκτυο"), self.discover, ACCENT),
            (T("＋  Προσθήκη χειροκίνητα"), self.add, PANEL2),
            (T("⇩  Από το Veagle Argos"), self.import_argos, PANEL2),
            (T("✎  Επιλογές"), self.edit, PANEL2),
            (T("🎛  Ρυθμίσεις συσκευής"), self.device, PANEL2),
            (T("▦  Περιοχές κίνησης"), self.zones, PANEL2),
            (T("▲  Πάνω"), lambda: self.move(-1), PANEL2),
            (T("▼  Κάτω"), lambda: self.move(1), PANEL2),
            (T("✕  Διαγραφή"), self.delete, PANEL2),
        ):
            flat_button(side, text, cmd, bg=bg).pack(fill="x", pady=2)

        ttk.Label(b, text=T("Ρυθμίσεις: {0}").format(CONFIG_PATH), style="Dim.TLabel", font=("Segoe UI", 8)).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(10, 0))
        flat_button(b, T("Κλείσιμο"), self.close).grid(row=5, column=1, sticky="e", pady=(12, 0))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.fill()
        self.show(app.root)

    def close(self):
        self.destroy()

    def fill(self, select: int | None = None):
        self.tree.delete(*self.tree.get_children())
        for i, c in enumerate(self.app.cams):
            streams = ("HD" if c.get("main") else "—") + (" + SD" if c.get("sub") else "")
            ptz = "✓" if c.get("ptz") else ("…" if c.get("address") and "ptz" not in c else "")
            self.tree.insert("", "end", iid=str(i), values=(c.get("name", ""), c.get("address", "") or
                             onvif.mask(c.get("main", "")), streams, MOTION_LABEL[c["motion"]].replace(T("ΚΙΝ "), ""), c.get("group", "") +
                             (T(" (κρυφή)") if c.get("hidden") else ""), ptz))
        if select is not None and 0 <= select < len(self.app.cams):
            self.tree.selection_set(str(select))
            self.tree.see(str(select))

    def current(self) -> int | None:
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def save(self, select=None, reconnect=True):
        self.app.cameras_changed(reconnect)
        self.fill(select)

    def import_argos(self):
        self.app.import_argos(self)
        self.fill()

    def device(self):
        i = self.current()
        if i is not None:
            DeviceDialog(self.app, self.app.cams[i], self)

    def zones(self):
        i = self.current()
        if i is not None:
            ZoneDialog(self.app, self.app.cams[i], self)

    def add(self, preset: dict | None = None):
        def done(cam):
            fix_camera(cam)
            self.app.cams.append(cam)
            self.save(len(self.app.cams) - 1)
        CameraDialog(self, preset or {"name": T("Κάμερα {0}").format(len(self.app.cams) + 1)}, done)

    def edit(self):
        i = self.current()
        if i is None:
            return
        self.app.edit_camera(self.app.cams[i], self, self.fill)

    def move(self, d):
        i = self.current()
        if i is None:
            return
        j = i + d
        if 0 <= j < len(self.app.cams):
            c = self.app.cams
            c[i], c[j] = c[j], c[i]
            self.save(j, False)

    def delete(self):
        i = self.current()
        if i is None:
            return
        name = self.app.cams[i].get("name", "")
        if messagebox.askyesno(T("Διαγραφή"), T("Να αφαιρεθεί η κάμερα «{0}»;").format(name), parent=self):
            del self.app.cams[i]
            self.save(min(i, len(self.app.cams) - 1), False)

    def discover(self):
        DiscoverDialog(self)


class DiscoverDialog(Dialog):
    def __init__(self, mgr: ManagerDialog):
        super().__init__(mgr, T("Αναζήτηση ONVIF"))
        self.mgr = mgr
        b = self.body
        ttk.Label(b, text=T("Κάμερες στο δίκτυο"), font=("Segoe UI Semibold", 13)).grid(row=0, column=0, sticky="w")
        self.status = ttk.Label(b, text="", style="Dim.TLabel", wraplength=560)
        self.status.grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 10))
        self.tree = ttk.Treeview(b, columns=("ip", "name", "model", "have"), show="headings", height=8,
                                 selectmode="browse")
        for col, txt, w in (("ip", "IP", 120), ("name", T("Όνομα"), 160), ("model", T("Μοντέλο"), 160), ("have", "", 90)):
            self.tree.heading(col, text=txt)
            self.tree.column(col, width=w)
        self.tree.grid(row=2, column=0, columnspan=2, sticky="nsew")
        self.tree.bind("<Double-1>", lambda e: self.pick())
        row = ttk.Frame(b)
        row.grid(row=3, column=0, columnspan=2, sticky="e", pady=(12, 0))
        flat_button(row, T("↻  Ξανά"), self.scan).pack(side="left", padx=4)
        flat_button(row, T("＋  Προσθήκη επιλεγμένης"), self.pick, bg=ACCENT).pack(side="left", padx=4)
        flat_button(row, T("Κλείσιμο"), self.destroy).pack(side="left", padx=4)
        self.found: list[dict] = []
        self.show(mgr)
        self.scan()

    def scan(self):
        self.status.configure(text=T("Αναζήτηση… (3 δευτερόλεπτα)"))
        self.tree.delete(*self.tree.get_children())
        run_bg(self, lambda: onvif.discover(3.0), self._done)

    def _done(self, res, err):
        if err:
            self.status.configure(text=T("Σφάλμα: {0}").format(err))
            return
        self.found = res or []
        import urllib.parse
        have = set()
        for c in self.mgr.app.cams:
            for key in ("address", "main"):
                v = c.get(key, "")
                if v:
                    have.add(urllib.parse.urlparse(v if "://" in v else "http://" + v).hostname)
        for i, d in enumerate(self.found):
            self.tree.insert("", "end", iid=str(i),
                             values=(d["host"], d["name"], d["model"], T("✓ υπάρχει") if d["host"] in have else ""))
        if self.found:
            self.status.configure(text=T("Βρέθηκαν {0}. Διάλεξε μία και πάτα «Προσθήκη».").format(len(self.found)))
        else:
            self.status.configure(text=T("Δεν βρέθηκε καμία. Έλεγξε ότι είσαι στο ίδιο δίκτυο, ότι το ONVIF είναι "
                                       "ενεργό στην κάμερα και ότι το Windows Firewall επιτρέπει το πρόγραμμα. "
                                       "Μπορείς και χειροκίνητα με την IP."))

    def pick(self):
        sel = self.tree.selection()
        if not sel:
            return
        d = self.found[int(sel[0])]
        preset = {"name": d["name"] or T("Κάμερα {0}").format(len(self.mgr.app.cams) + 1), "address": d["xaddr"]}
        self.destroy()
        self.mgr.add(preset)


class CameraDialog(Dialog):
    def __init__(self, parent, cam: dict, on_save):
        super().__init__(parent, T("Κάμερα"))
        self.on_save = on_save
        self.cam = cam
        self.orig = {k: cam.get(k, "") for k in ("address", "user", "password")}
        nb = ttk.Notebook(self.body)
        nb.pack(fill="both", expand=True)
        b, extra = ttk.Frame(nb, padding=14), ttk.Frame(nb, padding=14)
        nb.add(b, text=T("Σύνδεση"))
        nb.add(extra, text=T("Κίνηση, εγγραφή, ομάδα"))
        self.build_extra(extra)
        self.vars = {}
        rows = (
            ("name", T("Όνομα"), ""),
            ("address", T("IP ή ONVIF διεύθυνση"), T("π.χ. 192.168.1.50 ή 192.168.1.50:2020 (Tapo)")),
            ("user", T("Χρήστης"), ""),
            ("password", T("Κωδικός"), ""),
            ("main", T("RTSP κύρια ροή (HD)"), ""),
            ("sub", T("RTSP δευτερεύουσα (SD)"), T("προαιρετικό, για το πλέγμα")),
        )
        r = 0
        for key, label, hint in rows:
            ttk.Label(b, text=label).grid(row=r, column=0, sticky="w", pady=4, padx=(0, 12))
            v = tk.StringVar(value=cam.get(key, ""))
            e = ttk.Entry(b, textvariable=v, width=52, show="•" if key == "password" else "")
            e.grid(row=r, column=1, sticky="we", pady=4)
            self.vars[key] = v
            if key == "name":
                e.focus_set()
            if hint:
                r += 1
                ttk.Label(b, text=hint, style="Dim.TLabel", font=("Segoe UI", 8)).grid(row=r, column=1, sticky="w")
            r += 1
            if key == "password":
                row = ttk.Frame(b)
                row.grid(row=r, column=1, sticky="w", pady=(6, 10))
                flat_button(row, T("⟳  Ανάκτηση ροών μέσω ONVIF"), self.fetch, bg=ACCENT).pack(side="left")
                r += 1

        self.status = ttk.Label(b, text=T("Συμπλήρωσε IP, χρήστη, κωδικό και πάτα «Ανάκτηση», ή γράψε απευθείας RTSP."),
                                style="Dim.TLabel", wraplength=520, justify="left")
        self.status.grid(row=r, column=0, columnspan=2, sticky="w", pady=(10, 0))
        r += 1
        row = ttk.Frame(self.body)
        row.pack(anchor="e", pady=(14, 0))
        flat_button(row, T("▶  Δοκιμή"), self.test).pack(side="left", padx=4)
        flat_button(row, T("Αποθήκευση"), self.save, bg=ACCENT).pack(side="left", padx=4)
        flat_button(row, T("Άκυρο"), self.destroy).pack(side="left", padx=4)
        self.bind("<Return>", lambda e: self.save())
        self.show(parent)

    def build_extra(self, b):
        c = self.cam
        self.x = {k: c.get(k, d) for k, d in (("motion", "off"), ("motion_source", "image"), ("brand", "auto"))}
        self.x.update({"opt_" + k: c.get("opt_" + k, "") for k, _l in CAM_OVERRIDES})
        self.xv = {"group": tk.StringVar(value=c.get("group", "")), "hik_channel": tk.StringVar(value=c.get("hik_channel") or 1)}
        self.xhidden = tk.BooleanVar(value=bool(c.get("hidden")))

        def pick(k):
            return lambda v: self.x.__setitem__(k, v)
        r = 0

        def row(label, w, hint=None):
            nonlocal r
            ttk.Label(b, text=label).grid(row=r, column=0, sticky="w", pady=4, padx=(0, 14))
            w.grid(row=r, column=1, sticky="w", pady=4)
            r += 1
            if hint:
                ttk.Label(b, text=hint, style="Dim.TLabel", font=("Segoe UI", 8), wraplength=380, justify="left").grid(row=r, column=1, sticky="w")
                r += 1
        row(T("Ευαισθησία κίνησης"), combo(b, {"off": T("Κλειστή"), "low": T("Χαμηλή (ΚΙΝ 1)"), "med": T("Μεσαία (ΚΙΝ 2)"), "high": T("Υψηλή (ΚΙΝ 3)")},
                                        self.x["motion"], pick("motion")))
        row(T("Ποιος ανιχνεύει"), combo(b, {"image": T("Το πρόγραμμα, από την εικόνα"), "camera": T("Η ίδια η κάμερα (ONVIF)"), "both": T("Και τα δύο")},
                                     self.x["motion_source"], pick("motion_source")),
            T("Η κάμερα ξεχωρίζει συνήθως καλύτερα άνθρωπο ή όχημα, αλλά πρέπει να έχει ενεργή τη δική της ανίχνευση. "
            "Μέχρι να στείλει το πρώτο της σήμα, ελέγχεται και η εικόνα."))
        for k, label in CAM_OVERRIDES:
            row(label, combo(b, {"": T("Όπως οι γενικές ρυθμίσεις"), "on": T("Ναι"), "off": T("Όχι")}, self.x["opt_" + k], pick("opt_" + k)))
        row(T("Ομάδα"), ttk.Entry(b, textvariable=self.xv["group"], width=28), T("π.χ. Αυλή. Με ομάδες εμφανίζεται επιλογή στη γραμμή εργαλείων."))
        ttk.Checkbutton(b, text=T("Κρυφή από το πλέγμα (συνεχίζει να ελέγχεται και να γράφει)"), variable=self.xhidden).grid(
            row=r, column=0, columnspan=2, sticky="w", pady=4)
        r += 1
        row(T("Μάρκα για ρυθμίσεις"), combo(b, BRANDS, self.x["brand"], pick("brand")))
        row(T("Κανάλι (Hikvision)"), ttk.Entry(b, textvariable=self.xv["hik_channel"], width=6), T("1 για απλή κάμερα. Σε καταγραφικό, ο αριθμός της κάμερας."))

    def data(self) -> dict:
        d = dict(self.cam)
        d.update(self.x, group=self.xv["group"].get().strip(), hidden=self.xhidden.get())
        ch = self.xv["hik_channel"].get().strip()
        d["hik_channel"] = int(ch) if ch.isdigit() and int(ch) > 0 else 1
        for k, v in self.vars.items():
            d[k] = v.get().strip() if k != "password" else v.get()
        return d

    def say(self, text, color=DIM):
        self.status.configure(text=text, foreground=color)

    def fetch(self):
        d = self.data()
        if not d["address"]:
            self.say(T("Γράψε πρώτα την IP της κάμερας."), WARN)
            return
        self.say(T("Επικοινωνία με την κάμερα…"))

        def job():
            cam = onvif.OnvifPro(d["address"], d["user"], d["password"])
            main, sub, profs = cam.get_streams()
            info = cam.info()
            try:
                ptz = cam.ptz_info()
            except Exception:
                ptz = None
            return main, sub, profs, info, ptz

        def done(res, err):
            if err:
                self.say(f"ONVIF: {err}", BAD)
                return
            main, sub, profs, info, ptz = res
            self.vars["main"].set(main)
            self.vars["sub"].set(sub)
            self.cam["ptz"] = ptz or False
            self.orig = {k: self.vars[k].get() for k in ("address", "user", "password")}
            desc = ", ".join(f"{p['name']} {p['width']}x{p['height']}" for p in profs[:4])
            model = " ".join(x for x in (info.get("manufacturer"), info.get("model")) if x)
            extra = " · PTZ ✓" if ptz else ""
            self.say(T("✓ {0}{1} προφίλ: {2}{3}").format(model + ' · ' if model else '', len(profs), desc, extra), OK)

        run_bg(self, job, done)

    def test(self):
        d = self.data()
        url = onvif.with_credentials(d["main"] or d["sub"], d["user"], d["password"])
        if not url:
            self.say(T("Δεν υπάρχει RTSP διεύθυνση για δοκιμή."), WARN)
            return
        self.say(T("Άνοιγμα ροής…"))

        def job():
            opts = {"rtsp_transport": "tcp"} if "://" in url else {}
            try:
                c = av.open(url, options=opts, timeout=(8.0, 8.0))
            except Exception as e:  # noqa: BLE001
                raise RuntimeError(friendly_error(e))
            try:
                if not c.streams.video:
                    raise RuntimeError(T("Η ροή δεν έχει εικόνα"))
                vs = c.streams.video[0]
                audio = c.streams.audio[0].codec_context.name if c.streams.audio else ""
                for f in c.decode(vs):
                    return f.width, f.height, vs.codec_context.name, audio
                raise RuntimeError(T("Άνοιξε αλλά δεν ήρθε εικόνα"))
            finally:
                c.close()

        def done(res, err):
            if err:
                self.say(f"✕ {err}", BAD)
            else:
                w, h, vc, ac = res
                self.say(T("✓ Λειτουργεί — {0}x{1} {2} · ").format(w, h, vc.upper()) + (T("ήχος {0}").format(ac) if ac else T("χωρίς ήχο")), OK)

        run_bg(self, job, done)

    def save(self):
        d = self.data()
        if not d["name"]:
            d["name"] = T("Κάμερα")
        if not d["main"] and not d["sub"]:
            self.say(T("Χρειάζεται τουλάχιστον μία RTSP διεύθυνση (ή πάτα «Ανάκτηση ροών»)."), WARN)
            return
        if not d["main"]:
            d["main"], d["sub"] = d["sub"], ""
        for k in ("main", "sub"):
            if d[k] and not d[k].lower().startswith(("rtsp://", "rtsps://", "http://", "https://")):
                self.say(T("Η διεύθυνση ροής πρέπει να ξεκινά με rtsp://"), WARN)
                return
        if any(d.get(k, "") != self.orig.get(k, "") for k in ("address", "user", "password")):
            d.pop("sub_checked", None)
            d.pop("ptz", None)   # νέα στοιχεία → ξαναέλεγξε για PTZ
        d.setdefault("quality", "auto")
        self.destroy()
        self.on_save(d)


# ====================================================================== ρυθμίσεις

KEY_NAMES = {0x25: "←", 0x26: "↑", 0x27: "→", 0x28: "↓", 0x20: T("Κενό"), 0x0D: "Enter", 0x09: "Tab", 0x2E: "Delete",
             0x2D: "Insert", 0x24: "Home", 0x23: "End", 0x21: "Page Up", 0x22: "Page Down", 0x08: "Backspace"}


def key_name(code):
    if 0x70 <= code <= 0x87:
        return f"F{code - 0x6F}"
    if 0x30 <= code <= 0x39 or 0x41 <= code <= 0x5A:
        return chr(code)
    return KEY_NAMES.get(code, f"#{code}")


class SettingsDialog(Dialog):
    """Χτίζεται ολόκληρο από το SCHEMA. Κάθε αλλαγή ισχύει και αποθηκεύεται αμέσως."""
    last = 0

    def __init__(self, app):
        super().__init__(app.root, T("Ρυθμίσεις"))
        self.app = app
        self._capture = None
        left = ttk.Frame(self.body)
        left.pack(side="left", fill="y", padx=(0, 16))
        self.tabs = []
        for i, (name, _rows) in enumerate(SCHEMA):
            t = flat_button(left, name, lambda i=i: self.open(i), width=15)
            t.configure(anchor="w")
            t.pack(fill="x", pady=2)
            self.tabs.append(t)
        flat_button(left, T("📹 Κάμερες…"), self.cameras).pack(fill="x", pady=(16, 2))
        flat_button(left, T("Κλείσιμο"), self.close).pack(fill="x", side="bottom")
        self.page = Scroll(self.body, 640, 540)
        self.page.pack(side="left", fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", self._escape)
        self.bind("<Key>", self._key)
        self.open(SettingsDialog.last)
        self.show(app.root)

    def _escape(self, _e):
        if self._capture:
            self._capture = None
            self.open(SettingsDialog.last)
        else:
            self.close()
        return "break"

    def close(self):
        self.focus_set()          # ολοκλήρωσε ό,τι γράφεται σε πεδίο
        self.update_idletasks()
        self.destroy()

    def cameras(self):
        app = self.app
        self.close()
        app.open_manager()

    def change(self, key, value):
        cfg = self.app.cfg
        new = valid(key, value)
        if new == cfg[key]:
            return new
        if key == "clean" and new and not self._confirm_clean():
            return cfg[key]
        cfg[key] = new
        self.app.apply_setting(key)
        return new

    def _confirm_clean(self):
        lib, cfg = self.app.library, self.app.cfg
        cfg["clean"] = True
        try:
            doomed = lib.plan_cleanup(busy=self.app.busy_files())
        finally:
            cfg["clean"] = False
        now = T("Με τα τωρινά όρια θα σβηστούν {0} αρχεία.").format(len(doomed)) if doomed else T("Με τα τωρινά όρια δεν σβήνεται τίποτα αυτή τη στιγμή.")
        return messagebox.askyesno(T("Αυτόματη διαγραφή"), T("Οι παλιές αυτόματες εγγραφές θα σβήνονται ΟΡΙΣΤΙΚΑ, χωρίς κάδο ανακύκλωσης.\n\n{0}\nΌσα έγραψες με το χέρι ή κλείδωσες δεν πειράζονται.\n\nΝα ενεργοποιηθεί;").format(now), parent=self)

    def open(self, idx):
        SettingsDialog.last = idx
        self._capture = None
        for i, t in enumerate(self.tabs):
            set_button_bg(t, ACCENT if i == idx else PANEL2)
        self.page.clear()
        f = self.page.inner
        f.grid_columnconfigure(0, weight=1)
        r = 0
        for key, typ, label, _default, o in SCHEMA[idx][1]:
            if typ == "head":
                ttk.Label(f, text=label, style="Head.TLabel").grid(row=r, column=0, columnspan=2, sticky="w", pady=(16 if r else 0, 6))
                r += 1
                continue
            if typ == "bool":
                self._bool(f, key, label).grid(row=r, column=0, columnspan=2, sticky="w", pady=3)
            elif typ == "action":
                flat_button(f, label, lambda k=key: self.action(k)).grid(row=r, column=0, columnspan=2, sticky="w", pady=5)
            else:
                ttk.Label(f, text=label, wraplength=330, justify="left").grid(row=r, column=0, sticky="w", pady=4, padx=(0, 12))
                getattr(self, "_" + typ)(f, key, o).grid(row=r, column=1, sticky="e", pady=4, padx=(0, 12))
            r += 1
            hint = o.get("hint") or (T("Ισχύει από το επόμενο άνοιγμα του προγράμματος") if o.get("restart") else "")
            if hint:
                ttk.Label(f, text=hint, style="Dim.TLabel", font=("Segoe UI", 8), wraplength=580, justify="left").grid(
                    row=r, column=0, columnspan=2, sticky="w", pady=(0, 6), padx=(22 if typ == "bool" else 0, 0))
                r += 1
        if SCHEMA[idx][0] == T("Πρόγραμμα"):
            ttk.Label(f, text=T("Αρχείο ρυθμίσεων: {0}").format(CONFIG_PATH), style="Dim.TLabel", font=("Segoe UI", 8), wraplength=580).grid(
                row=r, column=0, columnspan=2, sticky="w", pady=(16, 0))

    # ---- ένα χειριστήριο ανά τύπο
    def _bool(self, f, key, label):
        v = tk.BooleanVar(value=self.app.cfg[key])
        c = ttk.Checkbutton(f, text=label, variable=v, command=lambda: v.set(self.change(key, v.get())))
        c._var = v
        return c

    def _entry(self, f, key, o, width):
        box = ttk.Frame(f)
        v = tk.StringVar(value=str(self.app.cfg[key]))
        if "min" in o and FIELD_INT(key):
            e = ttk.Spinbox(box, from_=o["min"], to=o["max"], textvariable=v, width=width, command=lambda: commit())
            e.bind("<MouseWheel>", lambda ev: "break")
        else:
            e = ttk.Entry(box, textvariable=v, width=width)

        def commit(_=None):
            if e.winfo_exists():
                v.set(str(self.change(key, v.get())))
        e.bind("<FocusOut>", commit)
        e.bind("<Return>", commit)
        e.pack(side="left")
        ttk.Label(box, text=o.get("unit", ""), style="Dim.TLabel", width=8).pack(side="left", padx=(6, 0))
        box._var = v
        return box

    def _int(self, f, key, o):
        return self._entry(f, key, o, 8)

    _float = _int

    def _time(self, f, key, o):
        return self._entry(f, key, o, 8)

    def _text(self, f, key, o):
        return self._entry(f, key, o, 28)

    def _choice(self, f, key, o):
        return combo(f, o["opts"], self.app.cfg[key], lambda v: self.change(key, v))

    def _path(self, f, key, pick):
        box = ttk.Frame(f)
        v = tk.StringVar(value=self.app.cfg[key])
        e = ttk.Entry(box, textvariable=v, width=30, state="readonly")
        e.pack(side="left")

        def choose():
            p = pick()
            if p:
                v.set(self.change(key, os.path.normpath(p)))
        flat_button(box, "…", choose, padx=8).pack(side="left", padx=(6, 0))
        flat_button(box, "✕", lambda: v.set(self.change(key, "")), padx=8).pack(side="left", padx=(4, 0))
        return box

    def _folder(self, f, key, o):
        return self._path(f, key, lambda: filedialog.askdirectory(parent=self, mustexist=True))

    def _file(self, f, key, o):
        return self._path(f, key, lambda: filedialog.askopenfilename(parent=self, filetypes=[(T("Ήχος WAV"), "*.wav")]))

    def _key(self, *a):
        if len(a) == 3:                       # κατασκευή κουμπιού
            f, key, _o = a
            b = flat_button(f, key_name(self.app.cfg[key]), lambda: self._start_capture(key, b), width=12)
            return b
        if not self._capture:
            return None
        key, _b = self._capture
        code = a[0].keycode
        if 0x60 <= code <= 0x69:
            code -= 0x30
        if code in (0x10, 0x11, 0x12, 0x14, 0x5B, 0x5C, 0x1B):
            return "break"
        cfg = self.app.cfg
        # αν το έχει άλλη ενέργεια, αντάλλαξέ τα
        other = next((k for k, t, *_ in SCHEMA[SettingsDialog.last][1] if t == "key" and k != key and cfg[k] == code), None)
        if other:
            cfg[other] = cfg[key]
        cfg[key] = code
        self.app.apply_setting(key)
        self.open(SettingsDialog.last)
        return "break"

    def _start_capture(self, key, b):
        self._capture = (key, b)
        b.configure(text=T("Πάτα πλήκτρο…"))
        self.focus_set()

    # ---- ενέργειες
    def action(self, key):
        app = self.app
        if key == "test_alert":
            ok = app.tray.notify(T("Δοκιμή ειδοποίησης"), T("Έτσι θα φαίνεται η ειδοποίηση κίνησης."))
            winsys.play_sound(app.cfg["sound_file"])
            if not ok:
                messagebox.showwarning(APP_NAME, T("Τα Windows δεν δέχτηκαν την ειδοποίηση."), parent=self)
        elif key == "export":
            p = filedialog.asksaveasfilename(parent=self, defaultextension=".json", initialfile=T("argos-pro-ρυθμίσεις.json"),
                                             filetypes=[(T("Ρυθμίσεις"), "*.json")])
            if p:
                try:
                    write_json(p, export_settings(app.cfg))
                except OSError as e:
                    messagebox.showerror(APP_NAME, T("Δεν αποθηκεύτηκε: {0}").format(e), parent=self)
        elif key == "import":
            p = filedialog.askopenfilename(parent=self, filetypes=[(T("Ρυθμίσεις"), "*.json")])
            if p:
                try:
                    with open(p, encoding="utf-8-sig") as f:
                        data = json.load(f)
                    was = app.cfg["clean"]
                    import_settings(app.cfg, data)
                    # η οριστική διαγραφή δεν ενεργοποιείται ποτέ σιωπηλά από αρχείο
                    if app.cfg["clean"] and not was:
                        app.cfg["clean"] = False
                        app.cfg["clean"] = self._confirm_clean()
                except (OSError, ValueError) as e:
                    messagebox.showerror(APP_NAME, T("Δεν διαβάστηκε: {0}").format(e), parent=self)
                    return
                app.apply_setting(None)
                self.open(SettingsDialog.last)
        elif key == "reset":
            if messagebox.askyesno(APP_NAME, T("Να επανέλθουν όλες οι ρυθμίσεις στις αρχικές;\nΟι κάμερες και οι εγγραφές μένουν."), parent=self):
                auto = app.cfg["autostart"]
                app.cfg.update(defaults())
                if auto:
                    winsys.set_autostart(False)
                app.apply_setting(None)
                self.open(SettingsDialog.last)


def FIELD_INT(key):
    from base import FIELDS
    return FIELDS[key][0] == "int"


# ====================================================================== περιοχές κίνησης

class ZoneDialog(Dialog):
    """Ζωγραφίζεις με το ποντίκι ό,τι ΔΕΝ θέλεις να ελέγχεται (δρόμος, δέντρα)."""
    W, H = 768, 432

    def __init__(self, app, cam, parent=None):
        super().__init__(parent or app.root, T("Περιοχές κίνησης — {0}").format(cam['name']))
        self.app, self.cam = app, cam
        rows = cam.get("mask")
        ok = isinstance(rows, list) and len(rows) == MASK_H and all(len(x) == MASK_W for x in rows)
        self.m = [[ch == "1" for ch in x] for x in rows] if ok else [[False] * MASK_W for _ in range(MASK_H)]
        ttk.Label(self.body, text=T("Σύρε το ποντίκι πάνω σε ό,τι δεν θέλεις να ελέγχεται, π.χ. δρόμο ή δέντρα. Δεξί κουμπί: σβήσιμο."),
                  style="Dim.TLabel").pack(anchor="w", pady=(0, 8))
        self.cv = tk.Canvas(self.body, width=self.W, height=self.H, bg="black", highlightthickness=0, cursor="crosshair")
        self.cv.pack()
        self.photo = None
        self.bg = self.cv.create_image(self.W // 2, self.H // 2)
        self.msg = self.cv.create_text(self.W // 2, self.H // 2, text=T("Αναμονή εικόνας…"), fill=DIM, font=("Segoe UI", 12))
        cw, ch = self.W / MASK_W, self.H / MASK_H
        self.cells = [[self.cv.create_rectangle(x * cw, y * ch, (x + 1) * cw, (y + 1) * ch, outline="", fill=ACCENT,
                                                stipple="gray50", state="hidden") for x in range(MASK_W)] for y in range(MASK_H)]
        for y in range(MASK_H):
            for x in range(MASK_W):
                self.paint(x, y, self.m[y][x])
        for ev, v in (("<ButtonPress-1>", True), ("<B1-Motion>", True), ("<ButtonPress-3>", False), ("<B3-Motion>", False)):
            self.cv.bind(ev, lambda e, v=v: self.drag(e, v))
        self.meter = tk.Canvas(self.body, width=self.W, height=22, bg=PANEL2, highlightthickness=0)
        self.meter.pack(pady=(10, 0))
        self.bar = self.meter.create_rectangle(0, 0, 0, 22, fill=OK, outline="")
        self.lim = self.meter.create_line(0, 0, 0, 22, fill="white", width=2)
        self.info = ttk.Label(self.body, text="", style="Dim.TLabel")
        self.info.pack(anchor="w", pady=(4, 0))
        row = ttk.Frame(self.body)
        row.pack(fill="x", pady=(12, 0))
        flat_button(row, T("Καθάρισε όλα"), lambda: self.fill(False)).pack(side="left")
        flat_button(row, T("Άκυρο"), self.destroy).pack(side="right", padx=(6, 0))
        flat_button(row, T("Αποθήκευση"), self.save, bg=ACCENT).pack(side="right")
        self.show(parent or app.root)
        self.refresh()

    def paint(self, x, y, v):
        self.m[y][x] = v
        self.cv.itemconfigure(self.cells[y][x], state="normal" if v else "hidden")

    def drag(self, e, v):
        x, y = int(e.x * MASK_W / self.W), int(e.y * MASK_H / self.H)
        if 0 <= x < MASK_W and 0 <= y < MASK_H:
            self.paint(x, y, v)

    def fill(self, v):
        for y in range(MASK_H):
            for x in range(MASK_W):
                self.paint(x, y, v)

    def stream(self):
        for u in (self.app.detect_url(self.cam), self.app.full_url(self.cam, "sub"), self.app.full_url(self.cam, "main")):
            st = self.app.pool.get(u) if u else None
            if st is not None and st.last_frame is not None:
                return st
        return None

    def refresh(self):
        if not self.winfo_exists():
            return
        st = self.stream()
        if st is not None:
            with st.lock:
                f = st.last_frame
            # η εικόνα απλώνεται σε όλο τον καμβά, ώστε τα τετράγωνα να αντιστοιχούν στο πλέγμα του ελέγχου
            self.photo = ImageTk.PhotoImage(Image.fromarray(f.reformat(width=self.W, height=self.H, format="rgb24").to_ndarray()))
            self.cv.itemconfigure(self.bg, image=self.photo)
            self.cv.itemconfigure(self.msg, text="")
            lvl = st.motion.level
            if lvl > 0:
                k = self.W / max(lvl * 3, 0.01)
                over = st.motion.frac > lvl
                self.meter.coords(self.bar, 0, 0, min(self.W, st.motion.frac * k), 22)
                self.meter.itemconfigure(self.bar, fill=BAD if over else OK)
                self.meter.coords(self.lim, lvl * k, 0, lvl * k, 22)
                self.info.configure(text=T("Αλλαγή τώρα: {0:.1f}%   ·   όριο κίνησης: {1:.1f}%   (με τις αποθηκευμένες περιοχές)").format(st.motion.frac * 100, lvl * 100))
            else:
                self.info.configure(text=T("Η ανίχνευση κίνησης είναι κλειστή σε αυτή την κάμερα· άνοιξέ την για ζωντανό μετρητή."))
        self.after(200, self.refresh)

    def save(self):
        rows = ["".join("1" if v else "0" for v in r) for r in self.m]
        # ο διάλογος μπορεί να άνοιξε πριν αλλάξει το αντικείμενο της κάμερας
        cam = self.app.cam_by_id(self.cam["id"]) or self.cam
        if any("1" in r for r in rows):
            cam["mask"] = rows
        else:
            cam.pop("mask", None)
        save_config(self.app.cfg)
        self.app.sync_streams()
        self.destroy()


# ====================================================================== ρυθμίσεις συσκευής

class DeviceDialog(Dialog):
    """Διαβάζει από την ίδια την κάμερα τι υποστηρίζει και χτίζει τα χειριστήρια. Όλες οι κλήσεις σε ένα νήμα, με τη σειρά."""

    def __init__(self, app, cam, parent=None):
        super().__init__(parent or app.root, T("Ρυθμίσεις συσκευής — {0}").format(cam['name']))
        self.app, self.cam = app, dict(cam)
        self.drv = []                     # [(οδηγός, [Item])]
        self.jobs: queue.Queue = queue.Queue()
        self.done: queue.Queue = queue.Queue()
        self.status = ttk.Label(self.body, text=T("Σύνδεση με την κάμερα…"), style="Dim.TLabel", wraplength=600, justify="left")
        self.status.pack(anchor="w", pady=(0, 8))
        self.page = Scroll(self.body, 620, 480)
        self.page.pack(fill="both", expand=True)
        row = ttk.Frame(self.body)
        row.pack(fill="x", pady=(12, 0))
        flat_button(row, T("↻  Ανανέωση"), self.load).pack(side="left")
        flat_button(row, T("Κλείσιμο"), self.destroy).pack(side="right")
        self.bind("<Destroy>", lambda e: e.widget is self and self.jobs.put(None))
        threading.Thread(target=self._worker, daemon=True).start()
        self.show(parent or app.root)
        self.load()
        self._poll()

    def _worker(self):
        opened = []
        while True:
            job = self.jobs.get()
            if job is None:
                for d in opened:
                    if hasattr(d, "close"):
                        d.close()
                return
            fn, cb = job
            try:
                self.done.put((cb, fn(opened), None))
            except Exception as e:  # noqa: BLE001
                self.done.put((cb, None, e))

    def _poll(self):
        if not self.winfo_exists():
            return
        while True:
            try:
                cb, res, err = self.done.get_nowait()
            except queue.Empty:
                break
            cb(res, err)
            if not self.winfo_exists():
                return
        self.after(80, self._poll)

    def say(self, text, color=DIM):
        self.status.configure(text=text, foreground=color)

    def load(self):
        self.say(T("Διαβάζω τις ρυθμίσεις από την κάμερα…"))
        cam = self.cam

        def job(opened):
            note, out = "", []
            if not opened:
                try:
                    opened.append(drivers.open_driver(cam))
                except drivers.DriverError as e:
                    note = str(e)
                if not any(isinstance(d, drivers.OnvifDriver) for d in opened) and cam.get("address"):
                    try:
                        opened.append(drivers.OnvifDriver(cam))
                    except Exception:
                        pass
            for d in opened:
                try:
                    items = d.items()
                except (drivers.DriverError, onvif.OnvifError) as e:
                    note = note or str(e)
                    continue
                if len(out):                      # από το ONVIF μόνο ό,τι δεν έδωσε ήδη η μάρκα
                    have = {i.label for _d, xs in out for i in xs}
                    items = [i for i in items if i.label not in have]
                if items:
                    out.append((d, items))
            presets = None
            if cam.get("ptz"):
                try:
                    o = onvif.OnvifPro(cam["address"], cam.get("user", ""), cam.get("password", ""))
                    o.sync_time()
                    presets = o.presets(cam["ptz"])
                except Exception:
                    presets = []
            return out, note, presets
        self.jobs.put((job, self._loaded))

    def _loaded(self, res, err):
        if err:
            self.say(T("Δεν διαβάστηκαν: {0}").format(err), BAD)
            return
        self.drv, note, presets = res
        self.page.clear()
        f = self.page.inner
        f.grid_columnconfigure(1, weight=1)
        groups = {}
        for d, items in self.drv:
            for it in items:
                groups.setdefault(it.group, []).append((d, it))
        self.r = 0
        for g in sorted(groups, key=lambda g: (T("Εικόνα"), T("Ανίχνευση από την κάμερα"), T("Συναγερμός"), T("Ήχος"), T("Συσκευή")).index(g)):
            self._head(f, g)
            for d, it in groups[g]:
                self._row(f, d, it)
        if presets is not None:
            self._presets(f, presets)
        names = " + ".join(d.name for d, _i in self.drv)
        if note:
            self.say(note, WARN)
        elif self.drv:
            self.say(T("Σύνδεση μέσω {0}. Κάθε αλλαγή στέλνεται αμέσως στην κάμερα.").format(names))
        else:
            self.say(T("Η κάμερα δεν έδωσε καμία ρύθμιση."), WARN)

    def _head(self, f, text):
        ttk.Label(f, text=text, style="Head.TLabel").grid(row=self.r, column=0, columnspan=2, sticky="w", pady=(14 if self.r else 0, 6))
        self.r += 1

    def _row(self, f, d, it):
        r = self.r
        self.r += 1
        if it.kind == "action":
            flat_button(f, it.label, lambda: self.send(d, it, None)).grid(row=r, column=0, columnspan=2, sticky="w", pady=4)
            return
        ttk.Label(f, text=it.label, wraplength=280, justify="left").grid(row=r, column=0, sticky="w", pady=5, padx=(0, 12))
        if it.kind == "info":
            ttk.Label(f, text=str(it.value), style="Dim.TLabel", wraplength=300).grid(row=r, column=1, sticky="w")
        elif it.kind == "switch":
            v = tk.BooleanVar(value=bool(it.value))
            c = ttk.Checkbutton(f, variable=v, command=lambda: self.send(d, it, v.get(), lambda: v.set(bool(it.value))))
            c._var = v
            c.grid(row=r, column=1, sticky="w")
        elif it.kind == "select":
            opts = dict(it.options)
            opts.setdefault(it.value, str(it.value))
            cb = combo(f, opts, it.value, lambda v: self.send(d, it, v, lambda: cb.current(cb.keys_list.index(it.value))))
            cb.grid(row=r, column=1, sticky="w")
        else:
            box = ttk.Frame(f)
            box.grid(row=r, column=1, sticky="w")
            whole = it.max - it.min > 5 and float(it.value).is_integer()
            fmt = (lambda x: str(int(round(x)))) if whole else (lambda x: f"{x:.2f}")
            v = tk.DoubleVar(value=float(it.value))
            lab = ttk.Label(box, text=fmt(v.get()), width=7)
            s = ttk.Scale(box, from_=it.min, to=it.max, variable=v, length=220, style="Vol.Horizontal.TScale",
                          command=lambda _=None: lab.configure(text=fmt(v.get())))
            s._var = v

            def back():
                v.set(float(it.value))
                lab.configure(text=fmt(v.get()))

            def release(_e):
                x = float(int(round(v.get()))) if whole else round(v.get(), 3)
                if x != float(it.value):
                    self.send(d, it, x, back)
            s.bind("<ButtonRelease-1>", release)
            s.bind("<KeyRelease>", release)
            s.pack(side="left")
            lab.pack(side="left", padx=8)

    def send(self, d, it, value, revert=lambda: None):
        if it.confirm and value is not False and not messagebox.askyesno(it.label, it.confirm, parent=self):
            revert()
            return
        self.say(T("Αποστολή: {0}…").format(it.label))

        def cb(_res, err):
            if err:
                self.say(f"✕ {it.label}: {self._why(err)}", BAD)
                try:
                    revert()
                except tk.TclError:
                    pass
            else:
                it.value = value
                self.say(T("✓ {0}: η κάμερα το δέχτηκε").format(it.label), OK)
        self.jobs.put((lambda _o: d.set(it.key, value), cb))

    @staticmethod
    def _why(e):
        if isinstance(e, (drivers.DriverError, onvif.OnvifError)):
            return str(e)
        return T("η κάμερα δεν το δέχτηκε")       # τα μηνύματα του pytapo είναι ωμό JSON

    # ---- θέσεις PTZ
    def _presets(self, f, presets):
        self._head(f, T("Αποθηκευμένες θέσεις"))
        box = ttk.Frame(f)
        box.grid(row=self.r, column=0, columnspan=2, sticky="w")
        self.r += 1
        for tok, name in presets:
            row = ttk.Frame(box)
            row.pack(anchor="w", pady=2)
            flat_button(row, f"➜  {name}", lambda t=tok: self._ptz("goto_preset", t)).pack(side="left")
            flat_button(row, "✕", lambda t=tok, n=name: self._del(t, n), padx=8).pack(side="left", padx=4)
        flat_button(box, T("＋  Αποθήκευση της τωρινής θέσης"), self._add).pack(anchor="w", pady=(6, 0))

    def _ptz(self, op, arg, reload=False):
        cam = self.cam

        def job(_o):
            o = onvif.OnvifPro(cam["address"], cam.get("user", ""), cam.get("password", ""))
            o.sync_time()
            getattr(o, op)(cam["ptz"], arg)
            return o.presets(cam["ptz"]) if reload else None

        def cb(res, err):
            if err:
                self.say(f"✕ {self._why(err)}", BAD)
                return
            if reload:
                self.app.presets[cam["id"]] = res
                self.load()
        self.jobs.put((job, cb))

    def _del(self, tok, name):
        if messagebox.askyesno(T("Θέση"), T("Να διαγραφεί η θέση «{0}» από την κάμερα;").format(name), parent=self):
            self._ptz("delete_preset", tok, True)

    def _add(self):
        name = simpledialog.askstring(T("Νέα θέση"), T("Όνομα θέσης:"), parent=self)
        if name and name.strip():
            self._ptz("save_preset", name.strip()[:32], True)

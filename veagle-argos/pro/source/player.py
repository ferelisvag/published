"""Βιβλιοθήκη: λίστα εγγραφών και στιγμιοτύπων, με αναπαραγωγή μέσα στο πρόγραμμα."""
from __future__ import annotations

from lang import T
import os
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

import av
import numpy as np
from PIL import Image, ImageTk

from base import ACCENT, DIM, PANEL, PANEL2, WARN, media_path, rec_dir
from engine import AudioOut, render_frame
from library import KIND_LABEL
from ui import combo, flat_button, open_folder, run_bg, set_button_bg, tooltip


def hms(s):
    s = int(max(0, s))
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:02d}:{s % 60:02d}"


class Player:
    """Αποκωδικοποίηση σε δικό της νήμα. Το UI διαβάζει .view/.pos και γράφει .playing/.speed/seek()/step()."""

    def __init__(self, path, audio, target):
        self.path, self.audio = path, audio
        self.target = target
        self.playing = True
        self.speed = 1.0
        self.pos = 0.0
        self.duration = 0.0
        self.ended = False
        self.error = ""
        self.view = None
        self.view_id = 0
        self.frame = None
        self._seek = None
        self._step = 0
        self._stop = False
        self._cond = threading.Condition()
        self._target_drawn = target
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def seek(self, t):
        with self._cond:
            self._seek = max(0.0, min(t, max(self.duration - 0.1, 0)))
            self.ended = False
            self._cond.notify()

    def step(self):
        with self._cond:
            self.playing = False
            self._step = 1
            self._cond.notify()

    def toggle(self):
        with self._cond:
            if self.ended:
                self._seek, self.ended, self.playing = 0.0, False, True
            else:
                self.playing = not self.playing
            self._cond.notify()

    def close(self):
        with self._cond:
            self._stop = True
            self._cond.notify()

    def _show(self, f):
        self.frame = f
        self._target_drawn = self.target
        self.view = render_frame(f, self.target)
        self.view_id += 1

    @staticmethod
    def _length(c, vs):
        if c.duration:
            return c.duration / 1e6
        if vs.duration:
            return float(vs.duration * vs.time_base)
        return 0.0

    def _run(self):
        try:
            with av.open(self.path) as c:
                vs = c.streams.video[0]
                vs.thread_type = "AUTO"
                as_ = c.streams.audio[0] if c.streams.audio else None
                self.duration = self._length(c, vs)
                res = av.AudioResampler(format="s16", layout="mono", rate=AudioOut.RATE)
                streams = [vs] + ([as_] if as_ is not None else [])
                skip = None
                while not self._stop:
                    clock = None                    # (θέση, ώρα ρολογιού, ταχύτητα)
                    again = False
                    for pkt in c.demux(*streams):
                        if self._stop or self._seek is not None:
                            again = True
                            break
                        try:
                            frames = pkt.decode()
                        except Exception:
                            continue
                        for f in frames:
                            if f.time is None:
                                continue
                            if pkt.stream is not vs:
                                if self.playing and self.speed == 1.0 and skip is None:
                                    for rf in res.resample(f):
                                        self.audio.push(self, rf.to_ndarray().reshape(-1))
                                continue
                            if skip is not None and f.time < skip - 0.02:
                                continue            # από το keyframe έως το σημείο που ζητήθηκε
                            shown_after_seek, skip = skip is not None, None
                            if shown_after_seek:
                                self.pos = f.time
                                self._show(f)
                                clock = None
                            with self._cond:
                                while (not self.playing and not self._step and not self._stop and self._seek is None):
                                    clock = None
                                    if self._target_drawn != self.target and self.frame is not None:
                                        self._show(self.frame)
                                    self._cond.wait(0.2)
                                if self._step:
                                    if shown_after_seek:
                                        continue          # αυτό το καρέ φαίνεται ήδη· δείξε το επόμενο
                                    self._step = 0
                                    clock = None
                            if self._stop or self._seek is not None:
                                break
                            now = time.monotonic()
                            if clock is None or clock[2] != self.speed:
                                clock = (f.time, now, self.speed)
                            d = (f.time - clock[0]) / self.speed - (now - clock[1])
                            if d > 0:
                                with self._cond:
                                    self._cond.wait(min(d, 1.0))
                            elif d < -0.5:
                                clock = (f.time, now, self.speed)
                            if self.speed <= 4 or d > -0.05:     # στο γρήγορο άσε καρέ αντί να μένεις πίσω
                                self._show(f)
                            self.pos = f.time
                            self.duration = max(self.duration, f.time)
                    if again:
                        t = self._seek
                        self._seek = None
                        if t is not None:
                            c.seek(int(t * 1_000_000), backward=True)
                            skip = t
                        continue
                    self.ended = True
                    with self._cond:
                        while not self._stop and self._seek is None:
                            self._cond.wait(0.5)
                    c.seek(0)
        except Exception as e:  # noqa: BLE001
            self.error = T("Δεν ανοίγει το αρχείο (ίσως γράφεται ακόμη)")
            print("player:", type(e).__name__, e)


class LibraryWindow(tk.Toplevel):
    SPEEDS = (0.5, 1.0, 2.0, 4.0, 8.0)

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title(T("Βιβλιοθήκη εγγραφών"))
        self.configure(bg=PANEL)
        self.geometry("1320x740")
        self.minsize(900, 520)
        self.items: list[dict] = []
        self.shown: dict[str, dict] = {}
        self.f = {"cam": "", "kind": "", "day": ""}
        self.player: Player | None = None
        self.cur: dict | None = None
        self.photo = None
        self.last_id = -1
        self._dragging = False
        self.speed = 1.0

        left = ttk.Frame(self, padding=(14, 14, 8, 14))
        left.pack(side="left", fill="y")
        self.filters = ttk.Frame(left)
        self.filters.pack(fill="x")
        box = ttk.Frame(left)
        box.pack(fill="both", expand=True, pady=(10, 8))
        self.tree = ttk.Treeview(box, columns=("t", "cam", "len", "kind", "size", "lock"), show="headings", selectmode="extended")
        for c, txt, w, a in (("t", T("Ημερομηνία"), 146, "w"), ("cam", T("Κάμερα"), 110, "w"), ("len", T("Διάρκεια"), 72, "e"),
                             ("kind", T("Είδος"), 116, "w"), ("size", "MB", 52, "e"), ("lock", "🔒", 30, "center")):
            self.tree.heading(c, text=txt)
            self.tree.column(c, width=w, anchor=a, stretch=c == "cam")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Delete>", lambda e: self.delete())
        self.total = ttk.Label(left, text="", style="Dim.TLabel")
        self.total.pack(anchor="w")
        row = ttk.Frame(left)
        row.pack(fill="x", pady=(8, 0))
        for text, cmd in (("↻", self.reload), (T("🔒 Κλείδωμα"), self.lock), (T("📁 Στον φάκελο"), self.reveal), (T("✕ Διαγραφή"), self.delete)):
            flat_button(row, text, cmd, padx=9).pack(side="left", padx=(0, 5))

        right = ttk.Frame(self, padding=(8, 14, 14, 14))
        right.pack(side="left", fill="both", expand=True)
        ctl = ttk.Frame(right)
        ctl.pack(side="bottom", fill="x", pady=(8, 0))
        self.time_lbl = ttk.Label(right, text="", style="Dim.TLabel")
        self.time_lbl.pack(side="bottom", anchor="e", pady=(4, 0))
        self.slider = ttk.Scale(right, from_=0, to=1, style="Vol.Horizontal.TScale", command=self._on_slide)
        self.slider.pack(side="bottom", fill="x", pady=(8, 0))
        self.slider.bind("<ButtonPress-1>", self._slide_start)
        self.slider.bind("<ButtonRelease-1>", self._slide_end)
        self.cv = tk.Canvas(right, bg="black", highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.img = self.cv.create_image(0, 0)
        self.msg = self.cv.create_text(0, 0, text=T("Διάλεξε εγγραφή από τη λίστα"), fill=DIM, font=("Segoe UI", 12))
        self.cv.bind("<Configure>", self._resize)
        self.cv.bind("<Button-1>", lambda e: self.toggle())
        for text, cmd, tip in (("⏪", lambda: self.skip(-10), T("10 δευτερόλεπτα πίσω")), ("⏯", self.toggle, T("Αναπαραγωγή / παύση (κενό)")),
                               ("⏩", lambda: self.skip(10), T("10 δευτερόλεπτα μπροστά")), ("▮▶", self.step, T("Επόμενο καρέ"))):
            b = flat_button(ctl, text, cmd, padx=10)
            b.pack(side="left", padx=(0, 4))
            tooltip(b, tip)
        self.speed_btns = {}
        for s in self.SPEEDS:
            b = flat_button(ctl, f"{s:g}×", lambda s=s: self.set_speed(s), padx=7)
            b.pack(side="left", padx=1)
            self.speed_btns[s] = b
        flat_button(ctl, "📷", self.snapshot, padx=10).pack(side="left", padx=(10, 0))
        self.set_speed(1.0)

        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        self.bind("<space>", lambda e: (self.toggle(), "break")[1])
        self.bind("<Left>", lambda e: self.skip(-5))
        self.bind("<Right>", lambda e: self.skip(5))
        self.reload()
        self._tick()

    # ---------------------------------------------------------------- λίστα
    def reload(self):
        self.total.configure(text=T("Διάβασμα φακέλων…"))

        def done(res, err):
            if err:
                self.total.configure(text=T("Σφάλμα: {0}").format(err))
                return
            self.items = res
            self.build_filters()
            self.fill()
        run_bg(self, self.app.library.scan, done)

    def build_filters(self):
        for w in self.filters.winfo_children():
            w.destroy()
        day = lambda d: time.strftime("%Y-%m-%d", time.localtime(d["t0"]))  # noqa: E731
        opts = {"cam": (T("Όλες οι κάμερες"), {n: n for n in sorted({d["name"] for d in self.items})}),
                "kind": (T("Όλα τα είδη"), {k: KIND_LABEL.get(k, k) for k in sorted({d["kind"] for d in self.items})}),
                "day": (T("Όλες οι ημέρες"), {x: f"{x[8:]}/{x[5:7]}/{x[:4]}" for x in sorted({day(d) for d in self.items}, reverse=True)})}
        for k, (all_, o) in opts.items():
            if self.f[k] not in o:
                self.f[k] = ""
            combo(self.filters, {"": all_, **o}, self.f[k], lambda v, k=k: (self.f.__setitem__(k, v), self.fill()), width=17).pack(
                side="left", padx=(0, 6))

    def filter_cam(self, cam):
        self.f.update(cam=cam.get("name", ""), kind="", day="")
        if self.items:
            self.build_filters()
            self.fill()

    def fill(self):
        self.tree.delete(*self.tree.get_children())
        self.shown = {}
        size = 0
        for i, d in enumerate(self.items):
            t = time.localtime(d["t0"])
            if ((self.f["cam"] and d["name"] != self.f["cam"]) or (self.f["kind"] and d["kind"] != self.f["kind"])
                    or (self.f["day"] and time.strftime("%Y-%m-%d", t) != self.f["day"])):
                continue
            iid = str(i)
            self.shown[iid] = d
            size += d["size"]
            photo = d["path"].lower().endswith(".jpg")
            self.tree.insert("", "end", iid=iid, values=(time.strftime("%d/%m/%y  %H:%M:%S", t), d["name"],
                             "" if photo else hms(d["t1"] - d["t0"]), KIND_LABEL.get(d["kind"], d["kind"]),
                             f"{d['size'] / 1048576:.1f}", "🔒" if d.get("locked") else ""))
        self.total.configure(text=T("{0} αρχεία · {1:.2f} GB").format(len(self.shown), size / 1024 ** 3) if self.shown else T("Δεν υπάρχουν εγγραφές εδώ"))

    def selection(self):
        return [self.shown[i] for i in self.tree.selection() if i in self.shown]

    def _on_select(self, _e=None):
        sel = self.selection()
        if len(sel) == 1 and sel[0] is not self.cur:
            self.open(sel[0])

    def lock(self):
        sel = self.selection()
        if not sel:
            return
        on = not all(d.get("locked") for d in sel)
        for d in sel:
            self.app.library.set_locked(d["path"], on)
            d["locked"] = on
        self.fill()

    def reveal(self):
        sel = self.selection()
        if sel and os.path.exists(sel[0]["path"]):
            subprocess.Popen(f'explorer /select,"{os.path.normpath(sel[0]["path"])}"')
        else:
            open_folder(rec_dir(self.app.cfg))

    def delete(self):
        sel = self.selection()
        busy = {os.path.abspath(p) for p in self.app.busy_files()}
        if any(d["path"] in busy for d in sel):
            messagebox.showinfo(T("Διαγραφή"), T("Κάποιο από αυτά γράφεται τώρα. Σταμάτησε πρώτα την εγγραφή."), parent=self)
            return
        locked = sum(bool(d.get("locked")) for d in sel)
        if not sel or not messagebox.askyesno(
                T("Διαγραφή"), T("Να σβηστούν οριστικά {0} αρχεία;").format(len(sel)) + (T("\nΤα {0} είναι κλειδωμένα.").format(locked) if locked else "") +
                T("\n\nΔεν πάνε στον κάδο ανακύκλωσης."), parent=self):
            return
        if self.cur in sel:
            self.stop()
        errs = 0
        for d in sel:
            for _ in range(10):                    # ο αναγνώστης αφήνει το αρχείο λίγο μετά το κλείσιμο
                err = self.app.library.delete(d["path"])
                if not err:
                    break
                time.sleep(0.05)
            errs += bool(err)
        if errs:
            messagebox.showwarning(T("Διαγραφή"), T("{0} αρχεία δεν σβήστηκαν (ίσως είναι ανοιχτά αλλού).").format(errs), parent=self)
        self.reload()

    # ---------------------------------------------------------------- αναπαραγωγή
    def target(self):
        return max(16, self.cv.winfo_width()), max(16, self.cv.winfo_height())

    def open(self, d):
        self.stop()
        self.cur = d
        self.cv.itemconfigure(self.msg, text="")
        if d["path"].lower().endswith(".jpg"):
            self._photo(d)
            return
        self.player = Player(d["path"], self.app.audio, self.target())
        self.player.speed = self.speed
        self.last_id = -1
        self.app.audio.set_source(self.player)

    def _photo(self, d):
        try:
            im = Image.open(d["path"]).convert("RGB")
        except OSError:
            self.cv.itemconfigure(self.msg, text=T("Δεν ανοίγει η φωτογραφία"))
            return
        im.thumbnail(self.target(), Image.LANCZOS)
        self.photo = ImageTk.PhotoImage(im)
        self.cv.itemconfigure(self.img, image=self.photo)
        self.time_lbl.configure(text=d["name"])

    def stop(self):
        if self.player:
            self.player.close()
            self.player.thread.join(1.0)
            self.player = None
        self.cur = None
        self.photo = None
        self.cv.itemconfigure(self.img, image="")
        self.time_lbl.configure(text="")
        self.slider.set(0)

    def toggle(self):
        if self.player:
            self.player.toggle()

    def step(self):
        if self.player:
            self.player.step()

    def skip(self, s):
        if self.player:
            self.player.seek(self.player.pos + s)

    def set_speed(self, s):
        self.speed = s
        for k, b in self.speed_btns.items():
            set_button_bg(b, ACCENT if k == s else PANEL2)
        if self.player:
            self.player.speed = s

    def _slide_start(self, e):
        self._dragging = True
        # κλικ οπουδήποτε στη γραμμή = εκεί
        self.slider.set(min(max(e.x / max(self.slider.winfo_width(), 1), 0), 1) * float(self.slider.cget("to")))

    def _slide_end(self, _e):
        self._dragging = False
        if self.player:
            self.player.seek(float(self.slider.get()))

    def _on_slide(self, _v):
        if self._dragging and self.player:
            self.player.seek(float(self.slider.get()))

    def snapshot(self):
        p = self.player
        if p is None or p.frame is None:
            return
        cam = {"id": (self.cur or {}).get("cam"), "name": (self.cur or {}).get("name", "")}
        try:
            path = media_path(self.app.cfg, "snap", cam["name"], "_clip", ".jpg")
            p.frame.to_image().save(path, quality=self.app.cfg["snap_quality"])
        except OSError as e:
            messagebox.showerror(T("Στιγμιότυπο"), str(e), parent=self)
            return
        t = (self.cur or {}).get("t0", time.time()) + p.pos
        self.app.library.add(path, "snap", cam, t, t)
        self.time_lbl.configure(text=T("Αποθηκεύτηκε: {0}").format(os.path.basename(path)))

    def _resize(self, e):
        self.cv.coords(self.img, e.width // 2, e.height // 2)
        self.cv.coords(self.msg, e.width // 2, e.height // 2)
        if self.player:
            self.player.target = self.target()
        elif self.cur:
            self._photo(self.cur)

    def _tick(self):
        if not self.winfo_exists():
            return
        p = self.player
        if p:
            if p.error:
                self.cv.itemconfigure(self.msg, text=p.error, fill=WARN)
            if p.view_id != self.last_id and p.view is not None:
                self.last_id = p.view_id
                im = Image.fromarray(np.ascontiguousarray(p.view))
                if self.photo is None or (self.photo.width(), self.photo.height()) != im.size:
                    self.photo = ImageTk.PhotoImage(im)
                    self.cv.itemconfigure(self.img, image=self.photo)
                else:
                    self.photo.paste(im)
            if p.duration:
                self.slider.configure(to=p.duration)
            if not self._dragging:
                self.slider.set(p.pos)
            when = time.strftime("%d/%m %H:%M:%S", time.localtime(self.cur["t0"] + p.pos)) if self.cur else ""
            if not self.time_lbl.cget("text").startswith(T("Αποθηκεύτηκε")) or p.playing:
                self.time_lbl.configure(text=f"{when}   ·   {hms(p.pos)} / {hms(p.duration)}")
        self.after(25, self._tick)

    def close(self):
        self.stop()
        self.app.apply_audio()
        self.destroy()

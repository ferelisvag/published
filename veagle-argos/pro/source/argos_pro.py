"""Veagle Argos Pro (Panoptis) — προβολή, καταγραφή και ρύθμιση καμερών ONVIF / RTSP.

Βασίζεται στο Veagle Argos 3.0, που μένει ξεχωριστό πρόγραμμα. Φορητό: ρυθμίσεις, εγγραφές και στιγμιότυπα
αποθηκεύονται δίπλα στο .exe.
  base.py      ρυθμίσεις (SCHEMA)      engine.py   ροές, κίνηση, εγγραφή     monitor.py  αυτοματισμοί
  library.py   ευρετήριο, καθαρισμός   drivers.py  ρυθμίσεις συσκευών        winsys.py   Windows
  dialogs.py   παράθυρα                player.py   βιβλιοθήκη και αναπαραγωγή
"""
from __future__ import annotations

from lang import T
import os
import queue
import sys
import threading
import time
import traceback
import uuid

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import av
from PIL import Image, ImageTk

import onvif_lite as onvif
import winsys
from base import (ACCENT, APP_NAME, BAD, BG, BRAND, DATA_DIR, DIM, FG, LAYOUT_LABEL, LAYOUTS, LINE, MAX_ZOOM, MOTION_LABEL,
                  MOTION_LEVELS, OK, PANEL, PANEL2, PRODUCT, QUALITIES, RES_DIR, WARN, cameras_from_argos,
                  load_config, media_path, normalize, save_config)
from dialogs import AboutDialog, CameraDialog, DeviceDialog, ManagerDialog, SettingsDialog, ZoneDialog
from engine import AudioOut, StreamPool, crop_rect
from library import Library
from monitor import Monitor
from player import LibraryWindow
from ui import asset, combo, flat_button, open_site, set_button_bg, setup_style, tooltip

CONN_KEYS = ("address", "user", "password", "main", "sub")


# ====================================================================== tiles

PTZ_DIRS = (("▲", 0, -1, 0, 1), ("▼", 0, 1, 0, -1), ("◀", -1, 0, -1, 0), ("▶", 1, 0, 1, 0))


class Tile:
    def __init__(self, app: "App", parent, slot: int):
        self.app = app
        self.slot = slot
        self.cam_index: int | None = None
        self.cam: dict | None = None
        self.url = ""
        self.photo: ImageTk.PhotoImage | None = None
        self.last_id = -1
        self.zoom = 1.0
        self.cx = self.cy = 0.5
        self.hover = False
        self._consumed = False
        self._press = None
        self._mode = None          # None / "pan" / "reorder"
        self._click_job = None
        self._ptz_active = False
        self._next_ov = 0.0
        self._ov_hover = False

        cv = self.cv = tk.Canvas(parent, bg="black", highlightthickness=2, highlightbackground=BG, bd=0,
                                 cursor="hand2")
        self.img_item = cv.create_image(0, 0, anchor="center")
        self.status_item = cv.create_text(0, 0, text="", fill=DIM, font=("Segoe UI", 12), justify="center")
        self.name_shadow = cv.create_text(13, 13, text="", fill="black", anchor="nw", font=("Segoe UI Semibold", app.cfg["name_size"]))
        self.name_item = cv.create_text(12, 12, text="", fill=FG, anchor="nw", font=("Segoe UI Semibold", app.cfg["name_size"]))
        self.icons = cv.create_text(0, 12, text="", fill=FG, anchor="nw", font=("Segoe UI Semibold", 10))
        self.dot = cv.create_oval(0, 0, 0, 0, fill=DIM, outline="")
        # κουμπί ποιότητας
        self.q_bg = cv.create_rectangle(0, 0, 0, 0, fill="#000000", outline="#484f58", stipple="gray75")
        self.q_txt = cv.create_text(0, 0, text="", fill=FG, font=("Segoe UI Semibold", 8))
        for it in (self.q_bg, self.q_txt):
            cv.tag_bind(it, "<ButtonPress-1>", self._on_quality)
            cv.tag_bind(it, "<Enter>", lambda e: cv.configure(cursor="hand2"))
        # κουμπί ανίχνευσης κίνησης + ειδοποίηση
        self.m_bg = cv.create_rectangle(0, 0, 0, 0, fill="#000000", outline="#484f58", stipple="gray75")
        self.m_txt = cv.create_text(0, 0, text="", fill=FG, font=("Segoe UI Semibold", 8))
        for it in (self.m_bg, self.m_txt):
            cv.tag_bind(it, "<ButtonPress-1>", self._on_motion_btn)
        self.alert_txt = cv.create_text(0, 0, text="", fill=BAD, font=("Segoe UI Semibold", 11))
        self._alert_on = False
        # κάτω γραμμή
        self.zoom_txt = cv.create_text(0, 0, text="", fill=FG, anchor="sw", font=("Segoe UI Semibold", 9))
        self.info_txt = cv.create_text(0, 0, text="", fill=DIM, anchor="sw", font=("Segoe UI", 8))
        self.clock_shadow = cv.create_text(0, 0, text="", fill="black", anchor="ne", font=("Consolas", 10))
        self.clock_txt = cv.create_text(0, 0, text="", fill=FG, anchor="ne", font=("Consolas", 10))
        # PTZ
        self.ptz_items = []
        for sym, dx, dy, *_ in PTZ_DIRS:
            o = cv.create_oval(0, 0, 0, 0, fill="#000000", outline="#8b949e", stipple="gray75", state="hidden")
            t = cv.create_text(0, 0, text=sym, fill=FG, font=("Segoe UI", 10), state="hidden")
            for it in (o, t):
                cv.tag_bind(it, "<ButtonPress-1>", lambda e, dx=dx, dy=dy: self._ptz_press(dx, dy))
            self.ptz_items.append((o, t))

        cv.bind("<Configure>", self._on_resize)
        cv.bind("<ButtonPress-1>", self._on_press)
        cv.bind("<B1-Motion>", self._on_motion)
        cv.bind("<ButtonRelease-1>", self._on_release)
        cv.bind("<Double-Button-1>", self._on_double)
        cv.bind("<Button-3>", self._on_right)
        cv.bind("<MouseWheel>", self._on_wheel)
        cv.bind("<Enter>", lambda e: self._set_hover(True))
        cv.bind("<Leave>", lambda e: self._set_hover(False))

    # ---------------------------------------------------------------- data
    def assign(self, cam_index, cam, url):
        self.cam_index = cam_index
        self.cam = cam
        self.url = url
        # το ζουμ κάθε κάμερας επιβιώνει από αλλαγές διάταξης/ποιότητας
        self.zoom, self.cx, self.cy = self.app.zoom_state.get((cam or {}).get("id"), (1.0, 0.5, 0.5))
        self.last_id = -1
        self.photo = None
        self.cv.itemconfigure(self.img_item, image="")
        name = (cam or {}).get("name", "") if self.app.cfg["show_name"] else ""
        self.cv.itemconfigure(self.name_item, text=name)
        self.cv.itemconfigure(self.name_shadow, text=name)
        if cam is None:
            self.cv.itemconfigure(self.status_item, text=T("Κενή θέση"), fill="#484f58")
            for it in (self.q_bg, self.q_txt, self.m_bg, self.m_txt):
                self.cv.itemconfigure(it, state="hidden")
        elif not url:
            self.cv.itemconfigure(self.status_item, text=T("Δεν έχει οριστεί RTSP διεύθυνση"), fill=WARN)
        else:
            self.cv.itemconfigure(self.status_item, text=T("Σύνδεση…"), fill=DIM)
        self._layout_items()
        self._push_view()

    @property
    def cam_id(self):
        return (self.cam or {}).get("id")

    # ---------------------------------------------------------------- geometry
    def _on_resize(self, e):
        self._layout_items()

    def _layout_items(self):
        cv = self.cv
        w, h = max(cv.winfo_width(), 50), max(cv.winfo_height(), 50)
        cv.coords(self.img_item, w // 2, h // 2)
        cv.coords(self.status_item, w // 2, h // 2)
        cv.itemconfigure(self.status_item, width=max(100, w - 40))
        cv.coords(self.dot, w - 20, 12, w - 10, 22)
        cv.coords(self.q_bg, w - 64, 9, w - 28, 25)
        cv.coords(self.q_txt, w - 46, 17)
        cv.coords(self.m_bg, w - 122, 9, w - 70, 25)
        cv.coords(self.m_txt, w - 96, 17)
        cv.coords(self.alert_txt, w // 2, 46)
        cv.coords(self.zoom_txt, 12, h - 10)
        cv.coords(self.info_txt, 12, h - 28)
        cv.coords(self.clock_txt, w - 12, h - 26)
        cv.coords(self.clock_shadow, w - 11, h - 25)
        # PTZ σταυρός κάτω δεξιά
        r, gap = 14, 30
        cx, cy = w - 56, h - 74
        for (o, t), (_, dx, dy, *_r) in zip(self.ptz_items, PTZ_DIRS):
            x, y = cx + dx * gap, cy + dy * gap
            cv.coords(o, x - r, y - r, x + r, y + r)
            cv.coords(t, x, y)
        self._place_icons()

    def _place_icons(self):
        bbox = self.cv.bbox(self.name_item)
        x = (bbox[2] + 10) if bbox and self.cv.itemcget(self.name_item, "text") else 12
        self.cv.coords(self.icons, x, 13)

    def _image_rect(self):
        w, h = self.cv.winfo_width(), self.cv.winfo_height()
        if self.photo is None:
            return 0, 0, w, h
        pw, ph = self.photo.width(), self.photo.height()
        return (w - pw) / 2, (h - ph) / 2, pw, ph

    def view_rect(self):
        half = 0.5 / self.zoom
        self.cx = min(max(self.cx, half), 1 - half)
        self.cy = min(max(self.cy, half), 1 - half)
        if self.zoom <= 1.0001:
            return (0.0, 0.0, 1.0, 1.0)
        return (self.cx - half, self.cy - half, self.cx + half, self.cy + half)

    def _push_view(self):
        if self.cam_id:
            self.view_rect()   # clamp
            self.app.zoom_state[self.cam_id] = (self.zoom, self.cx, self.cy)
        st = self.app.pool.get(self.url)
        if st is not None:
            st.view_rect = self.view_rect()
            st.target = (max(16, self.cv.winfo_width() - 4), max(16, self.cv.winfo_height() - 4))

    def _on_right(self, e):
        if self.zoom > 1.0001:
            self.reset_zoom()
        elif self.cam is not None:
            self.app.tile_menu(self, e.x_root, e.y_root)

    def reset_zoom(self):
        self.zoom, self.cx, self.cy = 1.0, 0.5, 0.5
        self._push_view()

    # ---------------------------------------------------------------- mouse
    def _on_wheel(self, e):
        if not self.url:
            return
        ix, iy, pw, ph = self._image_rect()
        u = min(max((e.x - ix) / max(pw, 1), 0), 1)
        v = min(max((e.y - iy) / max(ph, 1), 0), 1)
        x0, y0, x1, y1 = self.view_rect()
        st = self.app.pool.get(self.url)
        if self.app.cfg["fill_tile"] and st is not None and st.last_frame is not None:
            x0, y0, x1, y1 = crop_rect(st.last_frame.width, st.last_frame.height, st.target, (x0, y0, x1, y1), True)
        ax, ay = x0 + u * (x1 - x0), y0 + v * (y1 - y0)
        z = self.zoom * (1.25 if e.delta > 0 else 0.8)
        z = min(max(z, 1.0), MAX_ZOOM)
        if abs(z - 1.0) < 0.05:
            z = 1.0
        half = 0.5 / z
        self.zoom = z
        self.cx = ax - u * 2 * half + half
        self.cy = ay - v * 2 * half + half
        self._push_view()

    def _on_press(self, e):
        if self._consumed:
            self._consumed = False
            self._press = None
            return
        self._press = (e.x, e.y, self.cx, self.cy)
        self._mode = None

    def _on_motion(self, e):
        if not self._press:
            return
        px, py, cx0, cy0 = self._press
        dx, dy = e.x - px, e.y - py
        if self._mode is None and abs(dx) + abs(dy) > 6:
            self._mode = "pan" if self.zoom > 1.0001 else ("reorder" if self.cam is not None else "none")
            self.cv.configure(cursor="fleur")
        if self._mode == "pan":
            _, _, pw, ph = self._image_rect()
            self.cx = cx0 - dx / max(pw, 1) / self.zoom
            self.cy = cy0 - dy / max(ph, 1) / self.zoom
            self._push_view()
        elif self._mode == "reorder":
            self.app.reorder_hover(self, e.x_root, e.y_root)

    def _on_release(self, e):
        if self._ptz_active:
            self._ptz_active = False
            self.app.ptz_stop(self.cam)
        if not self._press:
            return
        mode = self._mode
        self._press, self._mode = None, None
        self.cv.configure(cursor="hand2")
        if mode == "reorder":
            self.app.reorder_drop(self, e.x_root, e.y_root)
        elif mode is None:
            if self._click_job:
                self.cv.after_cancel(self._click_job)
            self._click_job = self.cv.after(260, self._single_click)

    def _single_click(self):
        self._click_job = None
        self.app.toggle_select(self)

    def _on_double(self, e):
        if self._click_job:
            self.cv.after_cancel(self._click_job)
            self._click_job = None
        if self._consumed:
            self._consumed = False
            return
        self.app.toggle_single(self)

    def _on_quality(self, e):
        self._consumed = True
        if self.cam is not None:
            self.app.cycle_quality(self.cam)

    def _on_motion_btn(self, e):
        self._consumed = True
        if self.cam is not None:
            self.app.cycle_motion(self.cam)

    def _ptz_press(self, dx, dy):
        self._consumed = True
        if self.cam is not None:
            self._ptz_active = True
            self.app.ptz_start(self.cam, dx, -dy)

    def _set_hover(self, on):
        self.hover = on

    # ---------------------------------------------------------------- render
    def refresh(self, now: float):
        """Εικόνα σε κάθε κύκλο. Κείμενα και κουμπιά 5 φορές το δευτερόλεπτο (με 16 πλαίσια έχει σημασία)."""
        cv, app = self.cv, self.app
        st = app.pool.get(self.url) if self.url else None
        if st is not None:
            tgt = (max(16, cv.winfo_width() - 4), max(16, cv.winfo_height() - 4))
            if st.target != tgt:
                st.target = tgt
            vr = self.view_rect()
            if st.view_rect != vr:
                st.view_rect = vr
            if st.view_id != self.last_id and st.view is not None:
                with st.lock:
                    arr = st.view
                    self.last_id = st.view_id
                img = Image.fromarray(arr)
                if self.photo is None or self.photo.width() != img.width or self.photo.height() != img.height:
                    self.photo = ImageTk.PhotoImage(img)
                    cv.itemconfigure(self.img_item, image=self.photo)
                else:
                    self.photo.paste(img)
        if now < self._next_ov and self.hover == self._ov_hover:
            return
        self._next_ov, self._ov_hover = now + 0.2, self.hover
        self._overlay(now, st)

    def _overlay(self, now, st):
        cv, app, cfg = self.cv, self.app, self.app.cfg
        cam = self.cam
        ptz = cam is not None and bool(cam.get("ptz")) and self.hover and cfg["show_ptz"]
        for o, t in self.ptz_items:
            cv.itemconfigure(o, state="normal" if ptz else "hidden")
            cv.itemconfigure(t, state="normal" if ptz else "hidden")
        if cam is None:
            cv.itemconfigure(self.dot, state="hidden")
            return
        q = cam.get("quality", "auto")
        s = "normal" if cfg["show_quality_btn"] else "hidden"
        cv.itemconfigure(self.q_txt, text=q.upper(), fill=OK if q == "hd" else (FG if q == "auto" else WARN), state=s)
        cv.itemconfigure(self.q_bg, state=s)
        ml = cam.get("motion", "off")
        s = "normal" if cfg["show_motion_btn"] else "hidden"
        on = app.motion_on(cam)
        cv.itemconfigure(self.m_txt, text=MOTION_LABEL[ml], fill=WARN if on else DIM, state=s)
        cv.itemconfigure(self.m_bg, state=s)
        icons = []
        if app.selected_id == self.cam_id:
            icons.append("🔇" if (app.audio.muted or app.audio_unavailable) else "🔊")
        rec = app.recordings.get(self.cam_id)
        auto = app.auto.get(self.cam_id)
        if rec:
            icons.append(f"⏺ REC {rec.elapsed}")
        elif auto:
            icons.append(T("⏺ ΚΙΝ") if auto["kind"] == "motion" else "⏺ 24/7")
        cv.itemconfigure(self.icons, text="   ".join(icons), fill=BAD if rec or auto else FG)
        self._place_icons()
        cv.itemconfigure(self.zoom_txt, text=T("🔍 {0:.1f}×  (δεξί κλικ: επαναφορά)").format(self.zoom) if self.zoom > 1.0001 else "")
        clock = ""
        if cfg["show_clock"]:
            try:
                clock = time.strftime(cfg["clock_format"])
            except ValueError:
                clock = time.strftime("%H:%M:%S")
        cv.itemconfigure(self.clock_txt, text=clock)
        cv.itemconfigure(self.clock_shadow, text=clock)
        if st is None:
            cv.itemconfigure(self.dot, state="hidden")
            return
        live = st.last_frame_t and now - st.last_frame_t < 3
        dot = "normal" if cfg["show_dot"] else "hidden"
        if live:
            cv.itemconfigure(self.status_item, text="")
            cv.itemconfigure(self.dot, fill=OK, state=dot)
        else:
            msg = st.status or T("Αναμονή εικόνας…")
            cv.itemconfigure(self.status_item, text=msg, fill=WARN if self.photo else DIM)
            bad = any(k in msg for k in (T("Δεν"), T("Χάθηκε"), T("Λάθος"), T("αρνήθηκε"), "Cannot", "not found"))
            cv.itemconfigure(self.dot, fill=BAD if bad else WARN, state=dot)
        last = app.mstate.get(self.cam_id, {}).get("last", 0.0) if on else 0.0
        stamp = time.strftime("%H:%M:%S", time.localtime(last)) if last else ""
        if last and now - last < 3 and cfg["motion_flash"]:
            cv.configure(highlightthickness=4, highlightbackground=BAD if int(now * 3) % 2 == 0 else "#7a1520")
            cv.itemconfigure(self.alert_txt, fill=BAD, text=T("⚠ ΚΙΝΗΣΗ ") + stamp)
            self._alert_on = True
        else:
            if self._alert_on:
                self._alert_on = False
                cv.configure(highlightthickness=2)
                self.set_selected(app.selected_id == self.cam_id)
            show = last and cfg["motion_last"] and now - last < 600
            cv.itemconfigure(self.alert_txt, fill=DIM, text=T("τελευταία κίνηση ") + stamp if show else "")
        cv.itemconfigure(self.info_txt, text=f"{st.resolution} · {st.fps:.0f} fps · {st.info}"
                         if self.hover and live and cfg["show_info"] else "")
        cv.tag_raise(self.status_item)
        for it in (self.name_shadow, self.name_item, self.icons, self.dot, self.q_bg, self.q_txt, self.zoom_txt,
                   self.m_bg, self.m_txt, self.alert_txt, self.info_txt, self.clock_shadow, self.clock_txt):
            cv.tag_raise(it)
        for o, t in self.ptz_items:
            cv.tag_raise(o)
            cv.tag_raise(t)

    def set_selected(self, sel: bool):
        self.cv.configure(highlightbackground=ACCENT if sel else BG)

    def set_drop_target(self, on: bool):
        self.cv.configure(highlightbackground=WARN if on else (ACCENT if self.app.selected_id == self.cam_id
                                                              and self.cam_id else BG))


# ====================================================================== app

class App(Monitor):
    def __init__(self, root: tk.Tk):
        self.root = root
        self.cfg = load_config()
        self.audio = AudioOut()
        self.audio.volume = (self.cfg.get("volume", 70) / 100) ** 2
        self.audio.muted = bool(self.cfg.get("muted"))
        self.audio_unavailable = False
        self.pool = StreamPool(self.audio)
        self.library = Library(self.cfg)
        self.hidden = False
        self.quitting = False
        self.notify_cam = None
        self.presets: dict[str, list] = {}
        self.lib_win = None
        self.view: list[dict] = []
        self.tiles: list[Tile] = []
        self.selected_id: str | None = None
        self.single_return: tuple[str, int] | None = None
        self.fullscreen = False
        self.recordings: dict = {}
        self.rec_urls: dict[str, str] = {}
        self.zoom_state: dict[str, tuple[float, float, float]] = {}
        self.cycle_on = False
        self.next_cycle = 0.0
        self._drop_tile: Tile | None = None
        self._onvif_cache: dict[str, onvif.OnvifPro] = {}
        self._ptz_q: queue.Queue = queue.Queue()
        self._ui_q: queue.Queue = queue.Queue()
        threading.Thread(target=self._ptz_worker, daemon=True).start()
        self.init_monitor()
        self.tray = winsys.Tray(os.path.join(RES_DIR, "assets", "veagle.ico"), lambda cmd: self._ui_q.put(("tray", None, cmd)))

        root.title(APP_NAME)
        root.configure(bg=BG)
        root.minsize(760, 440)
        try:
            root.geometry(self.cfg.get("geometry") or "1280x780")
        except tk.TclError:
            root.geometry("1280x780")
        self.images = {}
        icon = asset("icon-512.png", 64)
        if icon:
            self.images["icon"] = ImageTk.PhotoImage(icon)
            root.iconphoto(True, self.images["icon"])
        for key, name, h in (("eagle_sm", "eagle-white.png", 28), ("eagle_lg", "eagle-white.png", 120),
                             ("wordmark", "veagle-systems-dark.png", 90)):
            img = asset(name, h)
            if img:
                self.images[key] = ImageTk.PhotoImage(img)
        setup_style(root)

        self.bar = tk.Frame(root, bg=PANEL, height=48)
        self.bar.pack(side="top", fill="x")
        self.vol = tk.DoubleVar(value=self.cfg.get("volume", 70))
        self.build_bar()

        # ---- wall
        self.wall = tk.Frame(root, bg=BG)
        self.wall.pack(side="top", fill="both", expand=True, padx=4, pady=4)

        self.toast = tk.Label(root, text="", bg=LINE, fg=FG, font=("Segoe UI", 10), padx=14, pady=6)
        self._toast_job = None

        # Πλήκτρα με βάση τη φυσική θέση (keycode), ώστε να δουλεύουν και με ελληνικό πληκτρολόγιο.
        root.bind("<Key>", self.on_key)
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        root.attributes("-topmost", self.cfg["on_top"])
        winsys.keep_awake(self.cfg["keep_awake"])
        self.build_wall()
        self.probe_ptz_all()
        if self.cfg["start_minimized"] and self.tray.ok:
            self.hide_to_tray()
        elif self.cfg["start_fullscreen"]:
            root.after(300, self.toggle_fullscreen)
        if self.cfg["cycle_start"] and self.cams:
            self.toggle_cycle()
        self.tick()

    # ---------------------------------------------------------------- γραμμή εργαλείων (από τις ρυθμίσεις)
    def build_bar(self):
        for w in self.bar.winfo_children():
            w.destroy()
        cfg, P = self.cfg, 7
        brand = tk.Frame(self.bar, bg=PANEL, cursor="hand2")
        brand.pack(side="left", padx=(12, 14))
        if "eagle_sm" in self.images:
            tk.Label(brand, image=self.images["eagle_sm"], bg=PANEL).pack(side="left", padx=(0, 8))
        tk.Label(brand, text="VEAGLE", fg=FG, bg=PANEL, font=("Segoe UI Black", 12)).pack(side="left")
        tk.Label(brand, text=" " + PRODUCT, fg=ACCENT, bg=PANEL, font=("Segoe UI Semibold", 12)).pack(side="left")
        for w in (brand, *brand.winfo_children()):
            w.bind("<Button-1>", lambda e: AboutDialog(self))

        def btn(text, cmd, tip=None, side="left", bg=PANEL2, padx=(1, 1), **kw):
            b = flat_button(self.bar, text, cmd, bg=bg, padx=kw.pop("px", P), **kw)
            b.pack(side=side, padx=padx, pady=8)
            if tip:
                tooltip(b, tip)
            return b

        self.layout_btns = {}
        for key in LAYOUTS:
            if cfg["lay_" + key]:
                tip = T("Δική μου: {0}×{1}").format(cfg['custom_rows'], cfg['custom_cols']) if key == "custom" else None
                self.layout_btns[key] = btn(LAYOUT_LABEL[key], lambda k=key: self.set_layout(k), tip, width=3)
        self.page_lbl = tk.Label(self.bar, text="", fg=DIM, bg=PANEL, font=("Segoe UI", 9), width=11)
        self.cycle_btn = None
        if cfg["bar_pages"]:
            tk.Frame(self.bar, bg=LINE, width=1).pack(side="left", fill="y", padx=8, pady=10)
            btn("◀", lambda: self.change_page(-1), width=1)
            self.page_lbl.pack(side="left")
            btn("▶", lambda: self.change_page(1), width=1)
            self.cycle_btn = btn("⟳", self.toggle_cycle,
                                 lambda: T("Αυτόματη εναλλαγή κάθε {0} δευτ.").format(self.cfg['cycle_seconds']), padx=(4, 1), width=1)
            set_button_bg(self.cycle_btn, ACCENT if self.cycle_on else PANEL2)
        groups = self.groups()
        if groups:
            opts = {"": T("Όλες οι κάμερες"), **{g: g for g in groups}}
            combo(self.bar, opts, cfg.get("group", ""), self.set_group, width=15).pack(side="left", padx=8)

        if cfg["bar_site"]:
            site = tk.Label(self.bar, text="ferelis.gr", fg=DIM, bg=PANEL, font=("Segoe UI", 9, "underline"), cursor="hand2")
            site.pack(side="right", padx=(4, 12))
            site.bind("<Button-1>", open_site)
        btn("ⓘ", lambda: AboutDialog(self), T("Σχετικά"), "right", width=1)
        btn("⛶", self.toggle_fullscreen, T("Πλήρης οθόνη"), "right", width=1)
        if cfg["bar_snap"]:
            btn("📷", self.snapshot, T("Στιγμιότυπο επιλεγμένης κάμερας"), "right", width=1)
        self.rec_btn = btn("⏺", self.toggle_record, T("Εγγραφή επιλεγμένης κάμερας"), "right", width=1) if cfg["bar_rec"] else None
        self._rec_state = None
        if cfg["bar_library"]:
            btn("🎞", self.open_library, T("Βιβλιοθήκη εγγραφών"), "right", width=1)
        self.mute_btn = None
        if cfg["bar_volume"]:
            vol = ttk.Scale(self.bar, from_=0, to=100, orient="horizontal", length=70, variable=self.vol,
                            command=self._on_volume, style="Vol.Horizontal.TScale")
            vol.pack(side="right", padx=(0, 8), pady=8)
            tooltip(vol, lambda: T("Ένταση {0}%").format(int(self.vol.get())))
            self.mute_btn = btn("🔊", self.toggle_mute, T("Σίγαση / ήχος — παίζει η επιλεγμένη κάμερα"), "right",
                                padx=(8, 2), width=1)
            self._update_mute_btn()
        btn(T("⚙ Ρυθμίσεις"), self.open_settings, side="right", px=10)
        btn(T("📹 Κάμερες"), self.open_manager, side="right", bg=ACCENT, px=10)
        self.bar.update_idletasks()
        self.root.minsize(min(self.bar.winfo_reqwidth(), self.root.winfo_screenwidth() - 40), 440)

    # ---------------------------------------------------------------- ομάδες
    def groups(self):
        return sorted({c.get("group", "").strip() for c in self.cams} - {""})

    def set_group(self, g):
        self.cfg["group"], self.cfg["page"] = g, 0
        self.single_return = self.popup = None
        self.build_wall()
        save_config(self.cfg)
        self.root.focus_set()

    # ---------------------------------------------------------------- keys
    def on_key(self, e):
        if e.widget.winfo_toplevel() is not self.root:
            return
        code = e.keycode + 0x30 - 0x60 if 0x60 <= e.keycode <= 0x69 else e.keycode     # αριθμητικό → κανονικά νούμερα
        if code == 0x1B:
            if self.fullscreen:
                self.toggle_fullscreen()
            return
        acts = {"prev": lambda: self.change_page(-1), "next": lambda: self.change_page(1), "full": self.toggle_fullscreen,
                "snap": self.snapshot, "rec": self.toggle_record, "mute": self.toggle_mute, "cycle": self.toggle_cycle,
                "library": self.open_library, "settings": self.open_settings, "motion": self.toggle_motion_all}
        for name, fn in acts.items():
            if self.cfg["k_" + name] == code:
                fn()
                return
        for key in LAYOUTS:
            if self.cfg["k_" + key] == code:
                self.set_layout(key)
                return

    # ---------------------------------------------------------------- layout
    @property
    def cams(self) -> list[dict]:
        return self.cfg["cameras"]

    def cam_by_id(self, cid) -> dict | None:
        return next((c for c in self.cams if c.get("id") == cid), None)

    def per_page(self) -> int:
        return len(LAYOUTS[self.cfg["layout"]][2])

    def pages(self) -> int:
        return max(1, -(-len(self.view) // self.per_page()))

    @staticmethod
    def full_url(cam: dict, which: str) -> str:
        return onvif.with_credentials((cam.get(which) or "").strip(), cam.get("user", ""), cam.get("password", ""))

    def url_for(self, cam: dict, layout: str) -> str:
        q = cam.get("quality", "auto")
        use_sub = bool(cam.get("sub")) and (q == "sd" or (q == "auto" and layout != "1x1" and self.cfg["use_sub"]))
        return self.full_url(cam, "sub" if use_sub else "main")

    def build_wall(self):
        for t in self.tiles:
            t.cv.destroy()
        self.tiles = []
        for w in self.wall.winfo_children():
            w.destroy()
        for i in range(6):
            self.wall.grid_rowconfigure(i, weight=0, uniform="")
            self.wall.grid_columnconfigure(i, weight=0, uniform="")

        layout = self.cfg["layout"]
        for k, b in self.layout_btns.items():
            set_button_bg(b, ACCENT if k == layout else PANEL2)
        if self.cfg.get("group") not in self.groups():
            self.cfg["group"] = ""
        g = self.cfg["group"]
        self.view = [c for c in self.cams if not c.get("hidden") and (not g or c.get("group", "").strip() == g)]
        self.cfg["page"] = min(max(0, self.cfg.get("page", 0)), self.pages() - 1)

        if not self.cams:
            self.sync_streams()
            box = tk.Frame(self.wall, bg=BG)
            box.place(relx=0.5, rely=0.45, anchor="center")
            if "eagle_lg" in self.images:
                tk.Label(box, image=self.images["eagle_lg"], bg=BG).pack(pady=(0, 18))
            tk.Label(box, text=T("Δεν υπάρχουν κάμερες ακόμα"), fg=FG, bg=BG, font=("Segoe UI Semibold", 16)).pack()
            tk.Label(box, text=T("Πρόσθεσε τις κάμερες του σπιτιού: αυτόματη αναζήτηση ONVIF ή RTSP διεύθυνση."),
                     fg=DIM, bg=BG, font=("Segoe UI", 10)).pack(pady=(6, 14))
            flat_button(box, T("⚙  Προσθήκη καμερών"), self.open_manager, bg=ACCENT).pack()
            flat_button(box, T("⇩  Φέρε τις κάμερες από το Veagle Argos"), self.import_argos).pack(pady=(8, 0))
            link = tk.Label(box, text=BRAND, fg=DIM, bg=BG, font=("Segoe UI", 9), cursor="hand2")
            link.pack(pady=(28, 0))
            link.bind("<Button-1>", open_site)
            self.page_lbl.configure(text="")
            return

        rows, cols, cells = LAYOUTS[layout]
        for r in range(rows):
            self.wall.grid_rowconfigure(r, weight=1, uniform="r")
        for c in range(cols):
            self.wall.grid_columnconfigure(c, weight=1, uniform="c")

        start = self.cfg["page"] * self.per_page()
        assignments = []
        for slot in range(len(cells)):
            idx = start + slot
            if idx < len(self.view):
                cam = self.view[idx]
                url = self.url_for(cam, layout)
                assignments.append((idx, cam, url))
            else:
                assignments.append((None, None, ""))
        gap = self.cfg["tile_gap"]
        for slot, (idx, cam, url) in enumerate(assignments):
            t = Tile(self, self.wall, slot)
            r, c, rs, cs = cells[slot]
            t.cv.grid(row=r, column=c, rowspan=rs, columnspan=cs, sticky="nsew", padx=gap, pady=gap)
            t.assign(idx, cam, url)
            self.tiles.append(t)
        self.sync_streams()
        for t in self.tiles:
            t._push_view()
        self.refresh_selection()

        what = T("Κάμερα") if layout == "1x1" else T("Σελίδα")
        self.page_lbl.configure(text=f"{what} {self.cfg['page'] + 1}/{self.pages()}")

    def refresh_selection(self):
        for t in self.tiles:
            t.set_selected(t.cam_id is not None and t.cam_id == self.selected_id)
        self.apply_audio()

    def set_layout(self, key: str):
        self.single_return = self.popup = None
        if key == self.cfg["layout"]:
            return
        # κράτα ορατή την επιλεγμένη κάμερα
        sel = next((i for i, c in enumerate(self.view) if c.get("id") == self.selected_id), None)
        if sel is None:
            sel = self.cfg["page"] * self.per_page()
        self.cfg["layout"] = key
        self.cfg["page"] = sel // self.per_page()
        self.build_wall()
        save_config(self.cfg)

    def change_page(self, d: int, from_cycle=False):
        if not self.cams:
            return
        if not from_cycle:
            self.single_return = self.popup = None
            self.next_cycle = time.time() + self.cfg.get("cycle_seconds", 10)
        self.cfg["page"] = (self.cfg["page"] + d) % self.pages()
        self.build_wall()

    def toggle_select(self, tile: Tile):
        if tile.cam is None:
            return
        self.selected_id = None if self.selected_id == tile.cam_id else tile.cam_id
        self.refresh_selection()
        if self.selected_id:
            st = self.pool.get(tile.url)
            if st is not None and st.has_audio is False:
                self.show_toast(T("Αυτή η κάμερα δεν στέλνει ήχο (έλεγξε ότι το μικρόφωνο είναι ενεργό)"))

    def apply_audio(self):
        """Ήχος μόνο από την επιλεγμένη κάμερα, από τη ροή που φαίνεται."""
        target = None
        for t in self.tiles:
            if t.cam_id and t.cam_id == self.selected_id:
                target = self.pool.get(t.url)
                break
        for st in self.pool.streams.values():
            st.audio_on = st is target
        if not self.audio.set_source(target):
            if not self.audio_unavailable:
                self.show_toast(self.audio.error or T("Ο ήχος δεν είναι διαθέσιμος"))
            self.audio_unavailable = True

    def toggle_single(self, tile: Tile):
        if tile.cam_index is None:
            return
        if self.cfg["layout"] == "1x1":
            if self.popup:
                self.close_popup()
            elif self.single_return:
                layout, page = self.single_return
                self.single_return = None
                self.cfg["layout"], self.cfg["page"] = layout, page
                self.build_wall()
            return
        self.single_return = (self.cfg["layout"], self.cfg["page"])
        self.cfg["layout"] = "1x1"
        self.cfg["page"] = tile.cam_index
        self.build_wall()

    def cycle_quality(self, cam: dict):
        q = cam.get("quality", "auto")
        nq = QUALITIES[(QUALITIES.index(q) + 1) % len(QUALITIES)]
        if nq in ("hd", "sd") and not cam.get("sub"):
            nq = "auto"
            self.show_toast(T("Αυτή η κάμερα έχει μόνο μία ροή (δεν έχει οριστεί SD)"))
        cam["quality"] = nq
        save_config(self.cfg)
        self.build_wall()
        self.show_toast({"auto": T("AUTO: SD στο πλέγμα, HD στο 1×1"), "hd": T("Πάντα HD (υψηλή ανάλυση)"),
                         "sd": T("Πάντα SD (ελαφριά ροή)")}[nq] + f" — {cam.get('name', '')}", 2500)

    def cycle_motion(self, cam: dict):
        m = cam.get("motion", "off")
        nm = MOTION_LEVELS[(MOTION_LEVELS.index(m) + 1) % len(MOTION_LEVELS)] if m in MOTION_LEVELS else "low"
        cam["motion"] = nm
        save_config(self.cfg)
        self.sync_streams()
        self.show_toast({"off": T("Ανίχνευση κίνησης: κλειστή"), "low": T("Ανίχνευση κίνησης: χαμηλή ευαισθησία"),
                         "med": T("Ανίχνευση κίνησης: μεσαία ευαισθησία"), "high": T("Ανίχνευση κίνησης: υψηλή ευαισθησία")}[nm]
                        + f" — {cam.get('name', '')}", 2500)

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)
        if self.fullscreen:
            self.bar.pack_forget()
            self.show_toast(T("Πλήρης οθόνη — Esc για έξοδο"))
        else:
            self.bar.pack(side="top", fill="x", before=self.wall)

    def toggle_cycle(self):
        if not self.cams:
            return
        self.cycle_on = not self.cycle_on
        if self.cycle_btn:
            set_button_bg(self.cycle_btn, ACCENT if self.cycle_on else PANEL2)
        if self.cycle_on:
            self.next_cycle = time.time() + self.cfg.get("cycle_seconds", 10)
            if self.pages() == 1:
                self.show_toast(T("Όλες οι κάμερες χωράνε σε μία σελίδα — διάλεξε 1×1 ή 1×2 για εναλλαγή"))
            else:
                self.show_toast(T("Αυτόματη εναλλαγή κάθε {0} δευτ.").format(self.cfg.get('cycle_seconds', 10)))

    # ---------------------------------------------------------------- reorder
    def _tile_at(self, x_root, y_root) -> Tile | None:
        w = self.root.winfo_containing(x_root, y_root)
        return next((t for t in self.tiles if t.cv is w), None)

    def reorder_hover(self, src: Tile, x_root, y_root):
        t = self._tile_at(x_root, y_root)
        t = t if t is not src else None
        if t is not self._drop_tile:
            if self._drop_tile:
                self._drop_tile.set_drop_target(False)
            if t:
                t.set_drop_target(True)
            self._drop_tile = t

    def reorder_drop(self, src: Tile, x_root, y_root):
        if self._drop_tile:
            self._drop_tile.set_drop_target(False)
            self._drop_tile = None
        dst = self._tile_at(x_root, y_root)
        if dst is None or dst is src or src.cam_index is None:
            return
        c = self.cams
        i = c.index(src.cam)
        j = c.index(dst.cam if dst.cam is not None else self.view[-1])
        c[i], c[j] = c[j], c[i]
        save_config(self.cfg)
        self.build_wall()
        self.show_toast(T("Άλλαξε η σειρά των καμερών"), 1800)

    # ---------------------------------------------------------------- volume
    def _on_volume(self, _=None):
        v = float(self.vol.get())
        self.cfg["volume"] = int(v)
        self.audio.volume = (v / 100) ** 2
        if v > 0 and self.audio.muted:
            self.audio.muted = False
            self.cfg["muted"] = False
            self._update_mute_btn()

    def toggle_mute(self):
        self.audio.muted = not self.audio.muted
        self.cfg["muted"] = self.audio.muted
        self._update_mute_btn()

    def _update_mute_btn(self):
        if self.mute_btn:
            self.mute_btn.configure(text="🔇" if self.audio.muted else "🔊")

    # ---------------------------------------------------------------- PTZ
    def _onvif_for(self, cam) -> onvif.OnvifPro:
        key = f"{cam.get('address')}|{cam.get('user')}|{cam.get('password')}"
        oc = self._onvif_cache.get(key)
        if oc is None:
            oc = self._onvif_cache[key] = onvif.OnvifPro(cam["address"], cam.get("user", ""), cam.get("password", ""))
            oc.sync_time()
        return oc

    def probe_ptz_all(self):
        for cam in self.cams:
            if cam.get("address") and cam.get("sub") and not cam.get("sub_checked"):
                self._ptz_q.put(("sub", cam, cam["sub"], 0))
            if cam.get("address") and "ptz" not in cam:
                self._ptz_q.put(("probe", cam, 0, 0))
            elif cam.get("ptz"):
                self._ptz_q.put(("presets", cam, 0, 0))

    def ptz_start(self, cam, x, y):
        if cam.get("ptz"):
            self._ptz_q.put(("move", cam, x * 0.5, y * 0.5))

    def ptz_stop(self, cam):
        if cam and cam.get("ptz"):
            self._ptz_q.put(("stop", cam, 0, 0))

    def _ptz_worker(self):
        while True:
            op, cam, x, y = self._ptz_q.get()
            try:
                if op == "probe":
                    info = self._onvif_for(cam).ptz_info()
                    self._ui_q.put(("ptz_info", cam, info or False))
                    if info:
                        self._ui_q.put(("presets", cam, self._onvif_for(cam).presets(info)))
                    continue
                if op == "sub":
                    self._ui_q.put(("sub", cam, (x, self._onvif_for(cam).light_sub(x))))
                    continue
                info = cam["ptz"]
                oc = self._onvif_for(cam)
                if op == "presets":
                    self._ui_q.put(("presets", cam, oc.presets(info)))
                elif op == "goto":
                    oc.goto_preset(info, x)
                elif op == "move":
                    oc.ptz_move(info["xaddr"], info["token"], x, y)
                else:
                    oc.ptz_stop(info["xaddr"], info["token"])
            except Exception as e:  # noqa: BLE001
                if op not in ("probe", "presets", "sub"):
                    self._ui_q.put(("toast", None, f"PTZ: {e}"))

    # ---------------------------------------------------------------- loop
    def tick(self):
        now = time.time()
        while True:
            try:
                kind, cam, val = self._ui_q.get_nowait()
            except queue.Empty:
                break
            if kind == "toast":
                self.show_toast(val)
            elif kind == "ptz_info" and cam in self.cams:
                cam["ptz"] = val
                save_config(self.cfg)
            elif kind == "sub" and cam in self.cams and cam.get("sub") == val[0]:
                cam["sub_checked"] = True
                if val[1]:
                    cam["sub"] = val[1]          # ίδια κάμερα, πολύ ελαφρύτερη ροή
                    self.build_wall()
                save_config(self.cfg)
            elif kind == "presets":
                self.presets[cam["id"]] = val
            elif kind == "tray":
                self.on_tray(val)
        if self.quitting:
            return
        if not self.hidden:
            for t in self.tiles:
                t.refresh(now)
        try:
            self.monitor(now)
        except Exception:  # ένα λάθος στον έλεγχο δεν πρέπει να παγώσει την εικόνα
            traceback.print_exc()
        # εγγραφές
        for cid, rec in list(self.recordings.items()):
            if rec.error and rec.closed:
                self.show_toast(T("Η εγγραφή σταμάτησε: {0}").format(rec.error))
                self.stop_record(cid)
        # το κουμπί κοκκινίζει όσο γράφει κάποια κάμερα (ο χρόνος φαίνεται πάνω στο πλαίσιο)
        recording = bool(self.recordings)
        if self.rec_btn and recording != self._rec_state:
            self._rec_state = recording
            set_button_bg(self.rec_btn, ACCENT if recording else PANEL2)
        if self.cycle_on and now >= self.next_cycle and not self.popup:
            self.next_cycle = now + self.cfg.get("cycle_seconds", 10)
            if self.pages() > 1:
                self.change_page(1, from_cycle=True)
        self.pool.reap()
        self.root.after(30, self.tick)

    def show_toast(self, text: str, ms=3500):
        self.toast.configure(text=text)
        self.toast.place(relx=0.5, rely=1.0, y=-24, anchor="s")
        self.toast.lift()
        if self._toast_job:
            self.root.after_cancel(self._toast_job)
        self._toast_job = self.root.after(ms, self.toast.place_forget)

    # ---------------------------------------------------------------- actions
    def _target_cam(self) -> dict | None:
        cam = self.cam_by_id(self.selected_id) if self.selected_id else None
        if cam is None and len(self.tiles) == 1:
            cam = self.tiles[0].cam
        if cam is None:
            self.show_toast(T("Κάνε πρώτα κλικ σε μια κάμερα για να την επιλέξεις"))
        return cam

    def snapshot(self, cam=None):
        cam = cam or self._target_cam()
        if cam is None:
            return
        path, err = self.save_snapshot(cam, "snap")
        self.show_toast(T("Αποθηκεύτηκε: {0}").format(os.path.basename(path)) if path else err)

    def save_snapshot(self, cam, kind):
        """(διαδρομή, None) ή (None, μήνυμα). Από την πιο μεγάλη ροή που έχει τώρα εικόνα."""
        best = None
        for which in ("main", "sub"):
            st = self.pool.get(self.full_url(cam, which))
            if st is not None and st.last_frame is not None and time.time() - st.last_frame_t < 5:
                best = st
                break
        if best is None:
            return None, T("Δεν υπάρχει ακόμα εικόνα από αυτή την κάμερα")
        try:
            path = media_path(self.cfg, "snap", cam.get("name"), "_motion" if kind == "motion_snap" else "", ".jpg")
            best.snapshot_image().save(path, quality=self.cfg["snap_quality"])
        except OSError as e:
            return None, T("Αποτυχία αποθήκευσης: {0}").format(e)
        self.library.add(path, kind, cam, time.time(), time.time())
        return path, None

    def toggle_record(self, cam=None):
        cam = cam or self._target_cam()
        if cam is None:
            return
        cid = cam["id"]
        if cid in self.recordings:
            self.stop_record(cid)
            return
        url = self.rec_url(cam)
        if not url:
            return
        rec = self.make_recorder(cam, "manual")
        self.recordings[cid] = rec
        self.rec_urls[cid] = url
        self.sync_streams()
        self.pool.get(url).attach(rec)
        self.show_toast(T("⏺ Εγγραφή: {0}").format(cam.get('name')))

    def stop_record(self, cid):
        rec = self.recordings.pop(cid, None)
        url = self.rec_urls.pop(cid, None)
        if rec is None:
            return
        st = self.pool.get(url) if url else None
        if st is not None:
            st.detach(rec)
        threading.Thread(target=rec.close, daemon=True).start()
        self.sync_streams()
        if rec.files and not rec.error:
            self.show_toast(T("Η εγγραφή σταμάτησε ({0}) — {1}").format(rec.elapsed, os.path.basename(rec.files[-1])))

    def stop_all_records(self):
        for cid in list(self.recordings):
            self.stop_record(cid)

    def open_manager(self):
        ManagerDialog(self)

    def open_settings(self):
        SettingsDialog(self)

    def open_library(self, cam=None):
        if self.lib_win is not None and self.lib_win.winfo_exists():
            self.lib_win.deiconify()
            self.lib_win.lift()
            self.lib_win.reload()
        else:
            self.lib_win = LibraryWindow(self)
        if cam is not None:
            self.lib_win.filter_cam(cam)

    def import_argos(self, parent=None):
        """Αντιγράφει τις κάμερες από το απλό Argos. Εκείνο δεν αλλάζει."""
        parent = parent or self.root
        guess = next((d for d in (os.path.join(os.path.dirname(DATA_DIR), "VeagleArgos"), DATA_DIR) if
                      os.path.isfile(os.path.join(d, "argos_config.json"))), DATA_DIR)
        path = filedialog.askopenfilename(parent=parent, title=T("Διάλεξε το argos_config.json"), initialdir=guess,
                                          initialfile="argos_config.json", filetypes=[(T("Ρυθμίσεις Argos"), "*.json")])
        if path:
            self.import_cameras(path, parent)

    def import_cameras(self, path, parent=None):
        try:
            new = cameras_from_argos(path)
        except Exception:  # noqa: BLE001
            messagebox.showerror(APP_NAME, T("Δεν διαβάστηκε το αρχείο. Διάλεξε το argos_config.json του Veagle Argos."),
                                 parent=parent or self.root)
            return 0
        have = {(c.get("main"), c.get("sub")) for c in self.cams}
        ids = {c["id"] for c in self.cams}
        new = [c for c in new if (c.get("main"), c.get("sub")) not in have]
        for c in new:
            if c["id"] in ids:
                c["id"] = uuid.uuid4().hex[:8]
        self.cams.extend(new)
        self.cameras_changed()
        self.show_toast(T("Προστέθηκαν {0} κάμερες από το Veagle Argos").format(len(new)) if new else T("Υπάρχουν ήδη όλες"))
        return len(new)

    # ---------------------------------------------------------------- μενού δεξιού κλικ
    def tile_menu(self, tile, x, y):
        cam = tile.cam
        kw = dict(tearoff=0, bg=PANEL2, fg=FG, activebackground=ACCENT, activeforeground="white", bd=0,
                  selectcolor=FG, font=("Segoe UI", 10))
        m = tk.Menu(self.root, **kw)
        self._menu_vars = []

        def radio(menu, options, cur, fn):
            v = tk.StringVar(value=cur)
            self._menu_vars.append(v)
            for k, label in options.items():
                menu.add_radiobutton(label=label, value=k, variable=v, command=lambda k=k: fn(k))

        def put(key, v):
            cam[key] = v
            save_config(self.cfg)
            self.build_wall()
        m.add_command(label=T("📷  Στιγμιότυπο"), command=lambda: self.snapshot(cam))
        m.add_command(label=T("⏹  Τέλος εγγραφής") if cam["id"] in self.recordings else T("⏺  Εγγραφή"),
                      command=lambda: self.toggle_record(cam))
        m.add_command(label=T("🎞  Εγγραφές αυτής της κάμερας"), command=lambda: self.open_library(cam))
        m.add_separator()
        sub = tk.Menu(m, **kw)
        radio(sub, {"off": T("Κλειστή"), "low": T("Χαμηλή ευαισθησία"), "med": T("Μεσαία"), "high": T("Υψηλή")}, cam["motion"], lambda k: put("motion", k))
        m.add_cascade(label=T("Κίνηση"), menu=sub)
        sub = tk.Menu(m, **kw)
        radio(sub, {"auto": "AUTO", "hd": "HD", "sd": "SD"}, cam["quality"], lambda k: put("quality", k))
        m.add_cascade(label=T("Ποιότητα"), menu=sub)
        if self.presets.get(cam["id"]):
            sub = tk.Menu(m, **kw)
            for tok, name in self.presets[cam["id"]]:
                sub.add_command(label=name, command=lambda tok=tok: self._ptz_q.put(("goto", cam, tok, 0)))
            m.add_cascade(label=T("Θέσεις"), menu=sub)
        m.add_separator()
        m.add_command(label=T("▦  Περιοχές κίνησης…"), command=lambda: ZoneDialog(self, cam))
        m.add_command(label=T("🎛  Ρυθμίσεις της συσκευής…"), command=lambda: DeviceDialog(self, cam))
        m.add_command(label=T("✎  Επιλογές κάμερας…"), command=lambda: self.edit_camera(cam))
        try:
            m.tk_popup(x, y)
        finally:
            m.grab_release()

    def edit_camera(self, cam, parent=None, after=None):
        old = {k: cam.get(k) for k in CONN_KEYS}

        def done(new):
            i = next((i for i, c in enumerate(self.cams) if c["id"] == new["id"]), None)
            if i is None:
                return
            self.cams[i] = new
            self.cameras_changed(any((old[k] or "") != (new.get(k) or "") for k in CONN_KEYS))
            if after:
                after(i)
        CameraDialog(parent or self.root, dict(cam), done)

    def toggle_motion_all(self):
        self.cfg["motion_enabled"] = not self.cfg["motion_enabled"]
        save_config(self.cfg)
        self.sync_streams()
        self.show_toast(T("Λειτουργίες κίνησης: ενεργές") if self.cfg["motion_enabled"] else T("Λειτουργίες κίνησης: σε παύση"))

    # ---------------------------------------------------------------- ρυθμίσεις → εφαρμογή
    def apply_setting(self, key):
        normalize(self.cfg)
        err = save_config(self.cfg)
        if err:
            self.show_toast(T("Δεν αποθηκεύτηκαν οι ρυθμίσεις: {0}").format(err))
        if key == "autostart":
            err = winsys.set_autostart(self.cfg["autostart"])
            if err:
                self.show_toast(T("Δεν άλλαξε η αυτόματη εκκίνηση: {0}").format(err))
        if key in ("on_top", None):
            self.root.attributes("-topmost", self.cfg["on_top"])
        if key in ("keep_awake", None):
            winsys.keep_awake(self.cfg["keep_awake"])
        if key is None or key.startswith(("lay_", "bar_", "custom_")):
            self.build_bar()
        if key in ("rtsp_transport", None):
            self.restart_streams()
        if key in ("min_free_gb", "rec_dir", None):
            self._next_space = 0
        if key is None or key.startswith("custom_") or key in ("show_name", "name_size", "tile_gap", "use_sub", "fill_tile",
                                                               "rtsp_transport"):
            self.build_wall()
        else:
            self.sync_streams()

    def restart_streams(self):
        self.stop_all_records()
        for cid in list(self.auto):
            self.stop_auto(cid)
        self.pool.close()

    # ---------------------------------------------------------------- δίπλα στο ρολόι
    def hide_to_tray(self):
        self.hidden = True
        self.root.withdraw()
        self.sync_streams()

    def show_window(self):
        if self.hidden:
            self.hidden = False
            self.root.deiconify()
            self.sync_streams()
        if self.root.state() == "iconic":
            self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def on_tray(self, cmd):
        if cmd == "quit":
            self.quit()
        elif cmd == "motion":
            self.toggle_motion_all()
        else:
            self.show_window()
            cam = self.cam_by_id(self.notify_cam) if cmd == "balloon" else None
            if cam in self.view:
                if self.cfg["layout"] != "1x1":
                    self.popup = None
                    self.single_return = (self.cfg["layout"], self.cfg["page"])
                    self.cfg["layout"] = "1x1"
                self.cfg["page"] = self.view.index(cam)
                self.build_wall()

    def cameras_changed(self, reconnect=True):
        err = save_config(self.cfg)
        if err:
            messagebox.showwarning(APP_NAME, T("Δεν αποθηκεύτηκαν οι ρυθμίσεις:\n{0}").format(err), parent=self.root)
        if self.selected_id and not self.cam_by_id(self.selected_id):
            self.selected_id = None
        if reconnect:
            self.restart_streams()       # νέες διευθύνσεις/κωδικοί → καθαρή επανασύνδεση
        ids = {c["id"] for c in self.cams}
        for cid in [x for x in self.auto if x not in ids]:
            self.stop_auto(cid)
        self.mstate = {k: v for k, v in self.mstate.items() if k in ids}
        self.build_bar()
        self.build_wall()
        if reconnect:
            self.probe_ptz_all()

    def on_close(self):
        if self.cfg["close_to"] == "tray" and self.tray.ok:
            self.hide_to_tray()
            if not self.cfg.get("tray_hint"):
                self.cfg["tray_hint"] = True
                self.tray.notify(APP_NAME, T("Συνεχίζω δίπλα στο ρολόι. Για κλείσιμο: δεξί κλικ στο εικονίδιο, Έξοδος."))
            return
        self.quit()

    def quit(self):
        if self.quitting:
            return
        self.quitting = True
        self.stop_monitor()
        if not self.fullscreen and self.root.state() == "normal":
            self.cfg["geometry"] = self.root.geometry()
        save_config(self.cfg)
        for r in self.recordings.values():
            r.close()
        self.recordings.clear()
        if self.lib_win is not None and self.lib_win.winfo_exists():
            self.lib_win.close()
        self.audio.close()
        self.pool.close()
        self.tray.close()
        self.root.destroy()


# ====================================================================== main

def selftest(out):
    """Έλεγχος του .exe μετά το build: γράφει τι φορτώθηκε, χωρίς παράθυρο και χωρίς δίκτυο."""
    import json
    import kasa_shim
    import engine
    r = {}
    try:
        kasa_shim.install()
        import pytapo
        r["pytapo"] = pytapo.__name__
        r["kasa_real"] = bool(getattr(sys.modules["kasa"], "__file__", None))
        r["audio"] = engine.sd is not None
        r["codecs"] = [av.codec.Codec(n, "r").name for n in ("h264", "hevc", "mjpeg", "pcm_alaw", "aac")]
        r["aac_encoder"] = av.codec.Codec("aac", "w").name
        r["assets"] = asset("icon-512.png") is not None and os.path.isfile(os.path.join(RES_DIR, "assets", "veagle.ico"))
        r["ok"] = True
    except Exception as e:  # noqa: BLE001
        r["error"] = f"{type(e).__name__}: {e}"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(r, f)


def main():
    if sys.platform == "win32":
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Veagle.ArgosPro")
        except Exception:
            pass
    if "--selftest" in sys.argv:
        selftest(sys.argv[sys.argv.index("--selftest") + 1])
        return
    if not winsys.first_instance(DATA_DIR):
        return                       # τρέχει ήδη από αυτόν τον φάκελο: ήρθε μπροστά εκείνο
    try:
        av.logging.set_level(av.logging.PANIC)
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()

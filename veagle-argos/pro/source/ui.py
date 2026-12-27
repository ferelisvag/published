"""Κοινά στοιχεία των παραθύρων."""
from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from tkinter import ttk

from PIL import Image

from base import ACCENT, ACCENT_HOVER, DIM, FG, LINE, PANEL, PANEL2, RES_DIR, SITE_URL


def run_bg(widget: tk.Misc, fn, done):
    """Τρέχει fn() σε νήμα και καλεί done(result, error) στο νήμα του UI."""
    q: queue.Queue = queue.Queue()

    def worker():
        try:
            q.put((fn(), None))
        except Exception as e:  # noqa: BLE001
            q.put((None, e))

    threading.Thread(target=worker, daemon=True).start()

    def poll():
        try:
            res, err = q.get_nowait()
        except queue.Empty:
            if widget.winfo_exists():
                widget.after(100, poll)
            return
        if widget.winfo_exists():
            done(res, err)

    widget.after(100, poll)


def asset(name: str, height: int | None = None) -> Image.Image | None:
    """Φορτώνει εικόνα από assets\\ (μέσα στο .exe ή δίπλα στο script)."""
    try:
        img = Image.open(os.path.join(RES_DIR, "assets", name)).convert("RGBA")
    except OSError:
        return None
    if height and img.height != height:
        img = img.resize((max(1, round(img.width * height / img.height)), height), Image.LANCZOS)
    return img


def open_url(url):
    import webbrowser
    webbrowser.open(url)


def open_site(_=None):
    open_url(SITE_URL)


def open_folder(path):
    os.makedirs(path, exist_ok=True)
    try:
        os.startfile(path)  # type: ignore[attr-defined]
    except Exception:
        pass


def flat_button(parent, text, cmd, width=None, bg=PANEL2, padx=12):
    b = tk.Button(
        parent, text=text, command=cmd, bg=bg, fg=FG, activebackground=ACCENT, activeforeground="white",
        relief="flat", bd=0, padx=padx, pady=6, font=("Segoe UI", 10), cursor="hand2", highlightthickness=0,
    )
    if width:
        b.configure(width=width)
    b._base_bg = bg  # type: ignore[attr-defined]

    def hover_bg():
        return ACCENT_HOVER if b._base_bg == ACCENT else LINE

    b.bind("<Enter>", lambda e: b.configure(bg=hover_bg()))
    b.bind("<Leave>", lambda e: b.configure(bg=b._base_bg))
    return b


def set_button_bg(b, bg):
    b._base_bg = bg
    b.configure(bg=bg)


def tooltip(widget, text):
    tip = {"w": None}

    def show(_):
        if tip["w"]:
            return
        t = tk.Toplevel(widget)
        t.wm_overrideredirect(True)
        tk.Label(t, text=text if not callable(text) else text(), bg=LINE, fg=FG,
                 font=("Segoe UI", 9), padx=8, pady=4).pack()
        t.update_idletasks()
        x = widget.winfo_rootx() + widget.winfo_width() - t.winfo_reqwidth()
        t.wm_geometry(f"+{max(0, x)}+{widget.winfo_rooty() + widget.winfo_height() + 4}")
        tip["w"] = t

    def hide(_):
        if tip["w"]:
            tip["w"].destroy()
            tip["w"] = None

    widget.bind("<Enter>", show, add="+")
    widget.bind("<Leave>", hide, add="+")
    widget.bind("<ButtonPress>", hide, add="+")


def setup_style(root):
    st = ttk.Style(root)
    try:
        st.theme_use("clam")
    except tk.TclError:
        pass
    st.configure(".", background=PANEL, foreground=FG, fieldbackground=PANEL2, font=("Segoe UI", 10))
    st.configure("TFrame", background=PANEL)
    st.configure("TLabel", background=PANEL, foreground=FG)
    st.configure("Dim.TLabel", background=PANEL, foreground=DIM)
    st.configure("TEntry", fieldbackground=PANEL2, foreground=FG, insertcolor=FG, bordercolor=LINE,
                 lightcolor=LINE, darkcolor=LINE)
    st.map("TEntry", bordercolor=[("focus", ACCENT)])
    st.configure("TSpinbox", fieldbackground=PANEL2, foreground=FG, arrowcolor=FG, bordercolor=LINE,
                 lightcolor=LINE, darkcolor=LINE, background=PANEL2)
    st.configure("TCheckbutton", background=PANEL, foreground=FG)
    st.map("TCheckbutton", background=[("active", PANEL)])
    st.configure("Treeview", background=PANEL2, fieldbackground=PANEL2, foreground=FG, rowheight=26,
                 bordercolor=LINE)
    st.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])
    st.configure("Treeview.Heading", background=PANEL, foreground=DIM, relief="flat")
    st.map("Treeview.Heading", background=[("active", PANEL2)])
    st.configure("Vol.Horizontal.TScale", background=DIM, troughcolor=LINE, bordercolor=PANEL,
                 lightcolor=DIM, darkcolor=DIM, sliderthickness=12, sliderlength=12, troughrelief="flat")
    st.map("Vol.Horizontal.TScale", background=[("active", FG)])


    st.configure("TCombobox", fieldbackground=PANEL2, background=PANEL2, foreground=FG, arrowcolor=FG, bordercolor=LINE,
                 lightcolor=LINE, darkcolor=LINE)
    st.map("TCombobox", fieldbackground=[("readonly", PANEL2)], foreground=[("readonly", FG)],
           selectbackground=[("readonly", PANEL2)], selectforeground=[("readonly", FG)])
    for k, v in (("background", PANEL2), ("foreground", FG), ("selectBackground", ACCENT), ("selectForeground", "white")):
        root.option_add("*TCombobox*Listbox." + k, v)
    st.configure("TNotebook", background=PANEL, bordercolor=LINE, lightcolor=PANEL, darkcolor=PANEL)
    st.configure("TNotebook.Tab", background=PANEL2, foreground=FG, padding=(14, 6), bordercolor=LINE, lightcolor=PANEL2)
    st.map("TNotebook.Tab", background=[("selected", ACCENT)], foreground=[("selected", "white")],
           padding=[("selected", (14, 6))], expand=[("selected", (0, 0, 0, 0))])
    st.configure("TScrollbar", background=PANEL2, troughcolor=PANEL, bordercolor=PANEL, arrowcolor=DIM,
                 lightcolor=PANEL2, darkcolor=PANEL2)
    st.map("TScrollbar", background=[("active", LINE), ("disabled", PANEL)])
    st.configure("Head.TLabel", background=PANEL, foreground=FG, font=("Segoe UI Semibold", 12))
    st.map("TCheckbutton", background=[("active", PANEL)], indicatorbackground=[("selected", ACCENT), ("!selected", PANEL2)],
           indicatorforeground=[("selected", "white")])


def center_on(win: tk.Toplevel, parent: tk.Misc):
    win.update_idletasks()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    win.geometry(f"+{max(0, px + (pw - w) // 2)}+{max(0, py + (ph - h) // 3)}")

class Dialog(tk.Toplevel):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.withdraw()
        self.title(title)
        self.configure(bg=PANEL)
        self.transient(parent)
        self.resizable(False, False)
        self.body = ttk.Frame(self, padding=18)
        self.body.pack(fill="both", expand=True)
        self.bind("<Escape>", lambda e: self.destroy())

    def show(self, parent):
        center_on(self, parent)
        self.deiconify()
        self.grab_set()
        self.focus_set()



class Scroll(ttk.Frame):
    """Πλαίσιο με κύλιση· τα περιεχόμενα μπαίνουν στο .inner"""

    def __init__(self, parent, width=620, height=480):
        super().__init__(parent)
        self.cv = tk.Canvas(self, bg=PANEL, highlightthickness=0, width=width, height=height)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.cv.yview)
        self.inner = ttk.Frame(self.cv)
        self._id = self.cv.create_window(0, 0, window=self.inner, anchor="nw")
        self.cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.cv.pack(side="left", fill="both", expand=True)
        self.inner.bind("<Configure>", lambda e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.cv.bind("<Configure>", lambda e: self.cv.itemconfigure(self._id, width=e.width))
        self.bind("<Enter>", lambda e: self.cv.bind_all("<MouseWheel>", self._wheel))
        self.bind("<Leave>", lambda e: self.cv.unbind_all("<MouseWheel>"))
        self.bind("<Destroy>", lambda e: e.widget is self and self.cv.unbind_all("<MouseWheel>"))

    def _wheel(self, e):
        if self.inner.winfo_height() > self.cv.winfo_height():
            self.cv.yview_scroll(-1 if e.delta > 0 else 1, "units")

    def clear(self):
        for w in self.inner.winfo_children():
            w.destroy()
        self.cv.yview_moveto(0)


def combo(parent, options: dict, value, on_change, width=26):
    """Λίστα επιλογής με ετικέτες. on_change(κλειδί)"""
    keys = list(options)
    cb = ttk.Combobox(parent, values=[options[k] for k in keys], state="readonly", width=width)
    if value in keys:
        cb.current(keys.index(value))
    cb.bind("<<ComboboxSelected>>", lambda e: on_change(keys[cb.current()]))
    cb.bind("<MouseWheel>", lambda e: "break")         # η ροδέλα κυλά τη σελίδα, δεν αλλάζει τιμή κατά λάθος
    cb.keys_list = keys
    return cb

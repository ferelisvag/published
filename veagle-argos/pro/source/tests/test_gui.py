"""Ολόκληρη η εφαρμογή με συνθετικές κάμερες (αρχεία σε επανάληψη). Δεν αγγίζει δίκτυο ή ρυθμίσεις Windows."""
from common import *
import time, json, traceback, base, monitor
from concurrent.futures import ThreadPoolExecutor
D = os.path.join(TMP, "clips"); os.makedirs(D, exist_ok=True); NC = 16
with ThreadPoolExecutor(6) as ex: clips = list(ex.map(lambda i: make_clip(os.path.join(D, f"c{i}.mp4"), 10, 15, move=(3, 5) if i < 2 else (0, 0), hue=i * 15, audio=i < 2), range(NC)))
hd = make_clip(os.path.join(D, "hd.mp4"), 10, 15, (1920, 1080), move=(3, 5))
cfg = base.load_config(); cfg["cameras"] = [{"id": f"c{i}", "name": f"Κάμερα {i + 1}", "main": hd if i == 0 else c, "sub": c, "group": "Αυλή" if i < 5 else ""} for i, c in enumerate(clips)]
cfg.update(lay_3x3=True, lay_4x4=True, **{"lay_1+5": True, "lay_custom": True, "lay_2x3": True}, geometry="1600x900+20+20", min_free_gb=0); base.save_config(cfg)
import tkinter as tk, winsys, argos_pro as A, dialogs, player
from tkinter import messagebox
notes, sounds = [], []
winsys.Tray.notify = lambda s, t, x: (notes.append(t), True)[1]; winsys.play_sound = lambda p="": sounds.append(p)
winsys.set_autostart = lambda on: None; messagebox.askyesno = lambda *a, **k: True
errs = []; tk.Tk.report_callback_exception = lambda s, *a: (errs.append(a[1]), traceback.print_exception(*a))
traceback_print = traceback.print_exc; traceback.print_exc = lambda *a, **k: (errs.append("monitor"), traceback_print())
import ctypes
try: ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception: pass
root = tk.Tk(); app = A.App(root)
def run(s):
    e = time.time() + s
    while time.time() < e: root.update(); time.sleep(.004)
SH = os.environ.get("SHOTS")
def shot(n, w=None):
    if not SH: return
    from PIL import ImageGrab
    w = w or root; w.attributes("-topmost", True); w.lift(); run(.4); x, y = w.winfo_rootx(), w.winfo_rooty()
    ImageGrab.grab((x, y, x + w.winfo_width(), y + w.winfo_height())).save(os.path.join(SH, n + ".png")); w.attributes("-topmost", False)
def top(cls): return next(w for w in root.winfo_children() + [z for y in root.winfo_children() for z in y.winfo_children()] if isinstance(w, cls))
def live(): return sum(1 for t in app.tiles if t.photo is not None)
for lay, n in (("1x1", 1), ("2x2", 4), ("1+5", 6), ("2x3", 6), ("3x3", 9), ("custom", 8), ("4x4", 16)):
    app.set_layout(lay); run(1.3); check(f"διάταξη {lay}", len(app.tiles) == n and live() == n, (len(app.tiles), live()))
v0 = {id(t): t.last_id for t in app.tiles}; n = [0]; t0 = time.time(); cpu = time.process_time(); lag = 0
while time.time() - t0 < 4:
    q = time.time(); root.update(); lag = max(lag, time.time() - q); time.sleep(.002)
fps = sum(t.last_id - v0[id(t)] for t in app.tiles) / 16 / 4; cpu = (time.process_time() - cpu) / 4 * 100
check("4×4: 16 κάμερες στα πλήρη καρέ", fps > 12, f"{fps:.1f} fps ανά κάμερα, CPU {cpu:.0f}% ενός πυρήνα, μέγιστη καθυστέρηση οθόνης {lag * 1000:.0f} ms"); shot("4x4")
app.cfg["grid_fps"] = 5; app.apply_setting("grid_fps"); run(.5); a = app.tiles[3].last_id; run(2); check("όριο καρέ", 7 <= app.tiles[3].last_id - a <= 12, app.tiles[3].last_id - a); app.cfg["grid_fps"] = 0; app.apply_setting("grid_fps")
app.set_group("Αυλή"); run(.4); check("ομάδα", len(app.view) == 5); app.set_group(""); app.set_layout("2x2"); run(.5)
# ---- κίνηση → εγγραφή, στιγμιότυπο, ειδοποίηση· η 2 είναι κρυφή
c0, c1, c2 = app.cams[:3]; c0["motion"] = c1["motion"] = c2["motion"] = "med"; c1["hidden"] = True; c1["opt_sound"] = "off"
app.cfg.update(rec_motion=True, rec_pre=2, rec_post=3, snap_motion=True, notify=True, sound=True, alert_gap=0, motion_popup=False); app.apply_setting(None); app.cameras_changed(False)
check("κρυφή κάμερα εκτός πλέγματος", c1 not in app.view)
for _ in range(110):
    run(.1)
    if {"c0", "c1"} <= set(app.auto): break
check("άρχισαν αυτόματα και οι δύο (και η κρυφή)", {"c0", "c1"} <= set(app.auto), list(app.auto)); check("όχι στην ακίνητη", "c2" not in app.auto); shot("motion")
for _ in range(90):
    run(.1)
    if not app.auto: break
check("σταμάτησαν μόνες τους", not app.auto); run(.6)
its = [d for d in app.library.scan() if d["name"] == "Κάμερα 1"]; mp4 = [d for d in its if d["kind"] == "motion"]
import av
def secs(p):
    with av.open(p) as f: x = [q.time for q in f.decode(video=0)]; return x[-1] - x[0], f.streams.video[0].codec_context.width
s, w = secs(mp4[0]["path"]); check("εγγραφή κίνησης HD με πριν και μετά", 6 < s < 13 and w == 1920, (s, w))
check("στιγμιότυπο κίνησης", any(d["kind"] == "motion_snap" for d in its)); check("ειδοποίηση και ήχος", any("Κάμερα 1" in x for x in notes) and any("Κάμερα 2" in x for x in notes) and len(sounds) == sum("Κάμερα 1" in x for x in notes), (notes, len(sounds)))
app.cfg.update(rec_motion=False, snap_motion=False, notify=False, sound=False, motion_popup=True, motion_popup_secs=3); app.apply_setting(None); p = False
for _ in range(110):
    run(.1)
    if app.popup: p = app.tiles[0].cam is c0; break
check("αυτόματη μεγέθυνση", p)
for _ in range(110):
    run(.1)
    if not app.popup: break
check("επιστροφή στη διάταξη", app.cfg["layout"] == "2x2" and len(app.tiles) == 4); app.cfg["motion_popup"] = False; app.apply_setting("motion_popup")
app.selected_id = "c2"; app.toggle_record(); run(3); check("εγγραφή με το χέρι", "c2" in app.recordings); app.toggle_record(); run(.5); app.snapshot(app.cams[2])
c2["opt_rec_continuous"] = "on"; app.cameras_changed(False); run(1.5); check("συνεχής εγγραφή", app.auto.get("c2", {}).get("kind") == "continuous"); c2["opt_rec_continuous"] = ""; app.cameras_changed(False); run(.6); check("συνεχής: σταματά", not app.auto)
kinds = {d["kind"] for d in app.library.scan()}; check("είδη στη βιβλιοθήκη", {"motion", "manual", "snap", "motion_snap", "continuous"} <= kinds, kinds)
# ---- «ανιχνεύει η κάμερα»: δεν την εμπιστευόμαστε πριν στείλει σήμα
import types
cx = app.cams[2]; keep = dict(cx); cx.update(address="0.0.0.0", motion="med", motion_source="camera"); real_w = monitor.EventWatcher
def fake(cam, **k): return types.SimpleNamespace(ok=True, proven=False, trusted=False, last_t=0.0, what="", status="", key=(cam.get("address"), cam.get("user"), cam.get("password")), stop=lambda: None)
monitor.EventWatcher = fake; app.cfg["motion_background"] = True; app.sync_streams(); app.sync_streams(); sx = app.pool.get(app.detect_url(cx)); check("κάμερα που απαντά χωρίς σήματα: ελέγχεται η εικόνα", sx.motion.level > 0)
app.watchers[cx["id"]].trusted = True; app.sync_streams(); check("μετά το πρώτο σήμα: μόνο η κάμερα", sx.motion.level == 0)
app.cfg["motion_background"] = False; cx.clear(); cx.update(keep); monitor.EventWatcher = real_w; app.sync_streams()
# ---- παράθυρα
app.open_settings(); d = top(dialogs.SettingsDialog)
for i, (name, _r) in enumerate(base.SCHEMA): d.open(i); run(.15); shot(f"set{i}", d)
check("ρυθμίσεις: όλες οι καρτέλες", not errs, errs); check("αλλαγή ρύθμισης", d.change("rec_pre", "77") == 30 and json.load(open(base.CONFIG_PATH, encoding="utf-8"))["rec_pre"] == 30)
d.open(7); d._capture = ("k_snap", None); d._key(type("E", (), {"keycode": 0x52})()); check("ανταλλαγή πλήκτρων", app.cfg["k_snap"] == 0x52 and app.cfg["k_rec"] == 0x53); d.close()
z = dialogs.ZoneDialog(app, c0); run(.6); [z.paint(x, y, True) for x in range(8) for y in range(5)]; run(.2); shot("zones", z); z.save(); check("περιοχές αποθηκεύονται", len(c0["mask"]) == 18 and c0["mask"][0].startswith("11111111") and any(st.motion.mask is not None for st in app.pool.streams.values()))
app.open_manager(); m = top(dialogs.ManagerDialog); run(.3); shot("manager", m); app.edit_camera(c0, m); e = next(w for w in m.winfo_children() if isinstance(w, dialogs.CameraDialog)); nb = next(w for w in e.body.winfo_children() if w.winfo_class() == "TNotebook"); shot("cam0", e); nb.select(1); run(.2); shot("cam1", e); e.x["motion"] = "high"; ids = dict(app.pool.streams)
e.on_save(e.data()); e.destroy(); run(.3); check("επιλογές κάμερας χωρίς αποσύνδεση", app.cams[0]["motion"] == "high" and app.cams[0]["mask"] and app.pool.streams and all(ids.get(u) is x for u, x in app.pool.streams.items())); m.destroy()
import drivers
class Fake:
    name = "Δοκιμή"
    def items(s): return [drivers.Item("a", "Φωτεινότητα", "number", 50), drivers.Item("b", "Νύχτα", "select", "x", options={"x": "Αυτόματα", "y": "Ημέρα"}), drivers.Item("c", "LED", "switch", True, "Συσκευή"), drivers.REBOOT]
    def set(s, k, v):
        if k == "c": raise drivers.DriverError("όχι")
        s.got = (k, v)
fk = Fake(); od = drivers.open_driver; drivers.open_driver = lambda c: fk; v = dialogs.DeviceDialog(app, app.cams[0]); run(.6); it = v.drv[0][1]
v.send(fk, it[0], 70.0); run(.3); ok1 = fk.got == ("a", 70.0) and "✓" in v.status.cget("text"); back = []; v.send(fk, it[2], False, lambda: back.append(1)); run(.3)
check("ρυθμίσεις συσκευής: αποδοχή και άρνηση", ok1 and back and "όχι" in v.status.cget("text")); shot("device", v); v.destroy(); drivers.open_driver = od
app.open_library(); L = app.lib_win; run(1); check("βιβλιοθήκη γεμίζει", len(L.shown) >= 5); f = next(i for i, d in L.shown.items() if d["kind"] == "motion" and d["name"] == "Κάμερα 1"); L.tree.selection_set(f); run(1.5); check("παίζει μέσα στο πρόγραμμα", L.player and L.player.pos > .5 and L.photo is not None); shot("library", L)
pth = L.cur["path"]; L.lock(); L.tree.selection_set(f); run(.2); check("κλείδωμα", app.library.items[pth]["locked"]); L.delete(); run(.6); check("διαγραφή ανοιχτού αρχείου", not os.path.exists(pth)); L.close()
app.tiles[0].reset_zoom(); app.cfg["fill_tile"] = True; app.apply_setting("fill_tile"); run(.8); t = app.tiles[0]; check("γέμισμα πλαισίου", abs(t.photo.width() - t.cv.winfo_width()) <= 6 and abs(t.photo.height() - t.cv.winfo_height()) <= 6); t._on_wheel(type("E", (), {"x": 50, "y": 50, "delta": 120})()); run(.4); check("ζουμ", t.zoom > 1.2)
app.cfg["close_to"] = "tray"; app.on_close(); run(.5); n0 = sum(s.display for s in app.pool.streams.values()); check("δίπλα στο ρολόι: δεν σχεδιάζει", app.hidden and n0 == 0); app.on_tray("show"); run(.5); check("επιστροφή", not app.hidden and root.state() == "normal")
app.toggle_record(app.cams[2]); run(1.5); app.quit(); f = [x for x in app.library.scan() if x["kind"] == "manual"][0]; check("κλείσιμο ενώ γράφει: σωστό αρχείο", secs(f["path"])[0] > .3, f)
check("κανένα σφάλμα στο παρασκήνιο", not errs, errs); finish()

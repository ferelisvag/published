from common import *
import json, time, base, numpy as np, av
from library import Library, INDEX
from engine import MotionDetector, mask_array, Recorder, Stream, AudioOut
from player import Player
c = base.load_config()
check("αρχικά: όλα τα επιπλέον κλειστά", not any(c[k] for k in ("rec_motion", "snap_motion", "notify", "sound", "clean", "rec_continuous", "lay_3x3", "lay_4x4", "autostart", "motion_popup")))
check("λάθος τιμές διορθώνονται", base.valid("rec_pre", "999") == 30 and base.valid("rec_pre", "αβγ") == 5 and base.valid("quiet_from", "25:00") == "23:00" and base.valid("motion_low", "4,5") == 4.5 and base.valid("motion_low", "nan") == 6.0)
c["cameras"] = [base.fix_camera({"name": "Α", "user": "u", "password": "ΜΥΣΤΙΚΟ", "main": "rtsp://1.2.3.4/x"})]
ex = json.dumps(base.export_settings(c), ensure_ascii=False)
check("εξαγωγή χωρίς κωδικούς ή διευθύνσεις", "ΜΥΣΤΙΚΟ" not in ex and "1.2.3.4" not in ex)
def at(h, m=0): return time.mktime((2026, 12, 27, h, m, 0, 0, 0, -1))
check("ωράριο μετά τα μεσάνυχτα", base.in_window("22:00", "07:00", at(23)) and base.in_window("22:00", "07:00", at(3)) and not base.in_window("22:00", "07:00", at(12)) and base.in_window("09:00", "17:00", at(9)) and not base.in_window("09:00", "17:00", at(17)))
open(base.CONFIG_PATH, "w").write("{χαλασμένο"); c2 = base.load_config()
check("χαλασμένες ρυθμίσεις: κρατά αντίγραφο", c2["layout"] == "2x2" and os.path.exists(base.CONFIG_PATH + ".bad"))
c["opt"] = 1; cam = c["cameras"][0]; cam["opt_notify"] = "on"
check("ρύθμιση ανά κάμερα υπερισχύει", base.cam_opt(c, cam, "notify") and not base.cam_opt(c, cam, "sound"))
# ---- καθαρισμός: δεν αγγίζει ό,τι δεν πρέπει
rd = base.rec_dir(c); os.makedirs(rd, exist_ok=True); out = os.path.join(TMP, "αλλού"); os.makedirs(out, exist_ok=True)
lib = Library(c); now = time.time(); old = now - 40 * 86400
def mk(d, n, kind=None, t=old, mb=1, lock=False):
    p = os.path.join(d, n); open(p, "wb").write(b"0" * (mb << 20))
    if kind: lib.add(p, kind, cam, t, t + 5); lib.set_locked(p, lock) if lock else None
    return p
a = mk(rd, "old_motion.mp4", "motion"); b = mk(rd, "manual.mp4", "manual"); k = mk(rd, "locked.mp4", "motion", lock=True)
o = mk(out, "outside.mp4", "motion"); u = mk(rd, "ξένο_2020-01-01_00-00-00.mp4"); n1 = mk(rd, "new.mp4", "motion", now); w = mk(rd, "busy.mp4", "continuous")
check("κλειστός καθαρισμός δεν σβήνει", lib.plan_cleanup() == [])
c.update(clean=True, clean_days=14, clean_gb=0)
check("σχέδιο: μόνο το παλιό αυτόματο", lib.plan_cleanup(busy=[w]) == [a], lib.plan_cleanup(busy=[w]))
check("καθαρισμός", lib.cleanup([w]) == 1 and not os.path.exists(a) and all(map(os.path.exists, (b, k, o, u, n1, w))))
c.update(clean_days=0, clean_gb=1); lib.items[n1]["t0"] = now
real = os.path.getsize; os.path.getsize = lambda p: (900 << 20) if p in (w, n1) else real(p)
check("όριο GB: φεύγει το παλιότερο", lib.plan_cleanup() == [w], lib.plan_cleanup()); os.path.getsize = real
open(INDEX, "w").write("xx"); l2 = Library(c)
check("χαλασμένο ευρετήριο: δεν σβήνει τίποτα", l2.plan_cleanup() == [] and len(l2.scan()) >= 5)
# ---- κίνηση
def det(**k):
    m = MotionDetector(); m.level = .03
    for a_, v in k.items(): setattr(m, a_, v)
    m.feed_gray(np.full((36, 64), 80, np.float32), 1); return m
g = np.full((36, 64), 80, np.float32); g[10:20, 10:25] = 200
m = det(); m.feed_gray(g, 2); check("βλέπει κίνηση", m.last_t == 2)
m = det(); m.feed_gray(np.full((36, 64), 84, np.float32), 2); check("αγνοεί θόρυβο", m.last_t == 0)
m = det(); m.feed_gray(np.full((36, 64), 200, np.float32), 2); check("αγνοεί αλλαγή φωτός", m.last_t == 0)
rows = ["".join("1" if 4 <= y < 11 and 4 <= x < 14 else "0" for x in range(32)) for y in range(18)]
m = det(mask=mask_array(rows)); m.feed_gray(g, 2); check("περιοχή που αγνοείται", m.last_t == 0 and m.frac == 0)
m = det(hits=2); m.feed_gray(g, 2); one = m.last_t; m.feed_gray(g, 3); check("συνεχόμενοι έλεγχοι", one == 0 and m.last_t == 3)
# ---- εγγραφή με προ-εγγραφή, χωρίς αποκωδικοποίηση + ταυτόχρονα δύο εγγραφές
clip = make_clip(os.path.join(TMP, "a.mp4"), 12)
st = Stream(clip, AudioOut()); st.decode = st.display = False; st.pre_seconds = 3.0
time.sleep(5.5); files = []
mkr = lambda n: Recorder(lambda: os.path.join(TMP, n), 3600, True, lambda p, x, y: files.append((p, y - x)))
r1, r2 = mkr("r1.mp4"), mkr("r2.mp4"); st.attach(r1, True); st.attach(r2, False); time.sleep(3)
check("χωρίς αποκωδικοποίηση εικόνας", st.last_frame is None and st.last_packet_t > 0)
st.detach(r1); st.detach(r2); r1.close(); r2.close(); st.stop()
def probe(p):
    with av.open(p) as f:
        v = [x.time for x in f.decode(video=0)]
    with av.open(p) as f: s = [x.time for x in f.decode(audio=0)]
    return v, s
v1, s1 = probe(files[0][0]); v2, s2 = probe(files[1][0])
check("προ-εγγραφή: ~6-7\" αντί για 3\"", 5.7 < v1[-1] < 7.6 and 1.8 < v2[-1] < 3.4, (v1[-1], v2[-1]))
check("εικόνα χωρίς κενά", max(b - a for a, b in zip(v1, v1[1:])) < .1 and v1[0] < .05)
check("ήχος συγχρονισμένος", abs(s1[-1] - v1[-1]) < .3 and abs(s2[-1] - v2[-1]) < .3, (s1[-1] - v1[-1], s2[-1] - v2[-1]))
check("διάρκεια στο ευρετήριο", abs(files[0][1] - v1[-1]) < .3)
# ---- επανασύνδεση την ώρα που ξεκινά εγγραφή
c0 = av.open(clip); v0 = c0.streams.video[0]; k0 = next(p for p in c0.demux(v0) if p.is_keyframe)
class Bad:
    def __getattr__(s, n): raise ValueError("κλειστή ροή")
bad = mkr("bad.mp4"); bad.video_packet(k0, Bad(), None); bad.close(); c0.close()
check("αποτυχία ανοίγματος: χωρίς κρασάρισμα ή σκουπίδι", bad.error and not os.path.exists(os.path.join(TMP, "bad.mp4")), bad.error)
short = make_clip(os.path.join(TMP, "short.mp4"), 2); st = Stream(short, AudioOut()); st.decode = st.display = False; st.pre_seconds = 2.0
time.sleep(1); t = time.time()
while st._src[0] is not None and time.time() - t < 5: time.sleep(.005)
r3 = mkr("r3.mp4"); gap = st._src[0] is None and not st._pre; st.attach(r3, True); time.sleep(4); st.detach(r3); r3.close(); st.stop()
check("εγγραφή που αρχίζει σε διακοπή σήματος", gap and not r3.error and probe(r3.files[0])[0][-1] > 1, (gap, r3.error))
# ---- αναπαραγωγή στο fragmented mp4 που γράφουμε
p = Player(files[0][0], AudioOut(), (320, 180)); time.sleep(1.2)
check("παίζει σε κανονική ταχύτητα", .7 < p.pos < 1.4 and 5.7 < p.duration < 7.7, (p.pos, p.duration))
p.toggle(); time.sleep(.2); x = p.pos; time.sleep(.4); check("παύση", p.pos == x)
p.seek(4.5); time.sleep(.6); check("μετάβαση σε παύση", abs(p.pos - 4.5) < .12, p.pos)
p.seek(1.0); time.sleep(.6); check("μετάβαση πίσω", abs(p.pos - 1.0) < .12, p.pos)
x = p.pos; p.step(); time.sleep(.3); check("επόμενο καρέ", .03 < p.pos - x < .15, p.pos - x)
p.speed = 4.0; p.toggle(); time.sleep(.8); check("ταχύτητα 4×", p.pos - x > 2, p.pos - x)
time.sleep(1.8); check("τέλος", p.ended); p.toggle(); time.sleep(.5); check("ξανά από την αρχή", not p.ended and p.pos < 3, p.pos)
p.close(); p.thread.join(2); check("κλείνει", not p.thread.is_alive())
finish()

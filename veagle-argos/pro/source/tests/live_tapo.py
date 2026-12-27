"""Πραγματικές κάμερες, ΜΟΝΟ ανάγνωση: δεν αλλάζει ρύθμιση, δεν κινεί κάμερα. Χρήση: live_tapo.py <argos_config.json>"""
from common import *
import time, base, engine, drivers, onvif_lite as onvif, monitor
from concurrent.futures import ThreadPoolExecutor
cams = base.cameras_from_argos(sys.argv[1]); url = lambda c, k: onvif.with_credentials(c[k], c["user"], c["password"])
SKIP = {"C210"}          # δεν δέχεται τον χρήστη κάμερας· όχι άσκοπες αποτυχημένες συνδέσεις
def one(c):
    L = []; o = onvif.OnvifPro(c["address"], c["user"], c["password"]); o.sync_time(); model = o.info().get("model", "")
    L.append((f"{model}: ONVIF εικόνα " + ", ".join(f"{k}={v['value']:g}" if "min" in v else f"{k}={v['value']}" for k, v in (safe(o.imaging) or {}).items()), True))
    m, s, _ = o.get_streams(); L.append((f"{model}: ανάκτηση ροών HD και SD", bool(m and s)))
    if c.get("ptz"): L.append((f"{model}: θέσεις ONVIF: {len(safe(lambda: o.presets(c['ptz'])) or [])}", True))
    w = monitor.EventWatcher(c)
    recs = []; lens = []
    st = engine.Stream(url(c, "main"), engine.AudioOut()); st.decode = st.display = False; st.pre_seconds = 4
    sd = engine.Stream(url(c, "sub"), engine.AudioOut()); sd.motion.level = .03
    time.sleep(11)
    p = os.path.join(TMP, c["id"] + ".mp4"); r = engine.Recorder(lambda: p, 3600, True, lambda q, a, b: lens.append(b - a)); st.attach(r, True); time.sleep(6); st.detach(r); r.close()
    import av
    with av.open(p) as f: v = [x.time for x in f.decode(video=0)]; W = f.streams.video[0].codec_context.width
    with av.open(p) as f: a = [x.time for x in f.decode(audio=0)] if f.streams.audio else []
    L.append((f"{model}: εγγραφή HD {W}px, {v[-1]:.1f}\" με προ-εγγραφή, ήχος {a[-1] if a else 0:.1f}\"", v[-1] > 8.5 and a and abs(a[-1] - v[-1]) < 1))
    L.append((f"{model}: SD {sd.resolution} {sd.fps:.0f} fps, αλλαγή εικόνας {sd.motion.frac*100:.1f}%", sd.fps > 3))
    L.append((f"{model}: συμβάντα κάμερας: {w.status}", w.status == "Συνδεδεμένο")); w.stop(); st.stop(); sd.stop()
    if not any(x in model for x in SKIP):
        d = drivers.open_driver(c); it = d.items()
        L.append((f"{model}: {d.name}, {len(it)} ρυθμίσεις: " + ", ".join(f"{i.label}={i.value}" for i in it if i.kind != "action"), len(it) > 8))
        L.append((f"{model}: τιμές εντός επιλογών", all(i.value in i.options for i in it if i.kind == "select")))
    return L
def safe(f):
    try: return f()
    except onvif.OnvifError as e: return None
def guard(c):
    try: return one(c)
    except Exception as e: return [(f"{c['id']}: {type(e).__name__} {str(e)[:120]}".replace(c["password"], "***"), False)]
with ThreadPoolExecutor(3) as ex:
    for L in ex.map(guard, cams):
        for n, ok in L: check(n, ok)
finish()

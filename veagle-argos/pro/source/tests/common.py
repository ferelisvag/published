import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
TMP = os.environ.setdefault("VEAGLE_ARGOS_DIR", tempfile.mkdtemp(prefix="argospro_"))
import warnings; warnings.simplefilter("ignore")
N = [0, 0]
def check(name, ok, extra=""):
    N[0 if ok else 1] += 1
    print(("  ok   " if ok else "  FAIL ") + name, extra if not ok or extra else "", flush=True)
def finish():
    print(f"{N[0]} πέρασαν, {N[1]} απέτυχαν"); sys.exit(bool(N[1]))
def make_clip(path, secs=12, fps=15, size=(640, 360), move=(4, 7), hue=0, gop=15, audio=True):
    """Ακίνητη σκηνή· ένα τετράγωνο κινείται μόνο ανάμεσα στα δευτερόλεπτα move."""
    import av, numpy as np
    from fractions import Fraction
    with av.open(path, "w") as c:
        v = c.add_stream("libx264", rate=fps); v.width, v.height = size; v.pix_fmt = "yuv420p"
        v.gop_size = gop; v.options = {"preset": "ultrafast", "tune": "zerolatency"}
        a = c.add_stream("aac", rate=48000, layout="mono") if audio else None
        W, H = size; y, x = np.mgrid[0:H, 0:W]
        base = np.stack([(x * 120 // W + hue) % 256, y * 120 // H + 40, np.full((H, W), 70)], 2).astype(np.uint8)
        for i in range(secs * fps):
            f = base.copy(); t = i / fps
            if move[0] <= t < move[1]:
                p = int((t - move[0]) * 150) % (W - 160); f[H // 3:H // 3 + 140, p:p + 160] = 240
            fr = av.VideoFrame.from_ndarray(f, "rgb24"); fr.pts = i
            fr.time_base = Fraction(1, fps)
            for p in v.encode(fr): c.mux(p)
            if a:
                n = 48000 // fps
                s = (np.sin(np.arange(i * n, (i + 1) * n) * 0.05) * 3000).astype(np.int16)[None]
                af = av.AudioFrame.from_ndarray(s, "s16", "mono"); af.sample_rate = 48000; af.pts = i * n; af.time_base = Fraction(1, 48000)
                for p in a.encode(af): c.mux(p)
        for s in filter(None, (v, a)):
            for p in s.encode(None): c.mux(p)
    return path

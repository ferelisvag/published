"""Ήχος, εγγραφή, ροές RTSP και ανίχνευση κίνησης (χωρίς γραφικά)."""
from __future__ import annotations

from lang import T
import collections
import os
import threading
import time
from fractions import Fraction

import av
import numpy as np
from PIL import Image

try:
    import sounddevice as sd
except Exception:  # χωρίς κάρτα ήχου: το πρόγραμμα δουλεύει χωρίς ήχο
    sd = None

from base import MASK_H, MASK_W, friendly_error


# ====================================================================== audio

class AudioOut:
    """Μία έξοδος ήχου για όλη την εφαρμογή: παίζει μόνο την επιλεγμένη κάμερα."""

    RATE = 48000

    def __init__(self):
        self.lock = threading.Lock()
        self.buf: collections.deque = collections.deque()
        self.count = 0
        self.source = None
        self.volume = 0.7
        self.muted = False
        self.stream = None
        self.error = None

    def _ensure(self) -> bool:
        if self.stream is not None:
            return True
        if sd is None:
            self.error = T("Δεν βρέθηκε σύστημα ήχου")
            return False
        try:
            self.stream = sd.OutputStream(samplerate=self.RATE, channels=1, dtype="int16",
                                          callback=self._cb, latency="low")
            self.stream.start()
            return True
        except Exception as e:  # noqa: BLE001
            self.stream = None
            self.error = T("Δεν άνοιξε η κάρτα ήχου: {0}").format(e)
            return False

    def set_source(self, src) -> bool:
        with self.lock:
            self.source = src
            self.buf.clear()
            self.count = 0
        return self._ensure() if src is not None else True

    def push(self, src, samples: np.ndarray):
        with self.lock:
            if src is not self.source:
                return
            self.buf.append(samples)
            self.count += len(samples)
            # κράτα την καθυστέρηση κάτω από ~0.4 s
            while self.count > self.RATE * 0.4 and self.buf:
                self.count -= len(self.buf.popleft())

    def _cb(self, outdata, frames, _time, _status):
        out = np.zeros(frames, dtype=np.int16)
        pos = 0
        with self.lock:
            while pos < frames and self.buf:
                chunk = self.buf[0]
                n = min(frames - pos, len(chunk))
                out[pos:pos + n] = chunk[:n]
                pos += n
                if n < len(chunk):
                    self.buf[0] = chunk[n:]
                else:
                    self.buf.popleft()
                self.count -= n
            gain = 0.0 if self.muted else self.volume
        if gain != 1.0:
            out = np.clip(out.astype(np.float32) * gain, -32768, 32767).astype(np.int16)
        outdata[:, 0] = out

    def close(self):
        if self.stream is not None:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass
            self.stream = None


# ====================================================================== recording

def copy_packet(pkt):
    """Ο Recorder αλλάζει τους χρόνους· το ίδιο πακέτο μπορεί να πάει και σε δεύτερη εγγραφή."""
    p = av.Packet(bytes(pkt))
    p.time_base = pkt.time_base
    p.dts, p.pts = pkt.dts, pkt.pts
    p.is_keyframe = pkt.is_keyframe
    if pkt.duration:
        p.duration = pkt.duration
    return p


class Recorder:
    """Γράφει τη ροή σε .mp4 χωρίς επανακωδικοποίηση της εικόνας (ελάχιστη CPU). Ο ήχος γίνεται AAC.
    Fragmented MP4: παίζει ακόμη κι αν κοπεί το ρεύμα.
    new_path(): δίνει το επόμενο αρχείο. on_file(path, t0, t1): μόλις κλείσει κάθε αρχείο."""

    def __init__(self, new_path, split_seconds=3600, audio=True, on_file=None):
        self.new_path = new_path
        self.split_seconds = split_seconds
        self.audio = audio
        self.on_file = on_file
        self.lock = threading.Lock()
        self.closed = False
        self.out = None
        self.error = None
        self.t_start = time.time()
        self.files: list[str] = []
        self.last_dts = None
        self.tb = 0.0                # μονάδα χρόνου της ροής (η ίδια η ροή μπορεί να έχει κλείσει)

    def _open(self, pkt, vs, as_):
        path = self.new_path()
        self.out = av.open(path, "w", format="mp4",
                           options={"movflags": "frag_keyframe+empty_moov+default_base_moof"})
        self.ovs = self.out.add_stream_from_template(vs)
        self.oas = None
        if as_ is not None and self.audio:
            try:
                self.oas = self.out.add_stream("aac", rate=48000, layout="mono")
                self.ares = av.AudioResampler(format="fltp", layout="mono", rate=48000)
            except Exception:
                self.oas = None
        self.vbase = pkt.dts if pkt.dts is not None else pkt.pts
        self.t0 = float(self.vbase * pkt.time_base) if pkt.time_base else 0.0
        self.apos = None
        self.last_dts = None
        self.src_vs, self.tb = vs, float(vs.time_base)
        self.part_start = time.time()
        self.files.append(path)

    def _abort_open(self):
        """Δεν άνοιξε σωστά το αρχείο: μην αφήσεις μισάνοιχτο ή άδειο."""
        out, self.out = self.out, None
        if out is not None:
            path = out.name
            try:
                out.close()
            except Exception:
                pass
            try:
                os.remove(path)
            except OSError:
                pass

    def _finish(self):
        if self.out is None:
            return
        try:
            if self.oas is not None:
                for p in self.oas.encode(None):
                    self.out.mux(p)
        except Exception:
            pass
        try:
            self.out.close()
        except Exception:
            pass
        self.out = None
        if self.on_file:
            secs = (self.last_dts or 0) * self.tb
            self.on_file(self.files[-1], time.time() - secs, time.time())

    def video_packet(self, pkt, vs, as_):
        with self.lock:
            if self.closed:
                return
            if self.out is not None and pkt.is_keyframe and time.time() - self.part_start > self.split_seconds:
                self._finish()
            if self.out is None:
                if not pkt.is_keyframe or (pkt.dts is None and pkt.pts is None):
                    return
                try:
                    self._open(pkt, vs, as_)
                except Exception as e:  # noqa: BLE001
                    self._abort_open()
                    self.error = str(e)
                    self.closed = True
                    return
            pkt = copy_packet(pkt)
            dts = pkt.dts if pkt.dts is not None else pkt.pts
            if dts is None:
                return
            if vs is not self.src_vs:
                # επανασύνδεση: νέοι χρόνοι → συνέχισε στο ίδιο αρχείο από keyframe
                if not pkt.is_keyframe:
                    return
                self.src_vs, self.tb = vs, float(vs.time_base)
                step = max(1, int(round(1 / (float(vs.time_base) * float(vs.average_rate or 25)))))
                self.vbase = dts - ((self.last_dts or 0) + step)
                self.apos = max(self.apos or 0, int(float(((self.last_dts or 0) + step) * vs.time_base) * 48000))
            dts -= self.vbase
            pts = (pkt.pts - self.vbase) if pkt.pts is not None else dts
            if dts < 0 or (self.last_dts is not None and dts <= self.last_dts):
                return
            self.last_dts = dts
            pkt.dts, pkt.pts = dts, max(pts, dts)
            pkt.stream = self.ovs
            try:
                self.out.mux(pkt)
            except Exception as e:  # noqa: BLE001
                # π.χ. γέμισε ή βγήκε ο δίσκος: σταμάτα καθαρά, μη δείχνεις ότι γράφει
                self.error = str(e)
                self.closed = True
                self._finish()

    def audio_frame(self, f, t):
        """t: ο αρχικός χρόνος. Ο resampler μπορεί να επιστρέψει το ίδιο αντικείμενο και να του αλλάξουμε χρόνο."""
        with self.lock:
            if self.closed or self.out is None or self.oas is None or t is None:
                return
            if self.apos is None:
                off = t - self.t0
                if off < -0.1:
                    return                     # ήχος πριν από την πρώτη εικόνα
                self.apos = int(off * 48000) if 0 <= off < 5 else 0
            try:
                for rf in self.ares.resample(f):
                    rf.pts = self.apos
                    rf.time_base = Fraction(1, 48000)
                    self.apos += rf.samples
                    for p in self.oas.encode(rf):
                        self.out.mux(p)
            except Exception:
                pass

    def close(self):
        with self.lock:
            if self.closed and self.out is None:
                return
            self.closed = True
            self._finish()

    @property
    def elapsed(self) -> str:
        s = int(time.time() - self.t_start)
        return f"{s // 3600:d}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:02d}:{s % 60:02d}"


# ====================================================================== κίνηση

def mask_array(rows) -> np.ndarray | None:
    """'0/1' γραμμές (1 = αγνόησε) → πίνακας 36x64 με True όπου ελέγχουμε."""
    if not rows or len(rows) != MASK_H or any(len(r) != MASK_W for r in rows):
        return None
    m = np.array([[ch != "1" for ch in r] for r in rows])
    return np.repeat(np.repeat(m, 2, 0), 2, 1)


class MotionDetector:
    """Σύγκριση με αργά μεταβαλλόμενο «φόντο» σε μικρή γκρι εικόνα 64x36."""

    def __init__(self):
        self.level = 0.0          # κατώφλι (ποσοστό 0..1)· 0 = κλειστό
        self.pixel = 22
        self.hits = 1
        self.interval = 0.2
        self.ignore_light = True
        self.mask = None
        self.last_t = 0.0         # τελευταία κίνηση
        self.frac = 0.0           # για τον ζωντανό μετρητή
        self._bg = None
        self._run = 0
        self._next = 0.0

    def feed(self, f, now):
        if self.level <= 0:
            self._bg = None
            self.frac = 0.0
            return
        if now < self._next:
            return
        self._next = now + self.interval
        try:
            g = f.reformat(width=64, height=36, format="gray").to_ndarray().astype(np.float32)
        except Exception:
            return
        self.feed_gray(g, now)

    def feed_gray(self, g, now):
        if self._bg is None or self._bg.shape != g.shape:
            self._bg = g.copy()
            return
        diff = np.abs(g - self._bg) > self.pixel
        if self.ignore_light and float(diff.mean()) > 0.75:
            self._bg = g.copy()       # άναψε φως / άλλαξε σε νυχτερινή λήψη
            self._run = 0
            self.frac = 0.0
            return
        self._bg += (g - self._bg) * 0.08
        mask = self.mask
        if mask is not None and mask.shape == diff.shape:
            n = int(mask.sum())
            self.frac = float((diff & mask).sum()) / n if n else 0.0
        else:
            self.frac = float(diff.mean())
        self._run = self._run + 1 if self.frac > self.level else 0
        if self._run >= self.hits:
            self.last_t = now


# ====================================================================== streams

class Stream:
    """Μία ροή σε δικό της νήμα. Κρατά το πιο πρόσφατο καρέ και, αν ζητηθεί, τα τελευταία δευτερόλεπτα.
    Αν δεν χρειάζεται εικόνα (μόνο εγγραφή), δεν αποκωδικοποιεί καθόλου."""

    def __init__(self, url: str, audio, transport="tcp"):
        self.url = url
        self.audio = audio
        self.transport = transport
        self.audio_on = False
        self.recorders: list[Recorder] = []
        self.rec_lock = threading.Lock()
        self.pre_seconds = 0.0
        self._pre: collections.deque = collections.deque()    # (ώρα, είδος, πακέτο/καρέ, χρόνος ήχου)
        self._src = (None, None)
        self.display = True
        self.decode = True
        self.max_fps = 0
        self.fill = False
        self.stop_evt = threading.Event()
        self.lock = threading.Lock()
        self.last_frame = None
        self.view = None
        self.view_id = 0
        self.last_frame_t = 0.0      # τελευταίο καρέ που αποκωδικοποιήθηκε
        self.last_packet_t = 0.0     # τελευταίο πακέτο εικόνας
        self.t_open = time.time()
        self.status = T("Σύνδεση…")
        self.resolution = ""
        self.target = (640, 360)
        self.view_rect = (0.0, 0.0, 1.0, 1.0)
        self.has_audio: bool | None = None
        self.info = ""
        self._fps_n = 0
        self._fps_t = time.time()
        self._next_view = 0.0
        self.fps = 0.0
        self.motion = MotionDetector()
        self.unused_since: float | None = None
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_evt.set()

    # ---- εγγραφή
    def attach(self, rec: Recorder, with_pre=False):
        """Συνδέει εγγραφή. Με with_pre γράφει πρώτα όσα κρατάμε από πριν."""
        with self.rec_lock:
            if with_pre:
                vs, as_ = self._src
                for _t, kind, x, at in self._pre:
                    if kind == "v":
                        rec.video_packet(x, vs, as_)
                    else:
                        rec.audio_frame(x, at)
                if self._pre:
                    rec.t_start = self._pre[0][0]
            self.recorders.append(rec)

    def detach(self, rec: Recorder):
        with self.rec_lock:
            if rec in self.recorders:
                self.recorders.remove(rec)

    def _tap(self, kind, x, vs, as_):
        now = time.time()
        at = x.time if kind == "a" else None
        with self.rec_lock:
            if self._src[0] is not vs:
                self._pre.clear()
                self._src = (vs, as_)
            for r in self.recorders:
                if kind == "v":
                    r.video_packet(x, vs, as_)
                else:
                    r.audio_frame(x, at)
            if self.pre_seconds <= 0:
                self._pre.clear()
                return
            self._pre.append((now, kind, x, at))
            # κόψε από την αρχή, αλλά πάντα έως ένα keyframe που αφήνει αρκετά δευτερόλεπτα
            limit = now - self.pre_seconds
            if kind == "v" and x.is_keyframe:
                cut = 0
                for i, (t, k, p, _a) in enumerate(self._pre):
                    if t > limit:
                        break
                    if k == "v" and p.is_keyframe:
                        cut = i
                for _ in range(cut):
                    self._pre.popleft()

    # ---- νήμα
    def _run(self):
        backoff = 1.0
        live = "://" in self.url
        opts = {"rtsp_transport": self.transport, "fflags": "nobuffer", "flags": "low_delay",
                "max_delay": "500000"} if live else {}
        while not self.stop_evt.is_set():
            self.status = T("Σύνδεση…")
            try:
                c = av.open(self.url, options=opts, timeout=(8.0, 8.0))
            except Exception as e:  # noqa: BLE001
                self.status = T("{0} — νέα προσπάθεια σε λίγο").format(friendly_error(e))
                self.stop_evt.wait(backoff)
                backoff = min(backoff * 2, 15)
                continue
            try:
                if not c.streams.video:
                    raise RuntimeError(T("Η ροή δεν έχει εικόνα"))
                vs = c.streams.video[0]
                vs.thread_type = "AUTO"
                as_ = c.streams.audio[0] if c.streams.audio else None
                self.has_audio = as_ is not None
                self.info = vs.codec_context.name.upper().replace("HEVC", "H.265").replace("H264", "H.264")
                if as_ is not None:
                    self.info += T(" · ήχος")
                resampler = av.AudioResampler(format="s16", layout="mono", rate=AudioOut.RATE) if as_ else None
                backoff = 1.0
                t0 = w0 = None
                synced = False               # περίμενε keyframe όταν ξαναρχίζει η αποκωδικοποίηση
                for pkt in c.demux(*([vs] + ([as_] if as_ is not None else []))):
                    if self.stop_evt.is_set():
                        break
                    if pkt.size == 0:
                        continue
                    tap = bool(self.recorders) or self.pre_seconds > 0
                    if pkt.stream is vs:
                        self.last_packet_t = time.time()
                        if not live and pkt.dts is not None:   # αρχεία: κανονική ταχύτητα
                            t = float(pkt.dts * pkt.time_base)
                            if t0 is None:
                                t0, w0 = t, time.monotonic()
                            d = (t - t0) - (time.monotonic() - w0)
                            if d > 0:
                                self.stop_evt.wait(min(d, 1.0))
                        if self.decode:
                            synced = synced or pkt.is_keyframe
                            if synced:
                                try:
                                    frames = pkt.decode()
                                except Exception:
                                    frames = []
                                for f in frames:
                                    self._publish(f)
                        else:
                            synced = False
                            self.status = ""
                        self._tap("v", pkt, vs, as_)
                    elif as_ is not None and (self.audio_on or tap):
                        try:
                            frames = pkt.decode()
                        except Exception:
                            frames = []
                        for f in frames:
                            self._tap("a", f, vs, as_)
                            if self.audio_on:
                                for rf in resampler.resample(f):
                                    self.audio.push(self, rf.to_ndarray().reshape(-1).astype(np.int16, copy=False))
            except Exception as e:  # noqa: BLE001
                self.status = f"{friendly_error(e)}"
            finally:
                # τα κρατημένα πακέτα ανήκουν σε σύνδεση που κλείνει: νέα εγγραφή δεν μπορεί να ξεκινήσει από αυτά
                with self.rec_lock:
                    self._pre.clear()
                    self._src = (None, None)
                try:
                    c.close()
                except Exception:
                    pass
            if not self.stop_evt.is_set():
                if live:
                    self.status = T("Χάθηκε το σήμα — επανασύνδεση…")
                self.stop_evt.wait(1.0 if live else 0.05)

    def _publish(self, f):
        now = time.time()
        self._fps_n += 1
        if now - self._fps_t >= 2:
            self.fps = self._fps_n / (now - self._fps_t)
            self._fps_n, self._fps_t = 0, now
        self.motion.feed(f, now)
        W, H = f.width, f.height
        arr = None
        if self.display and (not self.max_fps or now >= self._next_view):
            if self.max_fps:
                self._next_view = max(self._next_view + 1 / self.max_fps, now)
            arr = render_frame(f, self.target, self.view_rect, self.fill)
        with self.lock:
            self.last_frame = f
            self.last_frame_t = now
            self.status = ""
            self.resolution = f"{W}x{H}"
            if arr is not None:
                self.view = arr
                self.view_id += 1

    def snapshot_image(self) -> Image.Image | None:
        with self.lock:
            f = self.last_frame
        return f.to_image() if f is not None else None


def crop_rect(W, H, target, rect, fill):
    """Το κομμάτι της εικόνας (0..1) που φαίνεται, αν το πλαίσιο γεμίζει χωρίς μαύρες λωρίδες."""
    x0, y0, x1, y1 = rect
    if fill:
        a, b = (x1 - x0) * W / max((y1 - y0) * H, 1e-6), target[0] / max(target[1], 1)
        if a > b:
            d = (x1 - x0) * (1 - b / a) / 2
            x0, x1 = x0 + d, x1 - d
        else:
            d = (y1 - y0) * (1 - a / b) / 2
            y0, y1 = y0 + d, y1 - d
    return x0, y0, x1, y1


def render_frame(f, target, rect=(0.0, 0.0, 1.0, 1.0), fill=False) -> np.ndarray:
    """RGB στο μέγεθος του πλαισίου."""
    tw, th = target
    W, H = f.width, f.height
    x0, y0, x1, y1 = crop_rect(W, H, target, rect, fill)
    if (x0, y0, x1, y1) == (0.0, 0.0, 1.0, 1.0):
        s = min(tw / W, th / H)
        nw, nh = max(2, int(W * s)) & ~1, max(2, int(H * s)) & ~1
        return f.reformat(width=nw, height=nh, format="rgb24", interpolation="BILINEAR").to_ndarray()
    full = f.to_ndarray(format="rgb24")
    cx0, cy0 = int(x0 * W), int(y0 * H)
    cx1, cy1 = max(cx0 + 2, round(x1 * W)), max(cy0 + 2, round(y1 * H))
    crop = full[cy0:cy1, cx0:cx1]
    ch, cw = crop.shape[:2]
    s = min(tw / cw, th / ch)
    size = (tw, th) if fill else (max(2, int(cw * s)), max(2, int(ch * s)))
    return np.asarray(Image.fromarray(np.ascontiguousarray(crop)).resize(size, Image.BILINEAR))


class StreamPool:
    """Ανοίγει και κλείνει ροές ανάλογα με το τι φαίνεται, ελέγχεται ή γράφεται. Όσες περισσεύουν μένουν
    λίγο ανοιχτές, ώστε η αλλαγή διάταξης να είναι άμεση."""

    GRACE = 20.0

    def __init__(self, audio):
        self.audio = audio
        self.transport = "tcp"
        self.streams: dict[str, Stream] = {}

    def want(self, display, detect=(), record=()):
        now = time.time()
        display = {u for u in display if u}
        decode = display | {u for u in detect if u}
        need = decode | {u for u in record if u}
        for u in need:
            st = self.streams.get(u)
            if st is None:
                st = self.streams[u] = Stream(u, self.audio, self.transport)
            st.unused_since = None
            st.display = u in display
            st.decode = u in decode
        for u, st in self.streams.items():
            if u not in need and st.unused_since is None:
                st.unused_since = now
                st.display = False

    def reap(self):
        now = time.time()
        for u in list(self.streams):
            st = self.streams[u]
            if st.unused_since is not None and now - st.unused_since > self.GRACE and not st.recorders:
                st.stop()
                del self.streams[u]

    def get(self, url) -> Stream | None:
        return self.streams.get(url)

    def close(self):
        for u in list(self.streams):
            self.streams.pop(u).stop()

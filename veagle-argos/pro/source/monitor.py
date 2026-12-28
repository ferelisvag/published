"""Ο «φύλακας»: ποιες ροές χρειάζονται, κίνηση, αυτόματες εγγραφές, ειδοποιήσεις, χώρος στον δίσκο.

Mixin της App. Τρέχει στο νήμα του UI, 4 φορές το δευτερόλεπτο, και δεν μπλοκάρει ποτέ.
"""
from __future__ import annotations

from lang import T
import os
import shutil
import threading
import time

import onvif_lite as onvif
import winsys
from base import APP_NAME, cam_opt, in_window, media_path, rec_dir, valid
from engine import Recorder, mask_array


class EventWatcher:
    """Κίνηση όπως την ανιχνεύει η ίδια η κάμερα (συμβάντα ONVIF). Κάθε αποτυχία ξαναδοκιμάζεται αραιά."""

    def __init__(self, cam):
        self.last_t = 0.0
        self.what = ""
        self.ok = False            # έχει απαντήσει σωστά έστω μία φορά πρόσφατα
        self.proven = False        # έχει στείλει έστω ένα σήμα κίνησης (μερικές απαντούν αλλά δεν στέλνουν ποτέ)
        self.status = T("Σύνδεση…")
        self.stop_evt = threading.Event()
        self.key = (cam.get("address"), cam.get("user"), cam.get("password"))
        threading.Thread(target=self._run, args=self.key, daemon=True).start()

    @property
    def trusted(self) -> bool:
        return self.ok and self.proven

    def _run(self, address, user, password):
        wait = 5
        while not self.stop_evt.is_set():
            o = sub = None
            try:
                o = onvif.OnvifPro(address, user or "", password or "", timeout=8)
                o.sync_time()
                sub = o.subscribe()
                wait, drops = 5, 0
                renew, active, since = time.time() + 240, set(), 0.0
                while not self.stop_evt.is_set():
                    try:
                        evs = o.pull(sub)
                        self.ok, self.status, drops = True, T("Συνδεδεμένο"), 0
                    except onvif.OnvifError as e:
                        # κάποιες Tapo κλείνουν τη σύνδεση αντί να πουν «κανένα νέο»
                        if "closed connection" not in str(e) or drops > 60:
                            raise
                        drops += 1
                        if drops > 3:
                            self.ok, self.status = False, T("Η κάμερα δεν παραδίδει συμβάντα· ελέγχεται η εικόνα")
                        evs = []
                        self.stop_evt.wait(1.0)
                    now = time.time()
                    for name, on in evs:
                        if on:
                            active.add(name)
                            self.proven = True
                            since, self.what = now, name
                        else:
                            active.discard(name)
                    # αν χαθεί το «τέλος», μη μείνει ενεργή για πάντα
                    if active and now - since < 120:
                        self.last_t = now
                    if now > renew:
                        o.renew(sub)
                        renew = now + 240
            except Exception as e:  # noqa: BLE001
                self.ok, self.status = False, str(e)
                self.stop_evt.wait(wait)
                wait = min(wait * 2, 300)
            finally:
                if o is not None and sub:
                    try:
                        o.unsubscribe(sub)
                    except Exception:
                        pass

    def stop(self):
        self.stop_evt.set()


class Monitor:
    def init_monitor(self):
        self.auto: dict[str, dict] = {}           # αυτόματες εγγραφές: id → {rec, url, kind}
        self.mstate: dict[str, dict] = {}         # κατάσταση κίνησης ανά κάμερα
        self.watchers: dict[str, EventWatcher] = {}
        self.popup: dict | None = None
        self.low_space = False
        self._next_mon = 0.0
        self._next_space = 0.0
        self._next_clean = time.time() + 60
        self._cleaning = False

    # ---------------------------------------------------------------- τι χρειάζεται κάθε κάμερα
    def motion_on(self, cam) -> bool:
        c = self.cfg
        return (c["motion_enabled"] and cam.get("motion", "off") != "off"
                and (not c["motion_schedule"] or in_window(c["motion_from"], c["motion_to"])))

    def rec_url(self, cam) -> str:
        which = "sub" if self.cfg["rec_quality"] == "sd" and cam.get("sub") else "main"
        return self.full_url(cam, which)

    def detect_url(self, cam) -> str:
        """Η ροή που ελέγχεται: αυτή που ήδη φαίνεται, αλλιώς η ελαφριά (αν χρειάζεται στο παρασκήνιο)."""
        shown = next((t.url for t in self.tiles if t.cam is cam and t.url), "") if not self.hidden else ""
        if shown:
            return shown
        needs = self.cfg["motion_background"] or any(
            cam_opt(self.cfg, cam, k) for k in ("rec_motion", "snap_motion", "notify", "sound", "motion_popup"))
        return self.full_url(cam, "sub" if cam.get("sub") else "main") if needs else ""

    def sync_streams(self):
        """Ένα σημείο που αποφασίζει ποιες ροές είναι ανοιχτές και πώς δουλεύει η καθεμία."""
        cfg = self.cfg
        display = [] if self.hidden else [t.url for t in self.tiles]
        detect, record, pre, det_cam, watch = [], list(self.rec_urls.values()), {}, {}, {}
        record += [a["url"] for a in self.auto.values()]
        for cam in self.cams:
            if cam_opt(cfg, cam, "rec_continuous") and not self.low_space:
                record.append(self.rec_url(cam))
            if not self.motion_on(cam):
                continue
            src = cam.get("motion_source", "image")
            w = self.watchers.get(cam["id"])
            if src != "camera" or not cam.get("address") or w is None or not w.trusted:   # δικλίδα: ποτέ ακάλυπτη
                u = self.detect_url(cam)
                if u:
                    detect.append(u)
                    det_cam[u] = cam
            if src in ("camera", "both") and cam.get("address"):
                watch[cam["id"]] = cam
            if cam_opt(cfg, cam, "rec_motion") and not self.low_space:
                u = self.rec_url(cam)
                if cfg["rec_pre"] > 0:
                    record.append(u)
                    pre[u] = float(cfg["rec_pre"])
        self.pool.transport = cfg["rtsp_transport"]
        self.pool.want(display, detect, record)
        many = len(self.tiles) > 1
        for u, st in self.pool.streams.items():
            st.max_fps = cfg["grid_fps"] if many else 0
            st.fill = cfg["fill_tile"]
            st.pre_seconds = pre.get(u, 0.0)
            m, cam = st.motion, det_cam.get(u)
            m.level = cfg["motion_" + cam["motion"]] / 100 if cam else 0.0
            if cam:
                m.pixel, m.hits, m.interval = cfg["motion_pixel"], cfg["motion_hits"], cfg["motion_interval"] / 1000
                m.ignore_light = cfg["motion_ignore_light"]
                m.mask = mask_array(cam.get("mask"))
        for cid in list(self.watchers):
            c = watch.get(cid)
            if c is None or self.watchers[cid].key != (c.get("address"), c.get("user"), c.get("password")):
                self.watchers.pop(cid).stop()
        for cid, c in watch.items():
            if cid not in self.watchers:
                self.watchers[cid] = EventWatcher(c)

    def motion_time(self, cam) -> float:
        """Πότε είδε τελευταία φορά κίνηση (0 = ποτέ)."""
        st = self.pool.get(self.detect_url(cam))
        w = self.watchers.get(cam["id"])
        src = cam.get("motion_source", "image")
        by_image = src != "camera" or w is None or not w.trusted
        a = st.motion.last_t if st is not None and by_image else 0.0
        return max(a, w.last_t if w else 0.0, self.mstate.get(cam["id"], {}).get("last", 0.0))

    # ---------------------------------------------------------------- βρόχος
    def monitor(self, now):
        if now < self._next_mon:
            return
        self._next_mon = now + 0.25
        cfg = self.cfg
        if now >= self._next_space:
            self._next_space = now + 20
            self.check_space()
            self.sync_streams()                     # πιάνει και την αλλαγή ωραρίου
        for cam in self.cams:
            cid = cam["id"]
            s = self.mstate.setdefault(cid, {"active": False, "last": 0.0, "alert": 0.0, "offline": False})
            on = self.motion_on(cam)
            if on:
                s["last"] = self.motion_time(cam)
            active = on and now - s["last"] < cfg["rec_post"]
            if active and not s["active"]:
                self.motion_started(cam, s, now)
            s["active"] = active
            # αυτόματη εγγραφή: η συνεχής έχει προτεραιότητα από την εγγραφή κίνησης
            want = None
            if not self.low_space:
                if cam_opt(cfg, cam, "rec_continuous"):
                    want = "continuous"
                elif active and cam_opt(cfg, cam, "rec_motion"):
                    want = "motion"
            a = self.auto.get(cid)
            if a and (a["kind"] != want or a["url"] != self.rec_url(cam) or a["rec"].closed):
                if a["rec"].error:
                    self.show_toast(T("Σταμάτησε η εγγραφή: {0} — {1}").format(cam['name'], a['rec'].error))
                    s["retry"] = now + 30
                self.stop_auto(cid)
                a = None
            if want and not a and now >= s.get("retry", 0):
                self.start_auto(cam, want)
            self.check_offline(cam, s, now)
        self.check_popup(now)
        if now >= self._next_clean and not self._cleaning:
            self._next_clean = now + 600
            if cfg["clean"]:
                self.run_cleanup()

    def make_recorder(self, cam, kind) -> Recorder:
        cfg, lib = self.cfg, self.library
        tag = {"motion": "_motion", "continuous": "_247"}.get(kind, "")
        cam = {"id": cam["id"], "name": cam.get("name", "")}

        def new_path():
            p = media_path(cfg, "rec", cam["name"], tag, ".mp4")
            lib.add(p, kind, cam, time.time(), time.time())     # από την αρχή, ώστε να είναι γνωστό και μετά από διακοπή
            return p
        minutes = cfg["rec_max"] if kind == "motion" else cfg["rec_split"]
        return Recorder(new_path, minutes * 60, cfg["rec_audio"], lambda p, a, b: lib.add(p, kind, cam, a, b))

    def start_auto(self, cam, kind):
        url = self.rec_url(cam)
        if not url:
            return
        rec = self.make_recorder(cam, kind)
        self.auto[cam["id"]] = {"rec": rec, "url": url, "kind": kind}
        self.sync_streams()
        self.pool.get(url).attach(rec, with_pre=kind == "motion")

    def stop_auto(self, cid):
        a = self.auto.pop(cid, None)
        if a:
            st = self.pool.get(a["url"])
            if st is not None:
                st.detach(a["rec"])
            threading.Thread(target=a["rec"].close, daemon=True).start()
            self.sync_streams()

    # ---------------------------------------------------------------- κίνηση
    def quiet_now(self) -> bool:
        c = self.cfg
        return c["quiet"] and in_window(c["quiet_from"], c["quiet_to"])

    def motion_started(self, cam, s, now):
        cfg = self.cfg
        if cam_opt(cfg, cam, "snap_motion") and not self.low_space:
            self.save_snapshot(cam, "motion_snap")
        if now - s["alert"] >= cfg["alert_gap"] and not self.quiet_now():
            did = False
            if cam_opt(cfg, cam, "notify"):
                self.notify_cam = cam["id"]
                self.tray.notify(T("Κίνηση: {0}").format(cam['name']), time.strftime("%H:%M:%S") + T(" · πάτησε για άνοιγμα"))
                did = True
            if cam_opt(cfg, cam, "sound"):
                winsys.play_sound(cfg["sound_file"])
                did = True
            if did:
                s["alert"] = now
        if cam_opt(cfg, cam, "motion_popup"):
            self.open_popup(cam, now)

    def open_popup(self, cam, now):
        until = now + self.cfg["motion_popup_secs"]
        if self.popup:
            if self.popup["cid"] == cam["id"]:
                self.popup["until"] = until
            return
        if self.hidden or self.cfg["layout"] == "1x1" or cam not in self.view:
            return
        self.popup = {"cid": cam["id"], "until": until, "back": (self.cfg["layout"], self.cfg["page"])}
        self.cfg["layout"], self.cfg["page"] = "1x1", self.view.index(cam)
        self.build_wall()

    def check_popup(self, now):
        p = self.popup
        if not p:
            return
        if self.mstate.get(p["cid"], {}).get("active"):
            p["until"] = max(p["until"], now + 2)
        if now > p["until"]:
            self.close_popup()

    def close_popup(self, rebuild=True):
        p, self.popup = self.popup, None
        if p:
            self.cfg["layout"], self.cfg["page"] = p["back"]
            if rebuild:
                self.build_wall()

    # ---------------------------------------------------------------- απώλεια κάμερας
    def check_offline(self, cam, s, now):
        if not self.cfg["notify_offline"]:
            s["offline"] = False
            return
        urls = {self.full_url(cam, "main"), self.full_url(cam, "sub")} - {""}
        sts = [x for x in (self.pool.get(u) for u in urls) if x is not None and x.unused_since is None]
        if not sts:
            return                                     # δεν την παρακολουθούμε τώρα
        seen = max(x.last_packet_t or x.t_open for x in sts)
        off = now - seen > self.cfg["offline_secs"]
        if off and not s["offline"]:
            self.show_toast(T("Χάθηκε η κάμερα {0}").format(cam['name']))
            if not self.quiet_now():
                self.tray.notify(T("Χάθηκε η κάμερα: {0}").format(cam['name']), T("Δεν στέλνει εικόνα από ") + time.strftime("%H:%M", time.localtime(seen)))
        s["offline"] = off

    # ---------------------------------------------------------------- δίσκος
    def check_space(self):
        need = self.cfg["min_free_gb"]
        d = rec_dir(self.cfg)
        while d and not os.path.isdir(d) and os.path.dirname(d) != d:
            d = os.path.dirname(d)
        try:
            free = shutil.disk_usage(d).free / 1024 ** 3
        except OSError:
            return
        # μικρό περιθώριο στην επιστροφή, ώστε να μην αναβοσβήνει γύρω από το όριο
        low = need > 0 and free < need + (1 if self.low_space else 0)
        if low and not self.low_space:
            self._next_clean = 0
            auto = any(cam_opt(self.cfg, c, k) for c in self.cams for k in ("rec_motion", "rec_continuous"))
            if auto:
                self.show_toast(T("Λίγος χώρος στον δίσκο ({0:.1f} GB): σταμάτησαν οι αυτόματες εγγραφές").format(free), 8000)
                self.tray.notify(APP_NAME, T("Λίγος χώρος στον δίσκο ({0:.1f} GB). Σταμάτησαν οι αυτόματες εγγραφές.").format(free))
        self.low_space = low

    def busy_files(self):
        recs = [a["rec"] for a in self.auto.values()] + list(self.recordings.values())
        return [r.files[-1] for r in recs if r.files]

    def run_cleanup(self):
        self._cleaning = True
        busy = self.busy_files()

        def job():
            try:
                n = self.library.cleanup(busy)
                if n:
                    self._ui_q.put(("toast", None, T("Καθαρισμός: σβήστηκαν {0} παλιά αυτόματα αρχεία").format(n)))
            finally:
                self._cleaning = False
        threading.Thread(target=job, daemon=True).start()

    def stop_monitor(self):
        if self.popup:
            self.close_popup(rebuild=False)
        for w in self.watchers.values():
            w.stop()
        for a in list(self.auto.values()):
            a["rec"].close()
        self.auto.clear()

    def set_setting(self, key, value):
        self.cfg[key] = valid(key, value)

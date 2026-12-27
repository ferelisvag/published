"""Ρυθμίσεις ΤΗΣ κάμερας, ενιαία για όλες τις μάρκες.

Κάθε οδηγός επιστρέφει λίστα από Item και δέχεται set(key, value). Το παράθυρο φτιάχνεται από τη λίστα,
οπότε ο χρήστης βλέπει μόνο ό,τι πραγματικά υποστηρίζει η δική του κάμερα.
  ONVIF      πολλές μάρκες (εικόνα, θέσεις, επανεκκίνηση)
  Tapo       pytapo (MIT, ανεπίσημο)
  Hikvision  ISAPI, HTTP digest
  Reolink    HTTP API (JSON)
"""
from __future__ import annotations

import json
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from xml.sax.saxutils import escape

import onvif_lite as onvif


class DriverError(Exception):
    pass


@dataclass
class Item:
    key: str
    label: str
    kind: str                       # switch / number / select / action / info
    value: object = None
    group: str = "Εικόνα"
    options: dict = field(default_factory=dict)
    min: float = 0
    max: float = 100
    confirm: str = ""               # ερώτηση πριν εφαρμοστεί


def host_of(cam) -> str:
    v = (cam.get("address") or cam.get("main") or "").strip()
    return urllib.parse.urlparse(v if "://" in v else "http://" + v).hostname or ""


REBOOT = Item("reboot", "Επανεκκίνηση κάμερας", "action", group="Συσκευή",
              confirm="Η κάμερα θα χαθεί για 1–2 λεπτά. Να γίνει επανεκκίνηση;")


# ====================================================================== ONVIF

class OnvifDriver:
    name = "ONVIF"
    LABELS = {"Brightness": "Φωτεινότητα", "ColorSaturation": "Κορεσμός χρώματος", "Contrast": "Αντίθεση",
              "Sharpness": "Οξύτητα"}
    IR = {"AUTO": "Αυτόματα", "ON": "Ημέρα (έγχρωμη)", "OFF": "Νύχτα (ασπρόμαυρη)"}

    def __init__(self, cam):
        if not cam.get("address"):
            raise DriverError("Η κάμερα δεν έχει διεύθυνση ONVIF")
        self.o = onvif.OnvifPro(cam["address"], cam.get("user", ""), cam.get("password", ""))
        self.o.sync_time()

    def items(self):
        out = []
        info = self.o.info()
        if any(info.values()):
            out.append(Item("model", "Μοντέλο", "info", " ".join(v for v in info.values() if v), "Συσκευή"))
        try:
            img = self.o.imaging()
        except onvif.OnvifError as e:
            if "κωδικός" in str(e):
                raise DriverError(str(e))
            img = {}
        for k, d in img.items():
            if "options" in d:
                out.append(Item(k, "Ημέρα / νύχτα", "select", d["value"], options={o: self.IR.get(o, o) for o in d["options"]}))
            else:
                out.append(Item(k, self.LABELS[k], "number", d["value"], min=d["min"], max=d["max"]))
        out.append(REBOOT)
        return out

    def set(self, key, value):
        if key == "reboot":
            self.o.reboot()
        else:
            self.o.set_imaging(key, value)


# ====================================================================== Tapo

def _on(v):
    return str(v).lower() in ("on", "true", "1")


class TapoDriver:
    name = "Tapo"
    refused: dict = {}          # όσες δεν δέχτηκαν τα στοιχεία: μην ξαναδοκιμάζεις, θα κλειδώσουν

    def __init__(self, cam):
        key = (host_of(cam), cam.get("user"), cam.get("password"))
        if key in self.refused:
            raise DriverError(self.refused[key])
        import kasa_shim
        kasa_shim.install()
        from pytapo import Tapo
        try:
            self.t = Tapo(host_of(cam), cam.get("user", ""), cam.get("password", ""), printWarnInformation=False)
        except Exception as e:  # noqa: BLE001
            m = str(e)
            if "Invalid auth" in m or "-40211" in m or "401" in m:
                self.refused[key] = ("Αυτή η κάμερα δεν δέχεται τον χρήστη της για τις ρυθμίσεις Tapo (ζητά τον λογαριασμό "
                                     "TP-Link, που το Argos Pro δεν χρησιμοποιεί). Η εικόνα δουλεύει κανονικά και πιο κάτω "
                                     "έχεις όσες ρυθμίσεις δίνει μέσω ONVIF.")
                raise DriverError(self.refused[key]) from None
            if "uspen" in m:
                raise DriverError("Η κάμερα κλείδωσε προσωρινά τις συνδέσεις. Δοκίμασε ξανά σε μισή ώρα.") from None
            raise DriverError("Δεν απάντησε η υπηρεσία ρυθμίσεων της κάμερας") from None
        self.alarm = {}

    def items(self):
        t, out = self.t, []

        def add(fn):
            try:
                r = fn()
            except Exception:  # δεν το έχει αυτό το μοντέλο ή δεν επιτρέπεται στον χρήστη
                return
            out.extend(r if isinstance(r, list) else [r])

        def detect(key, label, get, default_sens="60"):
            def f():
                d = get()
                rows = [Item(key, label, "switch", _on(d["enabled"]), "Ανίχνευση από την κάμερα")]
                s = d.get("digital_sensitivity", d.get("sensitivity", ""))
                if str(s).isdigit():
                    rows.append(Item(key + "_s", f"{label}: ευαισθησία", "number", int(s), "Ανίχνευση από την κάμερα", min=1, max=100))
                return rows
            return f

        def alarm():
            d = t.getAlarm()
            mode = d.get("alarm_mode") or []
            self.alarm = {"on": _on(d["enabled"]), "sound": "sound" in mode or "siren" in mode, "light": "light" in mode}
            now = "both" if self.alarm["sound"] and self.alarm["light"] else ("sound" if self.alarm["sound"] else "light")
            return [Item("alarm", "Συναγερμός όταν ανιχνεύει", "switch", self.alarm["on"], "Συναγερμός"),
                    Item("alarm_mode", "Τρόπος συναγερμού", "select", now, "Συναγερμός",
                         {"both": "Ήχος και φως", "sound": "Μόνο ήχος", "light": "Μόνο φως"})]

        def audio():
            a = t.getAudioConfig()["audio_config"]
            r = []
            if "volume" in a.get("microphone", {}):
                r += [Item("mic_mute", "Μικρόφωνο ανοιχτό", "switch", not _on(a["microphone"].get("mute", "off")), "Ήχος"),
                      Item("mic", "Ένταση μικροφώνου", "number", int(a["microphone"]["volume"]), "Ήχος")]
            if "volume" in a.get("speaker", {}):
                r.append(Item("speaker", "Ένταση ηχείου", "number", int(a["speaker"]["volume"]), "Ήχος"))
            if "enabled" in a.get("record_audio", {}):
                r.append(Item("rec_audio", "Ήχος στις εγγραφές της SD", "switch", _on(a["record_audio"]["enabled"]), "Ήχος"))
            return r

        def lamp():
            modes = t.getNightVisionCapability()["image_capability"]["supplement_lamp"]["night_vision_mode_range"]
            names = {"inf_night_vision": "Υπέρυθρο (ασπρόμαυρη)", "wtl_night_vision": "Λευκό φως (έγχρωμη)",
                     "md_night_vision": "Έξυπνη (φως στην κίνηση)", "dbl_night_vision": "Διπλή",
                     "shed_night_vision": "Με το φως του χώρου"}
            cur = t.getNightVisionModeConfig()["image"]["switch"]["night_vision_mode"]
            return Item("lamp", "Φωτισμός τη νύχτα", "select", cur, options={m: names.get(m, m) for m in modes})

        def sd():
            r = []
            for d in t.getSDCard():
                for x in d.values():
                    if x.get("status") not in (None, "", "offline"):
                        st = {"normal": "κανονική", "unformatted": "χωρίς διαμόρφωση"}.get(x["status"], x["status"])
                        r.append(Item("sd", "Κάρτα SD", "info", f"{x.get('total_space', '')} · {st}", "Συσκευή"))
            return r

        add(lambda: Item("privacy", "Απόρρητο (κλείνει η εικόνα)", "switch", _on(t.getPrivacyMode()["enabled"]), "Συσκευή",
                         confirm="Η κάμερα θα σταματήσει να βλέπει μέχρι να το ξανακλείσεις. Συνέχεια;"))
        add(lambda: Item("led", "Λυχνία κάμερας (LED)", "switch", _on(t.getLED()["enabled"]), "Συσκευή"))
        add(lambda: Item("push", "Ειδοποιήσεις στο κινητό (εφαρμογή Tapo)", "switch",
                         _on(t.getNotificationsEnabled()["notification_enabled"]), "Συσκευή"))
        add(lambda: Item("daynight", "Ημέρα / νύχτα", "select", t.getDayNightMode(),
                         options={"auto": "Αυτόματα", "off": "Ημέρα (έγχρωμη)", "on": "Νύχτα"}))
        add(lamp)
        add(lambda: Item("flip", "Αναστροφή εικόνας", "switch", bool(t.getImageFlipVertical())))
        add(lambda: Item("ldc", "Διόρθωση παραμόρφωσης φακού", "switch", bool(t.getLensDistortionCorrection())))
        add(lambda: Item("freq", "Συχνότητα φωτισμού", "select", t.getLightFrequencyMode(),
                         options={"auto": "Αυτόματα", "50": "50 Hz (Ελλάδα)", "60": "60 Hz"}))
        add(detect("motion", "Κίνηση", t.getMotionDetection))
        add(detect("person", "Άνθρωπος", t.getPersonDetection))
        add(detect("vehicle", "Όχημα", t.getVehicleDetection))
        add(detect("pet", "Κατοικίδιο", t.getPetDetection))
        add(lambda: Item("track", "Αυτόματη παρακολούθηση στόχου", "switch", _on(t.getAutoTrackTarget()["enabled"]),
                         "Ανίχνευση από την κάμερα"))
        add(alarm)
        if self.alarm:
            out.append(Item("siren_on", "Σειρήνα τώρα", "action", group="Συναγερμός",
                            confirm="Θα ακουστεί δυνατά η σειρήνα της κάμερας. Συνέχεια;"))
            out.append(Item("siren_off", "Σταμάτα τη σειρήνα", "action", group="Συναγερμός"))
        add(audio)
        add(sd)
        if not out:
            raise DriverError("Η κάμερα συνδέθηκε, αλλά δεν έδωσε καμία ρύθμιση")
        out.append(REBOOT)
        return out

    def set(self, key, v):
        t = self.t
        det = {"motion": (t.setMotionDetection, t.getMotionDetection), "person": (t.setPersonDetection, t.getPersonDetection),
               "vehicle": (t.setVehicleDetection, t.getVehicleDetection), "pet": (t.setPetDetection, t.getPetDetection)}
        base = key[:-2] if key.endswith("_s") else key
        if base in det:
            setter, getter = det[base]
            if key.endswith("_s"):
                setter(_on(getter()["enabled"]), int(v))
            else:
                setter(bool(v))
        elif key in ("alarm", "alarm_mode"):
            a = dict(self.alarm)
            if key == "alarm":
                a["on"] = bool(v)
            else:
                a["sound"], a["light"] = v in ("both", "sound"), v in ("both", "light")
            if not a["sound"] and not a["light"]:
                a["sound"] = True
            t.setAlarm(a["on"], a["sound"], a["light"])
            self.alarm = a
        else:
            {"privacy": lambda: t.setPrivacyMode(bool(v)), "led": lambda: t.setLEDEnabled(bool(v)),
             "push": lambda: t.setNotificationsEnabled(bool(v)), "daynight": lambda: t.setDayNightMode(v),
             "lamp": lambda: t.setNightVisionModeConfig(v), "flip": lambda: t.setImageFlipVertical(bool(v)),
             "ldc": lambda: t.setLensDistortionCorrection(bool(v)), "freq": lambda: t.setLightFrequencyMode(v),
             "track": lambda: t.setAutoTrackTarget(bool(v)), "mic_mute": lambda: t.setMicrophone(mute=not v),
             "mic": lambda: t.setMicrophone(volume=int(v)), "speaker": lambda: t.setSpeakerVolume(int(v)),
             "rec_audio": lambda: t.setRecordAudio(bool(v)), "siren_on": t.startManualAlarm,
             "siren_off": t.stopManualAlarm, "reboot": t.reboot}[key]()


# ====================================================================== HTTP βοηθός

def _opener(url, user, password):
    pm = urllib.request.HTTPPasswordMgrWithDefaultRealm()
    pm.add_password(None, url, user, password)
    # οι κάμερες έχουν δικό τους (self-signed) πιστοποιητικό στο τοπικό δίκτυο
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return urllib.request.build_opener(urllib.request.HTTPDigestAuthHandler(pm), urllib.request.HTTPBasicAuthHandler(pm),
                                       urllib.request.HTTPSHandler(context=ctx), urllib.request.ProxyHandler({}))


# ====================================================================== Hikvision (ISAPI)

_TAG = re.compile(r"<!--.*?-->|<\?.*?\?>|<(/?)([^\s/>!?]+)(?:[^>\"']|\"[^\"]*\"|'[^']*')*?(/?)>", re.S)


def _bare(tag):
    return tag.rsplit("}", 1)[-1].rsplit(":", 1)[-1]


def xml_values(xml: str) -> dict:
    """{'WDR/mode': 'close', ...} (η πρώτη εμφάνιση κάθε διαδρομής)."""
    out = {}

    def walk(e, pre):
        for c in e:
            p = pre + _bare(c.tag)
            if len(c):
                walk(c, p + "/")
            else:
                out.setdefault(p, (c.text or "").strip())
    walk(ET.fromstring(xml), "")
    return out


def xml_replace(xml: str, path: str, value: str) -> str | None:
    """Αλλάζει ΜΟΝΟ το κείμενο ενός στοιχείου και αφήνει το υπόλοιπο έγγραφο ίδιο, όπως το θέλουν οι Hikvision."""
    stack, start = [], None
    for m in _TAG.finditer(xml):
        if m.group(2) is None:
            continue
        if m.group(1):
            if start is not None and "/".join(stack[1:]) == path:
                if "<" in xml[start:m.start()]:
                    return None
                return xml[:start] + escape(value) + xml[m.start():]
            stack.pop()
            continue
        if m.group(3):
            continue
        stack.append(_bare(m.group(2)))
        if start is None and "/".join(stack[1:]) == path:
            start = m.end()
    return None


class HikvisionDriver:
    name = "Hikvision"
    IMG = "/ISAPI/Image/channels/{ch}"
    MOT = "/ISAPI/System/Video/inputs/channels/{ch}/motionDetection"
    LABELS = {
        "Color/brightnessLevel": "Φωτεινότητα", "Color/contrastLevel": "Αντίθεση", "Color/saturationLevel": "Κορεσμός χρώματος",
        "Color/hueLevel": "Απόχρωση", "Sharpness/SharpnessLevel": "Οξύτητα", "WDR/mode": "WDR (έντονες αντιθέσεις φωτός)",
        "WDR/enabled": "WDR (έντονες αντιθέσεις φωτός)",
        "WDR/WDRLevel": "Ένταση WDR", "BLC/enabled": "Αντιστάθμιση φωτός από πίσω (BLC)", "HLC/enabled": "Μείωση έντονων φώτων (HLC)",
        "IrcutFilter/IrcutFilterType": "Ημέρα / νύχτα", "IrcutFilter/nightToDayFilterLevel": "Ευαισθησία ημέρας/νύχτας",
        "NoiseReduce/mode": "Μείωση θορύβου", "NoiseReduce/GeneralMode/generalLevel": "Ένταση μείωσης θορύβου",
        "SupplementLight/supplementLightMode": "Φωτισμός τη νύχτα", "SupplementLight/irLightBrightness": "Ένταση υπέρυθρου",
        "SupplementLight/whiteLightBrightness": "Ένταση λευκού φωτός", "Dehaze/DehazeMode": "Καθαρισμός ομίχλης",
        "powerLineFrequency/powerLineFrequencyMode": "Συχνότητα φωτισμού", "corridor/enabled": "Κάθετη λήψη (διάδρομος)",
        "WhiteBalance/WhiteBalanceStyle": "Ισορροπία λευκού", "Shutter/ShutterLevel": "Ταχύτητα κλείστρου",
        "Gain/GainLevel": "Ενίσχυση (gain)", "EIS/enabled": "Σταθεροποίηση εικόνας",
    }
    OPT = {"open": "Ανοιχτό", "close": "Κλειστό", "auto": "Αυτόματα", "day": "Ημέρα (έγχρωμη)", "night": "Νύχτα (ασπρόμαυρη)",
           "schedule": "Με ωράριο", "irLight": "Υπέρυθρο", "colorVuWhiteLight": "Λευκό φως (έγχρωμη)",
           "eventIntelligence": "Έξυπνο", "general": "Γενική", "advanced": "Προχωρημένη", "manual": "Χειροκίνητα",
           "50hz": "50 Hz (Ελλάδα)", "60hz": "60 Hz"}

    def __init__(self, cam, base=None):
        self.ch = str(cam.get("hik_channel") or 1)
        self.base = base or cam.get("api_url") or f"http://{host_of(cam)}"
        self.o = _opener(self.base, cam.get("user", ""), cam.get("password", ""))

    def _req(self, path, body=None) -> str:
        r = urllib.request.Request(self.base + path.format(ch=self.ch), data=body.encode("utf-8") if body is not None else None,
                                   method="PUT" if body is not None else "GET", headers={"Content-Type": "application/xml"})
        try:
            with self.o.open(r, timeout=8) as f:
                return f.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            txt = e.read().decode("utf-8", "replace")
            if e.code == 401:
                raise DriverError("Λάθος χρήστης ή κωδικός") from None
            sub = re.search(r"<subStatusCode>([^<]+)", txt)
            sub = sub.group(1) if sub else ""
            msg = {"lowPrivilege": "Ο χρήστης δεν έχει δικαίωμα αλλαγής ρυθμίσεων στην κάμερα",
                   "WDRNotDisable": "Κλείσε πρώτα το WDR", "MutexWithWDR": "Δεν γίνεται μαζί με το WDR",
                   "BLCNotDisable": "Κλείσε πρώτα το BLC", "HLCNotDisable": "Κλείσε πρώτα το HLC",
                   "notSupport": "Δεν το υποστηρίζει η κάμερα"}.get(sub, f"Η κάμερα το αρνήθηκε ({sub or e.code})")
            raise DriverError(msg) from None
        except (urllib.error.URLError, OSError):
            raise DriverError("Δεν απαντά η υπηρεσία ρυθμίσεων (ISAPI) της κάμερας") from None

    def items(self):
        out = []
        info = xml_values(self._req("/ISAPI/System/deviceInfo"))
        out.append(Item("model", "Μοντέλο", "info", f"{info.get('model', '')} · {info.get('firmwareVersion', '')}", "Συσκευή"))
        try:
            now = xml_values(self._req(self.IMG))
            caps = ET.fromstring(self._req(self.IMG + "/capabilities"))
        except (DriverError, ET.ParseError):
            now, caps = {}, None
        seen = set()

        def walk(e, pre):
            for c in e:
                p = pre + _bare(c.tag)
                if len(c):
                    walk(c, p + "/")
                # μόνο όσα ξέρουμε να ονομάσουμε και όσα έχουν τώρα τιμή: αυτά αλλάζουν με ασφάλεια
                if p in seen or p not in self.LABELS or p not in now:
                    continue
                seen.add(p)
                opts = [x.strip() for x in (c.get("opt") or "").split(",") if x.strip()]
                if opts and {x.lower() for x in opts} == {"true", "false"}:
                    out.append(Item("img:" + p, self.LABELS[p], "switch", now[p].lower() == "true"))
                elif len(opts) > 1:
                    out.append(Item("img:" + p, self.LABELS[p], "select", now[p], options={x: self.OPT.get(x, x) for x in opts}))
                elif c.get("min") and c.get("max"):
                    try:
                        out.append(Item("img:" + p, self.LABELS[p], "number", float(now[p]), min=float(c.get("min")), max=float(c.get("max"))))
                    except ValueError:
                        pass
        if caps is not None:
            walk(caps, "")
            # στα νέα μοντέλα κάποιοι διακόπτες λείπουν από τις δυνατότητες, αλλά υπάρχουν στις τωρινές τιμές
            for p, label in self.LABELS.items():
                if p in now and p not in seen and now[p].lower() in ("true", "false") and not (p == "WDR/enabled" and "WDR/mode" in now):
                    out.append(Item("img:" + p, label, "switch", now[p].lower() == "true"))
            # ...και ο φωτισμός έχει δική του διεύθυνση
            sup = next((c for c in caps if _bare(c.tag) == "SupplementLight"), None)
            if sup is not None and not any(p.startswith("SupplementLight/") for p in now):
                try:
                    now = {"SupplementLight/" + k: v for k, v in xml_values(self._req(self.IMG + "/supplementLight")).items()}
                    n = len(out)
                    walk(sup, "SupplementLight/")
                    for i in out[n:]:
                        i.key = i.key.replace("img:SupplementLight/", "sup:")
                except (DriverError, ET.ParseError):
                    pass
        try:
            m = xml_values(self._req(self.MOT))
            g = "Ανίχνευση από την κάμερα"
            if "enabled" in m:
                out.append(Item("mot:enabled", "Κίνηση", "switch", m["enabled"].lower() == "true", g))
            s = m.get("MotionDetectionLayout/sensitivityLevel", "")
            if s.isdigit():
                out.append(Item("mot:MotionDetectionLayout/sensitivityLevel", "Ευαισθησία κίνησης", "number", int(s), g))
        except (DriverError, ET.ParseError):
            pass
        out.append(REBOOT)
        return out

    def set(self, key, v):
        if key == "reboot":
            self._req("/ISAPI/System/reboot", "")
            return
        kind, path = key.split(":", 1)
        url = {"img": self.IMG, "sup": self.IMG + "/supplementLight", "mot": self.MOT}[kind]
        val = ("true" if v else "false") if isinstance(v, bool) else (str(int(round(v))) if isinstance(v, float) else str(v))
        body = xml_replace(self._req(url), path, val)
        if body is None:
            raise DriverError("Η κάμερα δεν δίνει πια αυτή τη ρύθμιση. Πάτα «Ανανέωση».")
        ans = self._req(url, body)
        if ans.strip():
            r = xml_values(ans)
            if r.get("statusCode") not in (None, "1", "7") and r.get("statusString", "").upper() != "OK":
                raise DriverError(f"Η κάμερα το αρνήθηκε ({r.get('subStatusCode') or r.get('statusString')})")


# ====================================================================== Reolink (HTTP API)

class ReolinkDriver:
    name = "Reolink"

    def __init__(self, cam, base=None):
        self.base = base or cam.get("api_url") or f"https://{host_of(cam)}"
        self.o = _opener(self.base, "", "")
        self.token = "null"
        v = self._cmd("Login", {"User": {"Version": "0", "userName": cam.get("user", ""), "password": cam.get("password", "")}})
        self.token = v["Token"]["name"]
        self.cur = {}

    def _cmd(self, cmd, param, action=0):
        body = json.dumps([{"cmd": cmd, "action": action, "param": param}]).encode()
        r = urllib.request.Request(f"{self.base}/api.cgi?cmd={cmd}&token={self.token}", data=body,
                                   headers={"Content-Type": "application/json"})
        try:
            with self.o.open(r, timeout=8) as f:
                d = json.loads(f.read())[0]
        except (urllib.error.URLError, OSError):
            raise DriverError("Δεν απαντά η υπηρεσία ρυθμίσεων της Reolink (έλεγξε ότι το HTTPS είναι ενεργό στην κάμερα)") from None
        except (ValueError, LookupError):
            raise DriverError("Η κάμερα δεν μοιάζει με Reolink") from None
        if d.get("code") != 0:
            detail = (d.get("error") or {}).get("detail", "")
            raise DriverError("Λάθος χρήστης ή κωδικός" if cmd == "Login" else f"Η κάμερα το αρνήθηκε ({detail})")
        return d.get("value") or {}

    def close(self):
        """Οι Reolink δέχονται λίγες συνδέσεις μαζί: άφησε τη δική μας."""
        try:
            self._cmd("Logout", {})
        except DriverError:
            pass

    def _get(self, name):
        try:
            self.cur[name] = self._cmd("Get" + name, {"channel": 0})[name]
            return self.cur[name]
        except (DriverError, KeyError):
            return None

    def items(self):
        out = []
        for k, label in (("bright", "Φωτεινότητα"), ("contrast", "Αντίθεση"), ("saturation", "Κορεσμός χρώματος"),
                         ("hue", "Απόχρωση"), ("sharpen", "Οξύτητα")):
            d = self.cur.get("Image") or self._get("Image") or {}
            if k in d:
                out.append(Item("Image:" + k, label, "number", int(d[k]), min=0, max=255))
        d = self._get("Isp") or {}
        if "dayNight" in d:
            out.append(Item("Isp:dayNight", "Ημέρα / νύχτα", "select", d["dayNight"],
                            options={"Auto": "Αυτόματα", "Color": "Έγχρωμη", "Black&White": "Ασπρόμαυρη"}))
        for k, label in (("rotation", "Περιστροφή 180°"), ("mirroring", "Καθρέφτης")):
            if k in d:
                out.append(Item("Isp:" + k, label, "switch", bool(d[k])))
        d = self._get("IrLights") or {}
        if "state" in d:
            out.append(Item("IrLights:state", "Υπέρυθρο φως", "select", d["state"], options={"Auto": "Αυτόματα", "Off": "Κλειστό"}))
        d = self._get("WhiteLed") or {}
        if "state" in d:
            out.append(Item("WhiteLed:state", "Προβολέας", "switch", bool(d["state"])))
        if "bright" in d:
            out.append(Item("WhiteLed:bright", "Ένταση προβολέα", "number", int(d["bright"])))
        out.append(REBOOT)
        return out

    def set(self, key, v):
        if key == "reboot":
            self._cmd("Reboot", {})
            return
        name, k = key.split(":")
        cur = dict(self._cmd("Get" + name, {"channel": 0})[name], channel=0)       # φρέσκες τιμές, άλλαξε μόνο μία
        old = cur.get(k)
        cur[k] = int(v) if isinstance(old, (int, bool)) or isinstance(v, (bool, float)) else v
        self._cmd("Set" + name, {name: cur})


BRANDS = {"auto": "Αυτόματα", "tapo": "Tapo", "hikvision": "Hikvision", "reolink": "Reolink", "onvif": "Μόνο ONVIF"}
_CLS = {"tapo": TapoDriver, "hikvision": HikvisionDriver, "reolink": ReolinkDriver, "onvif": OnvifDriver}


def detect_brand(cam) -> str:
    b = cam.get("brand", "auto")
    if b in _CLS:
        return b
    try:
        m = str(onvif.OnvifCamera(cam["address"], cam.get("user", ""), cam.get("password", "")).info().get("manufacturer", "")).lower()
    except Exception:
        return "onvif"
    for key, words in (("tapo", ("tp-link", "tapo")), ("hikvision", ("hikvision", "hiwatch", "hilook")), ("reolink", ("reolink",))):
        if any(x in m for x in words):
            return key
    return "onvif"


def open_driver(cam):
    """Ο οδηγός της μάρκας. Μία μόνο προσπάθεια σύνδεσης: πολλές αποτυχίες κλειδώνουν την κάμερα."""
    return _CLS[detect_brand(cam)](cam)

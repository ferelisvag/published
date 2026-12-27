from common import *
import json, re, threading, hashlib, http.server, drivers, onvif_lite as onvif, xml.etree.ElementTree as ET
rep = json.load(open(sys.argv[1], encoding="utf-8")); docs = {}
def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k.startswith("/ISAPI") and isinstance(v, dict) and "body" in v: docs[k] = "\r\n".join(v["body"])
            else: walk(v)
    elif isinstance(o, list): [walk(x) for x in o]
walk(rep); I = "/ISAPI/Image/channels/1"
if I not in docs:   # το δείγμα έχει μόνο τη λίστα καναλιών
    docs[I] = '<?xml version="1.0" encoding="UTF-8"?>\n' + re.search(r"<ImageChannel .*?</ImageChannel>", docs["/ISAPI/Image/channels"], re.S).group(0)
docs.setdefault("/ISAPI/System/deviceInfo", "<DeviceInfo><model>DS-TEST</model><firmwareVersion>V5</firmwareVersion></DeviceInfo>")
docs.setdefault(I + "/supplementLight", '<SupplementLight version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema"><supplementLightMode>irLight</supplementLightMode><irLightBrightness>80</irLightBrightness></SupplementLight>')
M = "/ISAPI/System/Video/inputs/channels/1/motionDetection"
docs.setdefault(M, '<MotionDetection version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema"><enabled>true</enabled><MotionDetectionLayout><sensitivityLevel>40</sensitivityLevel></MotionDetectionLayout></MotionDetection>')
puts = []; reo = {"Image": {"channel": 0, "bright": 128, "contrast": 120}, "Isp": {"channel": 0, "dayNight": "Auto", "rotation": 0, "antiFlicker": "50HZ"}, "IrLights": {"state": "Auto"}}; sets = []
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def out(s, code, b, **h):
        b = b.encode(); s.send_response(code); [s.send_header(k.replace("_", "-"), v) for k, v in h.items()]
        s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def ok(s):
        a = s.headers.get("Authorization", ""); md = lambda x: hashlib.md5(x.encode()).hexdigest()
        if not a.startswith("Digest"): return False
        d = {k: v.strip('"') for k, v in re.findall(r'(\w+)=("[^"]*"|[^,\s]+)', a)}
        h = md(":".join([md("admin:cam:pw1"), d["nonce"]] + ([d["nc"], d["cnonce"], d["qop"]] if "qop" in d else []) + [md(f"{s.command}:{d['uri']}")]))
        return h == d["response"]
    def body(s): return s.rfile.read(int(s.headers.get("Content-Length") or 0)).decode()
    def do_GET(s):
        if not s.ok(): return s.out(401, "", WWW_Authenticate='Digest realm="cam", nonce="abc", qop="auth"')
        s.out(200, docs[s.path]) if s.path in docs else s.out(404, "<ResponseStatus><statusCode>4</statusCode><subStatusCode>notSupport</subStatusCode></ResponseStatus>")
    def do_PUT(s):
        b = s.body()
        if not s.ok(): return s.out(401, "", WWW_Authenticate='Digest realm="cam", nonce="abc", qop="auth"')
        if re.search(r"<WDR [^>]*>\s*<enabled>false", b) and I == s.path: return s.out(403, "<ResponseStatus><statusCode>4</statusCode><subStatusCode>BLCNotDisable</subStatusCode></ResponseStatus>")
        puts.append((s.path, docs.get(s.path), b)); docs[s.path] = b; s.out(200, "<ResponseStatus><statusCode>1</statusCode><statusString>OK</statusString></ResponseStatus>")
    def do_POST(s):
        q = json.loads(s.body())[0]; c = q["cmd"]; R = lambda v, code=0: s.out(200, json.dumps([{"cmd": c, "code": code, "value": v}]))
        if c == "Login": return R({"Token": {"name": "T1"}}) if q["param"]["User"]["password"] == "pw1" else s.out(200, json.dumps([{"cmd": c, "code": 1, "error": {"detail": "login failed"}}]))
        if "token=T1" not in s.path: return s.out(200, json.dumps([{"cmd": c, "code": 1, "error": {"detail": "please login first"}}]))
        if c[:3] == "Get" and c[3:] in reo: return R({c[3:]: reo[c[3:]]})
        if c[:3] == "Set": reo[c[3:]] = q["param"][c[3:]]; sets.append(c); return R({"rspCode": 200})
        if c == "Logout": sets.append(c); return R({})
        s.out(200, json.dumps([{"cmd": c, "code": 1, "error": {"detail": "not support"}}]))
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{srv.server_port}"; cam = {"user": "admin", "password": "pw1", "api_url": url, "brand": "hikvision", "main": "rtsp://127.0.0.1/x"}
h = drivers.open_driver(cam); it = {i.key: i for i in h.items()}
print("   Hikvision:", ", ".join(f"{i.label}={i.value}" for i in it.values()))
check("Hikvision: διαβάζει ρυθμίσεις πραγματικού μοντέλου", len(it) >= 8, len(it))
check("τιμές μέσα στις επιλογές/όρια", all((i.value in i.options) if i.kind == "select" else (i.min <= i.value <= i.max) if i.kind == "number" else True for i in it.values()), [i.label for i in it.values() if i.kind == "select" and i.value not in i.options])
num = next(k for k, i in it.items() if i.kind == "number" and k.startswith("img:")); path = num[4:]
new = int(it[num].min + (it[num].max - it[num].min) // 3); h.set(num, float(new)); p, before, after = puts[-1]
check("Hikvision: αλλάζει ΜΟΝΟ αυτό που ζητήθηκε", drivers.xml_values(after)[path] == str(new) and {k for k, v in drivers.xml_values(after).items() if drivers.xml_values(before)[k] != v} <= {path})
sw = next(k for k, i in it.items() if i.kind == "switch" and k.startswith("img:")); h.set(sw, not it[sw].value); check("Hikvision: διακόπτης", drivers.xml_values(puts[-1][2])[sw[4:]] == str(not it[sw].value).lower())
if "mot:enabled" in it:
    h.set("mot:enabled", False); check("Hikvision: κίνηση", puts[-1][0] == M and "<enabled>false</enabled>" in puts[-1][2])
h.set("sup:supplementLightMode", "close"); check("Hikvision: φωτισμός σε δική του διεύθυνση", puts[-1][0].endswith("/supplementLight") and "<supplementLightMode>close<" in puts[-1][2])
try: h.set("img:WDR/enabled", False); check("άρνηση κάμερας", False)
except drivers.DriverError as e: check("άρνηση κάμερας με καθαρό μήνυμα", "BLC" in str(e), e)
try: drivers.HikvisionDriver({**cam, "password": "x"}).items(); check("λάθος κωδικός", False)
except drivers.DriverError as e: check("λάθος κωδικός", "κωδικός" in str(e), e)
check("xml_replace: όχι λάθος στοιχείο", drivers.xml_replace("<a><B><enabled>1</enabled></B><C><x><enabled>1</enabled></x><enabled>1</enabled></C></a>", "C/enabled", "0") == "<a><B><enabled>1</enabled></B><C><x><enabled>1</enabled></x><enabled>0</enabled></C></a>")
r = drivers.open_driver({**cam, "brand": "reolink"}); it = {i.key: i for i in r.items()}
check("Reolink: διαβάζει", {"Image:bright", "Isp:dayNight", "Isp:rotation", "IrLights:state"} <= set(it), list(it))
r.set("Isp:dayNight", "Color"); r.set("Image:bright", 90.0); r.set("Isp:rotation", True)
check("Reolink: κρατά τα υπόλοιπα πεδία", reo["Isp"] == {"channel": 0, "dayNight": "Color", "rotation": 1, "antiFlicker": "50HZ"} and reo["Image"]["bright"] == 90 and reo["Image"]["contrast"] == 120, reo)
r.close(); check("Reolink: αποσύνδεση", sets[-1] == "Logout")
try: drivers.ReolinkDriver({**cam, "password": "z"}); check("Reolink λάθος κωδικός", False)
except drivers.DriverError as e: check("Reolink λάθος κωδικός", "κωδικός" in str(e))
ev = '<E xmlns:t="http://www.onvif.org/ver10/schema"><NotificationMessage><Topic>tns1:RuleEngine/CellMotionDetector/Motion</Topic><Message><t:Message><t:Source><t:SimpleItem Name="Rule" Value="1"/></t:Source><t:Data><t:SimpleItem Name="IsMotion" Value="%s"/></t:Data></t:Message></Message></NotificationMessage></E>'
check("συμβάντα ONVIF", onvif.parse_events(ET.fromstring(ev % "true")) == [("IsMotion", True)] and onvif.parse_events(ET.fromstring(ev % "false")) == [("IsMotion", False)])
finish()

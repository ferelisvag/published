"""Αρχεία από το κινητό στον υπολογιστή, μέσα στο ίδιο Wi-Fi.

Είναι το μόνο σημείο του Veagle Core που ακούει έξω από τον ίδιο τον υπολογιστή. Ανοίγει μόνο με κουμπί, με τυχαίο κωδικό στη διεύθυνση,
μόνο για παραλαβή, και κλείνει όταν φύγεις από τη σελίδα ή μετά από 15 λεπτά χωρίς κίνηση.
"""
import hmac
import os
import re
import secrets
import shutil
import socket
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

import psutil

from . import history
from .lang import T, current

IDLE = 15 * 60
PAGE = """<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Veagle Core</title>
<style>body{{margin:0;padding:24px;background:#050708;color:#e7ecf3;font:18px/1.5 system-ui,sans-serif}}h1{{font-size:26px}}label,button{{display:block;width:100%;box-sizing:border-box;padding:20px;border-radius:12px;background:#c8102e;color:#fff;font:600 19px system-ui;text-align:center;border:0}}
input{{position:absolute;opacity:0;width:1px;height:1px}}input:focus-visible+label{{outline:3px solid #ff8a97}}li{{padding:8px 0;overflow-wrap:anywhere}}ul{{padding-left:20px}}p{{color:#b4becb}}</style>
<h1>{title}</h1><p>{lead}</p><input id="f" type="file" multiple><label for="f">{pick}</label><ul id="l" aria-live="polite"></ul>
<script>
const words={words};const f=document.getElementById("f"),l=document.getElementById("l");
f.onchange=async()=>{{const files=[...f.files];f.disabled=true;for(const x of files){{const li=document.createElement("li");l.prepend(li);
await new Promise(done=>{{const r=new XMLHttpRequest();r.open("POST","put?name="+encodeURIComponent(x.name));r.upload.onprogress=e=>{{li.textContent=x.name+": "+Math.floor(100*e.loaded/(e.total||1))+"%"}};
r.onload=()=>{{li.textContent=x.name+": "+(r.status===200?words.ok:(r.responseText||words.bad));done()}};r.onerror=()=>{{li.textContent=x.name+": "+words.bad;done()}};r.send(x)}})}}f.value="";f.disabled=false}};
</script></html>"""


def address():
    """Η διεύθυνση αυτού του υπολογιστή στο σπίτι. Δεν στέλνεται τίποτα: τα Windows απλώς λένε από πού θα έβγαιναν."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))
            ip = s.getsockname()[0]
        except OSError:
            ip = ""
    if ip and re.match(r"10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.", ip):
        return ip
    stats = psutil.net_if_stats()
    for name, found in psutil.net_if_addrs().items():
        for a in found:
            if a.family == socket.AF_INET and a.address.startswith("192.168.") and stats.get(name) and stats[name].isup:
                return a.address
    raise ValueError(T("Δεν είσαι συνδεδεμένος σε δίκτυο σπιτιού"))


def safe(name):
    """Μόνο όνομα αρχείου, με όσα επιτρέπουν τα Windows."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name.replace("\\", "/").split("/")[-1]).strip(" .")[:150]
    stem, ext = os.path.splitext(name)
    if not name or re.fullmatch(r"(?i)con|prn|aux|nul|com\d|lpt\d", stem):
        name = "file" + ext
    return name


class Phone:
    def __init__(self):
        self.server, self.url, self.folder, self.got, self.last, self.active = None, None, None, [], 0, 0
        self.lock = threading.Lock()

    def start(self, folder, host=None):
        self.stop()
        token = secrets.token_urlsafe(9)
        ip = host or address()
        with self.lock:
            self.folder, self.got, self.last = folder, [], time.monotonic()
            self.server = ThreadingHTTPServer((ip, 0), self._handler(token))
            self.server.daemon_threads = True
            self.url = f"http://{ip}:{self.server.server_port}/{token}/"
            server = self.server
        threading.Thread(target=server.serve_forever, daemon=True).start()
        threading.Thread(target=self._watch, args=(server,), daemon=True).start()
        history.log(T(t"Λήψη από κινητό: άνοιξε για τον φάκελο {folder}"))

    def stop(self):
        with self.lock:
            server, self.server, self.url = self.server, None, None
        if server:
            server.shutdown()
            server.server_close()
            history.log(T(t"Λήψη από κινητό: έκλεισε, {len(self.got)} αρχεία"))

    def _watch(self, server):
        while self.server is server:
            time.sleep(1)
            if not self.active and time.monotonic() - self.last > IDLE:
                self.stop()

    def state(self):
        return {"on": bool(self.server), "url": self.url, "folder": self.folder, "files": self.got[-200:]}

    def save(self, name, size, read):
        name = safe(name)
        if shutil.disk_usage(self.folder).free < size + (200 << 20):
            raise ValueError(T("Δεν χωράει στον δίσκο του υπολογιστή"))
        tmp = os.path.join(self.folder, f".nexus-{uuid.uuid4().hex}.part")
        try:
            with open(tmp, "xb") as fp:
                left = size
                while left:
                    data = read(min(left, 1 << 20))
                    if not data:
                        raise ValueError(T("Η μεταφορά κόπηκε στη μέση"))
                    fp.write(data)
                    left -= len(data)
                    self.last = time.monotonic()
            stem, ext = os.path.splitext(name)
            n = 1
            while True:
                final = os.path.join(self.folder, name if n == 1 else f"{stem} {n}{ext}")
                try:
                    os.rename(tmp, final)  # στα Windows αρνείται αν υπάρχει ήδη: δεν αντικαθιστά ποτέ
                    break
                except FileExistsError:
                    n += 1
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        self.got.append({"name": os.path.basename(final), "size": size})

    def _handler(self, token):
        phone = self

        class Handler(BaseHTTPRequestHandler):
            server_version, sys_version, timeout = "VeagleCore", "", 60

            def log_message(self, *args):
                pass

            def _path(self):
                parts = unquote(urlsplit(self.path).path).split("/", 2)
                good = len(parts) == 3 and hmac.compare_digest(parts[1].encode(), token.encode())
                host = f"{self.server.server_address[0]}:{self.server.server_port}"
                return parts[2] if good and self.headers.get("Host") == host and self.headers.get("Origin") in (None, "http://" + host) else None

            def _send(self, code, text, kind="text/plain"):
                body = text.encode()
                self.send_response(code)
                for k, v in (("Content-Type", kind + "; charset=utf-8"), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"), ("Connection", "close")):
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if self._path() != "":
                    return self._send(404, "404")
                phone.last = time.monotonic()
                import json
                self._send(200, PAGE.format(lang=current(), title=T("Στείλε αρχεία στον υπολογιστή"), lead=T("Πάνε κατευθείαν στον υπολογιστή, μέσα από το Wi-Fi σου. Άφησε αυτή τη σελίδα ανοιχτή μέχρι να τελειώσει."),
                                            pick=T("Διάλεξε φωτογραφίες ή αρχεία"), words=json.dumps({"ok": T("έφτασε"), "bad": T("δεν στάλθηκε, δοκίμασε ξανά")}, ensure_ascii=False)), "text/html")

            def do_POST(self):
                if self._path() != "put":
                    return self._send(404, "404")
                try:
                    size = int(self.headers.get("Content-Length", ""))
                    if not 0 <= size <= 50 << 30:
                        raise ValueError
                except ValueError:
                    return self._send(400, T("Λάθος αίτημα"))
                name = re.search(r"(?:^|&)name=([^&]*)", urlsplit(self.path).query)
                with phone.lock:
                    phone.active += 1
                try:
                    phone.save(unquote(name[1]) if name else "", size, self.rfile.read)
                    self._send(200, "ok")
                except (ValueError, OSError) as error:
                    try:
                        self._send(400, str(error) if isinstance(error, ValueError) else T("Ο υπολογιστής δεν μπόρεσε να το αποθηκεύσει"))
                    except OSError:
                        pass  # το κινητό έφυγε στη μέση
                finally:
                    with phone.lock:
                        phone.active -= 1
        return Handler

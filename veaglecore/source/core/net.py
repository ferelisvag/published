"""Δίκτυο: ταχύτητα, διακοπές, sites, DNS, links, άνοιγμα άλλου υπολογιστή, κανάλια Wi-Fi.

Στο internet βγαίνει μόνο ό,τι ζητά ο χρήστης με κουμπί, και κάθε σελίδα γράφει πού απευθύνεται.
"""
import concurrent.futures
import ctypes
import datetime
import http.client
import ipaddress
import os
import random
import re
import socket
import ssl
import statistics
import struct
import subprocess
import threading
import time
import urllib.error
import urllib.request
from ctypes import wintypes
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import psutil

from . import history, store
from .lang import T

AGENT = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) VeagleCore", "Accept": "*/*"}
SPEED = "speed.cloudflare.com"
HIDE = 0x08000000


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def why(error):
    """Ένα σφάλμα δικτύου με απλά λόγια."""
    reason = getattr(error, "reason", error)
    if isinstance(reason, ssl.SSLCertVerificationError):
        code = reason.verify_code
        return T("Το πιστοποιητικό του έχει λήξει") if code == 10 else T("Το πιστοποιητικό του είναι για άλλη διεύθυνση") if code == 62 else T("Το πιστοποιητικό του δεν είναι έμπιστο")
    if isinstance(reason, socket.gaierror):
        return T("Δεν υπάρχει τέτοια διεύθυνση, ή δεν έχεις internet")
    if isinstance(reason, (TimeoutError, socket.timeout)):
        return T("Δεν απάντησε στην ώρα του")
    if isinstance(reason, ConnectionError):
        return T("Δεν δέχεται συνδέσεις")
    if isinstance(reason, ssl.SSLError):
        return T("Η ασφαλής σύνδεση απέτυχε")
    return T("Δεν άνοιξε")


def address(text):
    """Καθαρή διεύθυνση από ό,τι έγραψε ο χρήστης."""
    text = text.strip()
    if text and "://" not in text:
        text = "https://" + text
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https") or not parts.hostname or " " in text:
        raise ValueError(T("Γράψε μια διεύθυνση, π.χ. ferelis.gr"))
    path = urllib.request.quote(parts.path or "/", safe="/%:@!$&'()*+,;=~-._")
    query = "?" + urllib.request.quote(parts.query, safe="/%:@!$&'()*+,;=~-._?") if parts.query else ""
    try:
        host, port = parts.hostname.encode("idna").decode(), parts.port
    except ValueError:
        raise ValueError(T("Γράψε μια διεύθυνση, π.χ. ferelis.gr"))
    return f"{parts.scheme}://{host}{f':{port}' if port else ''}{path}{query}"


class _Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def ask(url, method="GET", timeout=12, follow=True):
    """(κωδικός, απάντηση ανοιχτή). Και το 404 είναι απάντηση, όχι σφάλμα."""
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(_Stay)
    try:
        answer = opener.open(urllib.request.Request(url, method=method, headers=AGENT), timeout=timeout)
        return answer.status, answer
    except urllib.error.HTTPError as error:
        return error.code, error


# --- Ταχύτητα internet
def _load(task, seconds, work, text, at):
    """Πολλές συνδέσεις μαζί για λίγα δευτερόλεπτα. Μετρά μετά το πρώτο δευτερόλεπτο, όταν έχει πάρει φόρα.

    Όπως κάνουν τα γνωστά speed test, αφήνει έξω τις πιο αργές στιγμές (30%) και τις πιο γρήγορες (10%).
    """
    total, stop, errors, lock = [0], threading.Event(), [], threading.Lock()

    def add(n):
        with lock:
            total[0] += n

    def loop():
        big = True  # η υπηρεσία μερικές φορές αφήνει τα μεγάλα κομμάτια να περιμένουν: τότε ζητά μικρά
        while not stop.is_set():
            try:
                work(add, stop, big)
            except Exception as error:
                errors.append(error)
                big = False
                stop.wait(0.2)
    for _ in range(8):
        threading.Thread(target=loop, daemon=True).start()
    samples = []
    try:
        start = time.perf_counter()
        task.wait(1.2)
        before, since = total[0], time.perf_counter()
        while (passed := time.perf_counter() - start) < seconds:
            task.wait(0.25)
            have, moment = total[0], time.perf_counter()
            samples.append(8 * (have - before) / 1e6 / (moment - since))
            before, since = have, moment
            task.step(text + f" {statistics.mean(samples[-4:]):.0f} Mbps", at + int(passed * 10), 200)
    finally:
        stop.set()
    if not total[0]:
        raise ValueError(why(errors[0]) if errors else T("Δεν απάντησε στην ώρα του"))
    samples.sort()
    return statistics.mean(samples[int(len(samples) * .3):max(1, int(len(samples) * .9))])


def speed(task, args):
    task.step(T("Μετράω την καθυστέρηση"), 0, 200)
    context, times, failed = ssl.create_default_context(), [], None
    for _ in range(10):
        task.check()
        start = time.perf_counter()
        try:
            socket.create_connection((SPEED, 443), 3).close()
            times.append((time.perf_counter() - start) * 1000)
        except OSError as error:
            failed = error
            if len(times) == 0:
                break
    if not times:
        raise ValueError(why(failed))

    def down(add, stop, big):
        connection = http.client.HTTPSConnection(SPEED, timeout=2, context=context)
        try:
            while not stop.is_set():
                connection.request("GET", f"/__down?bytes={4000000 if big else 1000000}", headers=AGENT)
                answer = connection.getresponse()
                if answer.status != 200:
                    raise OSError(answer.status)
                while not stop.is_set() and (data := answer.read1(65536)):
                    add(len(data))
        finally:
            connection.close()
    block = os.urandom(65536)

    def up(add, stop, big):
        count = 32 if big else 8
        connection = http.client.HTTPSConnection(SPEED, timeout=2, context=context)
        try:
            while not stop.is_set():
                connection.putrequest("POST", "/__up")
                for k, v in {**AGENT, "Content-Type": "application/octet-stream", "Content-Length": str(len(block) * count)}.items():
                    connection.putheader(k, v)
                connection.endheaders()
                for _ in range(count):
                    if stop.is_set():
                        return
                    connection.send(block)
                    add(len(block))
                connection.getresponse().read()
        finally:
            connection.close()
    got = _load(task, 9, down, T("Κατεβάζω:"), 10)
    sent = _load(task, 8, up, T("Ανεβάζω:"), 110)
    wait = statistics.median(times)
    past = store.get("speed")
    past = [p for p in past if isinstance(p, dict) and "when" in p][-199:]
    new = {"when": now(), "down": round(got, 1), "up": round(sent, 1), "ping": round(wait)}
    store.put("speed", [*past, new])
    return {"facts": [[T("Κατέβασμα"), f"{got:.0f} Mbps"], [T("Ανέβασμα"), f"{sent:.0f} Mbps"], [T("Καθυστέρηση"), f"{wait:.0f} ms"]],
            "notes": [T("Με Wi-Fi βγαίνει συχνά μικρότερη. Για να ελέγξεις τον πάροχο, σύνδεσε τον υπολογιστή με καλώδιο και κλείσε άλλες λήψεις.")], "tables": speed_table()}


def speed_table():
    past = list(reversed(store.get("speed")))
    if not past:
        return []
    return [{"title": T("Ιστορικό"), "heads": [T("Πότε"), T("Κατέβασμα"), T("Ανέβασμα"), T("Καθυστέρηση")],
             "rows": [[p["when"].replace("T", " ")[:16], f"{p['down']:.0f} Mbps", f"{p['up']:.0f} Mbps", f"{p['ping']} ms"] for p in past]}]


# --- Διακοπές
def _alive(hosts=("1.1.1.1", "8.8.8.8", "9.9.9.9")):
    for host in hosts:
        try:
            socket.create_connection((host, 443), 2.5).close()
            return True
        except OSError:
            continue
    return False


class _Route(ctypes.Structure):
    _fields_ = [(n, wintypes.DWORD) for n in ("dest", "mask", "policy", "hop", "index", "type", "proto", "age", "nextas", "m1", "m2", "m3", "m4", "m5")]


def gateway():
    row = _Route()
    if ctypes.windll.iphlpapi.GetBestRoute(struct.unpack("<I", socket.inet_aton("8.8.8.8"))[0], 0, ctypes.byref(row)) or not row.hop:
        return None
    return socket.inet_ntoa(struct.pack("<I", row.hop))


def ping(host, wait=1500):
    icmp = ctypes.WinDLL("iphlpapi")
    icmp.IcmpCreateFile.restype = wintypes.HANDLE
    icmp.IcmpSendEcho.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_char_p, wintypes.WORD, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD]
    icmp.IcmpCloseHandle.argtypes = [wintypes.HANDLE]
    handle, out = icmp.IcmpCreateFile(), ctypes.create_string_buffer(256)
    try:
        n = icmp.IcmpSendEcho(handle, struct.unpack("<I", socket.inet_aton(host))[0], b"nexus", 5, None, out, 256, wait)
        return bool(n) and struct.unpack_from("<I", out.raw, 4)[0] == 0
    finally:
        icmp.IcmpCloseHandle(handle)


class Outages:
    """Ελέγχει κάθε 5 δευτερόλεπτα αν υπάρχει internet και γράφει πότε κόπηκε και για πόσο."""
    EVERY = 5

    def __init__(self):
        self._stop, self.started, self.down = None, None, None
        self.lock = threading.Lock()

    @property
    def on(self):
        return bool(self._stop)

    def start(self):
        with self.lock:
            if self._stop:
                return
            self._stop, self.started, self.down = threading.Event(), now(), None
            threading.Thread(target=self._watch, args=(self._stop,), daemon=True).start()

    def stop(self):
        with self.lock:
            if self._stop:
                self._stop.set()
                self._end()
                self._log({"kind": "watch", "from": self.started, "to": now()})
                self._stop = None

    def _log(self, event):
        store.put("outages", [*store.get("outages"), event][-1000:])

    def _end(self, when=None):
        if self.down:
            self._log({"kind": "cut", **self.down, "to": when or now()})
            self.down = None

    def _watch(self, stop):
        router, last, misses, first = gateway(), time.time(), 0, None
        while not stop.wait(self.EVERY if not misses else 1):
            if time.time() - last > 60 and not misses:  # ο υπολογιστής κοιμήθηκε: δεν ξέρω τι έγινε στο μεταξύ
                with self.lock:
                    if not stop.is_set():
                        self._end(datetime.datetime.fromtimestamp(last).isoformat(timespec="seconds"))
                last = time.time()
                continue
            moment, last = now(), time.time()
            if _alive():
                with self.lock:
                    if not stop.is_set():
                        self._end(moment)
                misses, router = 0, gateway() or router
                continue
            misses += 1
            first = first if misses > 1 else moment
            if misses == 2 and not self.down:  # δύο φορές στη σειρά, για να μη μετρά μια στιγμιαία καθυστέρηση
                home = bool(router and ping(router))
                with self.lock:
                    if not stop.is_set():
                        self.down = {"from": first, "router": home}
            if misses > 2:
                misses = 2
                stop.wait(self.EVERY - 1)
                last = time.time()

    def state(self):
        rows, warn, total = [], [], 0
        events = store.get("outages")
        for e in reversed([*events, *([{"kind": "cut", **self.down, "to": None}] if self.down else [])]):
            if e.get("kind") != "cut":
                continue
            end = datetime.datetime.fromisoformat(e["to"]) if e["to"] else datetime.datetime.now()
            length = max(0, round((end - datetime.datetime.fromisoformat(e["from"])).total_seconds()))
            total += length
            rows.append([e["from"].replace("T", " "), e["to"].replace("T", " ") if e["to"] else T("ακόμα"), duration(length),
                         T("Ο πάροχος: το router απαντούσε") if e["router"] else T("Το δίκτυο του σπιτιού: ούτε το router απαντούσε")])
        watched = sum((datetime.datetime.fromisoformat(e["to"]) - datetime.datetime.fromisoformat(e["from"])).total_seconds() for e in events if e.get("kind") == "watch")
        if self.on:
            watched += (datetime.datetime.now() - datetime.datetime.fromisoformat(self.started)).total_seconds()
        return {"on": self.on, "down": bool(self.down), "facts": [[T("Παρακολούθησα συνολικά"), duration(round(watched))], [T("Διακοπές"), str(len(rows))], [T("Χωρίς internet"), duration(total)]],
                "tables": [{"heads": [T("Από"), T("Έως"), T("Διάρκεια"), T("Τι έφταιγε")], "rows": rows, "warn": warn}] if rows else []}


def duration(seconds):
    h, rest = divmod(int(seconds), 3600)
    m, s = divmod(rest, 60)
    return T(t"{h} ώρες και {m} λεπτά") if h else T(t"{m} λεπτά και {s} δευτερόλεπτα") if m else T(t"{s} δευτερόλεπτα")


# --- Sites
def certificate(host, port=443):
    """Ημέρες μέχρι να λήξει το πιστοποιητικό."""
    with socket.create_connection((host, port), 10) as s, ssl.create_default_context().wrap_socket(s, server_hostname=host) as secure:
        return int((ssl.cert_time_to_seconds(secure.getpeercert()["notAfter"]) - time.time()) // 86400)


def _site(url):
    start = time.perf_counter()
    try:
        code, answer = ask(url)
        with answer:
            answer.read(1024)
        ms, final = (time.perf_counter() - start) * 1000, answer.geturl()
    except Exception as error:
        return [url, why(error), "", ""], True
    days = None
    if urlsplit(final).scheme == "https":
        try:
            days = certificate(urlsplit(final).hostname, urlsplit(final).port or 443)
        except Exception:
            pass
    state = T("Δουλεύει") if code < 400 else T("Δεν βρέθηκε η σελίδα (404)") if code == 404 else T(t"Απαντά, αλλά με σφάλμα {code}")
    cert = T("δεν έχει, η σύνδεση δεν είναι ασφαλής") if urlsplit(final).scheme == "http" else T(t"λήγει σε {days} ημέρες") if days is not None else "?"
    return [url, state, f"{ms:.0f} ms", cert], code >= 400 or urlsplit(final).scheme == "http" or (days is not None and days < 14)


def sites(task, args):
    lines = [x for x in re.split(r"[\s,]+", args["sites"]) if x]
    if not 0 < len(lines) <= 30:
        raise ValueError(T("Γράψε από 1 έως 30 διευθύνσεις, μία σε κάθε γραμμή"))
    urls = list(dict.fromkeys(address(x) for x in lines))
    store.put("sites", lines)
    rows, warn = [], []
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for i, (row, bad) in enumerate(pool.map(_site, urls)):
            task.step(urls[i], i, len(urls))
            rows.append(row)
            if bad:
                warn.append(i)
    return {"facts": [[T("Δουλεύουν"), T(t"{len(urls) - len(warn)} από τα {len(urls)}")]],
            "notes": [T("Ένα πιστοποιητικό που λήγει σε λιγότερες από 14 ημέρες θέλει προσοχή. Συνήθως ανανεώνεται μόνο του, από την εταιρεία που φιλοξενεί το site.")] if warn else [],
            "tables": [{"heads": [T("Site"), T("Κατάσταση"), T("Χρόνος"), T("Πιστοποιητικό")], "rows": rows, "warn": warn}]}


# --- DNS
SERVERS = [("Cloudflare", "1.1.1.1"), ("Google", "8.8.8.8"), ("Quad9", "9.9.9.9"), ("OpenDNS", "208.67.222.222"), ("AdGuard", "94.140.14.14")]
NAMES = ["google.com", "youtube.com", "facebook.com", "wikipedia.org", "microsoft.com", "gov.gr", "in.gr", "amazon.com", "instagram.com", "github.com"]


def _dns_time(server, name):
    ident = random.randrange(65536)
    packet = struct.pack(">6H", ident, 0x0100, 1, 0, 0, 0) + b"".join(bytes([len(p)]) + p.encode() for p in name.split(".")) + b"\0\0\x01\0\x01"
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(1.5)
        start = time.perf_counter()
        s.sendto(packet, (server, 53))
        while True:
            data, sender = s.recvfrom(2048)
            if sender[0] == server and data[:2] == packet[:2]:
                if data[3] & 15 not in (0, 3):
                    raise OSError("dns")
                return (time.perf_counter() - start) * 1000


def my_dns():
    """Οι DNS που έχει τώρα ο υπολογιστής."""
    size, get = wintypes.ULONG(0), ctypes.windll.iphlpapi.GetNetworkParams
    get(None, ctypes.byref(size))
    data = ctypes.create_string_buffer(size.value or 1)
    if get(data, ctypes.byref(size)):
        return []
    out, at = [], ctypes.addressof(data) + (272 if ctypes.sizeof(ctypes.c_void_p) == 8 else 268)
    while at:
        text = ctypes.string_at(at + ctypes.sizeof(ctypes.c_void_p), 16).split(b"\0")[0].decode("ascii", "ignore")
        if text:
            out.append(text)
        at = ctypes.c_void_p.from_address(at).value
    return out


def dns(task, args):
    mine = [m for m in my_dns() if ":" not in m][:2]
    servers = [(T("Αυτός που έχεις τώρα"), ip) for ip in mine if ip not in [s for _, s in SERVERS]] + [(n + (T(" (τον έχεις τώρα)") if ip in mine else ""), ip) for n, ip in SERVERS]
    results = []
    for i, (name, ip) in enumerate(servers):
        times, lost = [], 0
        for n, host in enumerate(NAMES * 3):
            if n % 5 == 0:
                task.step(f"{name}, {ip}", i * 30 + n, len(servers) * 30)
            try:
                times.append(_dns_time(ip, host))
            except OSError:
                lost += 1
                if lost > 5 and not times:
                    break
        results.append((statistics.median(times) if times else 1e9, name, ip, lost))
    results.sort()
    if results[0][0] >= 1e9:
        raise ValueError(T("Κανένας DNS δεν απάντησε. Ίσως δεν έχεις internet ή το δίκτυο δεν επιτρέπει άλλους DNS."))
    return {"facts": [[T("Πιο γρήγορος"), f"{results[0][1]}, {results[0][2]}"]],
            "notes": [T("Διαφορά κάτω από 10 ms δεν φαίνεται στην πράξη. Ο DNS βρίσκει διευθύνσεις, δεν αλλάζει την ταχύτητα που κατεβάζεις."),
                      T("Ο DNS βλέπει ποια sites ανοίγεις. Quad9 και AdGuard μπλοκάρουν και γνωστά επικίνδυνα sites ή διαφημίσεις.")],
            "tables": [{"heads": ["DNS", T("Διεύθυνση"), T("Χρόνος"), T("Χάθηκαν")], "rows": [[n, ip, f"{ms:.1f} ms" if ms < 1e9 else T("δεν απάντησε"), str(lost) if ms < 1e9 else ""] for ms, n, ip, lost in results],
                        "warn": [i for i, r in enumerate(results) if r[0] >= 1e9]}]}


# --- Πού οδηγεί ένα link
def follow(task, args):
    url, chain, seen = address(args["url"]), [], set()
    code = None
    for _ in range(15):
        task.step(url)
        if url in seen:
            break
        seen.add(url)
        try:
            code, answer = ask(url, follow=False, timeout=10)
            with answer:
                target = answer.headers.get("Location")
                kind = answer.headers.get_content_type()
                head = answer.read(60000) if kind == "text/html" and not target else b""
        except Exception as error:
            chain.append([str(len(chain) + 1), url, why(error)])
            break
        chain.append([str(len(chain) + 1), url, T("στέλνει αλλού") if target and 300 <= code < 400 else T("εδώ καταλήγει") if code < 400 else T(t"εδώ καταλήγει, με σφάλμα {code}")])
        if not (target and 300 <= code < 400):
            jump = re.search(rb"(?i)<meta[^>]+http-equiv=[\"']?refresh[^>]+url=([^\"'> ]+)", head)
            if not jump:
                break
            target = jump[1].decode("utf-8", "replace")
            chain[-1][2] = T("στέλνει αλλού")
        url = urljoin(url, target)
        if urlsplit(url).scheme not in ("http", "https"):
            chain.append([str(len(chain) + 1), url[:300], T("ανοίγει εφαρμογή, όχι σελίδα")])
            break
        url = address(url)
    final = urlsplit(chain[-1][1])
    host = final.hostname or final.scheme
    notes = [T("Δεν άνοιξα τη σελίδα στον browser σου, μόνο ρώτησα πού οδηγεί. Αυτό δεν σημαίνει ότι είναι ασφαλής: δες αν το όνομα του site είναι αυτό που περιμένεις.")]
    if host and "xn--" in host:
        notes.append(T("Προσοχή: το όνομα έχει γράμματα που μοιάζουν με λατινικά αλλά δεν είναι. Έτσι μιμούνται γνωστά sites."))
    if final.scheme == "http":
        notes.append(T("Η σύνδεση δεν είναι ασφαλής (http). Μη γράψεις εκεί κωδικούς."))
    return {"facts": [[T("Καταλήγει στο"), host], [T("Στάσεις στη μέση"), str(len(chain) - 1)]], "notes": notes,
            "tables": [{"heads": ["#", T("Διεύθυνση"), T("Τι κάνει")], "rows": chain}]}


# --- Σπασμένα links
class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found, self.base = [], None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "base" and attrs.get("href"):
            self.base = attrs["href"]
        name = {"a": "href", "link": "href", "img": "src", "script": "src", "iframe": "src", "source": "src", "video": "src", "audio": "src"}.get(tag)
        if name and attrs.get(name) and not (tag == "link" and attrs.get("rel", "") in ("preconnect", "dns-prefetch")):
            self.found.append((attrs[name].strip(), {"a": "link", "img": "img"}.get(tag, "file")))


def _try(url):
    for method in ("HEAD", "GET"):
        try:
            code, answer = ask(url, method, timeout=12)
            answer.close()
        except Exception as error:
            if method == "GET":
                return None, why(error)
            continue
        if code < 400:
            return code, ""
    return code, ""


def dead_links(task, args):
    url = address(args["url"])
    task.step(url)
    try:
        code, answer = ask(url, timeout=20)
        with answer:
            final, data, kind = answer.geturl(), answer.read(8_000_000), answer.headers.get_content_type()
            charset = answer.headers.get_content_charset() or "utf-8"
    except Exception as error:
        raise ValueError(why(error))
    if code >= 400:
        raise ValueError(T(t"Η σελίδα δεν άνοιξε (σφάλμα {code})"))
    if kind not in ("text/html", "application/xhtml+xml"):
        raise ValueError(T("Αυτό δεν είναι σελίδα"))
    parser = _Links()
    try:
        parser.feed(data.decode(charset, "replace"))
    except LookupError:
        parser.feed(data.decode("utf-8", "replace"))
    base, links = urljoin(final, parser.base or ""), {}
    for link, what in parser.found:
        try:
            full = address(urljoin(base, link).split("#")[0]) if urlsplit(urljoin(base, link)).scheme in ("http", "https") else None
        except ValueError:
            full = None
        if full:
            links.setdefault(full, what)
    every = list(links.items())[:400]
    rows, unsure = [], []
    kinds = {"link": T("link"), "img": T("εικόνα"), "file": T("αρχείο της σελίδας")}
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        jobs = {pool.submit(_try, u): (u, w) for u, w in every}
        try:
            for i, job in enumerate(concurrent.futures.as_completed(jobs)):
                (u, w), (code, text) = jobs[job], job.result()
                task.step(u, i, len(every))
                if code in (401, 403, 405, 429, 999, 503):  # πολλά sites διώχνουν τα προγράμματα, όχι τους ανθρώπους
                    unsure.append([u, kinds[w], T(t"Δεν με άφησε να δω (σφάλμα {code})")])
                elif code is None or code >= 400:
                    rows.append([u, kinds[w], text or (T("Δεν υπάρχει πια (404)") if code in (404, 410) else T(t"Σφάλμα {code}"))])
        except BaseException:
            pool.shutdown(wait=False, cancel_futures=True)
            raise
    tables = [{"title": title, "heads": [T("Διεύθυνση"), T("Τι είναι"), T("Γιατί")], "rows": r, "links": [x[0] for x in r]} for title, r in ((T("Σπασμένα"), rows), (T("Δες τα εσύ"), unsure)) if r]
    return {"facts": [[T("Διευθύνσεις που έλεγξα"), str(len(every))], [T("Σπασμένα"), str(len(rows))], [T("Δεν είμαι σίγουρος"), str(len(unsure))]],
            "notes": [T("Links που εμφανίζονται μόνο όταν τρέχει ο κώδικας της σελίδας δεν φαίνονται εδώ.")] + ([T("Η σελίδα έχει πάνω από 400 διευθύνσεις. Έλεγξα τις πρώτες 400.")] if len(links) > 400 else []), "tables": tables}


# --- Άνοιγμα άλλου υπολογιστή
def mac_of(text):
    digits = re.sub(r"[^0-9a-fA-F]", "", text)
    if len(digits) != 12 or not re.fullmatch(r"[0-9a-fA-F:\-. ]+", text.strip()) or digits in ("0" * 12, "f" * 12, "F" * 12):
        raise ValueError(T("Η διεύθυνση MAC έχει 12 γράμματα και αριθμούς, π.χ. 3C-7C-3F-12-AB-90"))
    return "-".join(digits[i:i + 2] for i in range(0, 12, 2)).upper()


def neighbours():
    """Οι συσκευές που έχει δει πρόσφατα αυτός ο υπολογιστής στο δίκτυο."""
    text = subprocess.run([os.path.join(os.environ["SystemRoot"], "System32", "arp.exe"), "-a"], capture_output=True, creationflags=HIDE, timeout=20).stdout.decode("ascii", "ignore")
    out = {}
    for ip, mac in re.findall(r"(\d+\.\d+\.\d+\.\d+)\s+((?:[0-9a-f]{2}-){5}[0-9a-f]{2})", text):
        if int(mac[:2], 16) & 1 == 0 and ip != gateway():  # χωρίς ομαδικές διευθύνσεις και το router
            out[mac.upper()] = ip
    return out


def devices():
    names, seen = {d["mac"]: d["name"] for d in store.get("devices")}, neighbours()
    out = [{"mac": mac, "name": name, "ip": seen.get(mac, "")} for mac, name in names.items()]
    return out + [{"mac": mac, "name": "", "ip": ip} for mac, ip in sorted(seen.items(), key=lambda x: ipaddress.ip_address(x[1])) if mac not in names]


def wake(mac):
    mac = mac_of(mac)
    packet, sent = b"\xff" * 6 + bytes.fromhex(mac.replace("-", "")) * 16, 0
    stats = psutil.net_if_stats()
    for name, addresses in psutil.net_if_addrs().items():
        for a in addresses:
            if a.family != socket.AF_INET or not a.netmask or a.address.startswith("127.") or not stats.get(name) or not stats[name].isup:
                continue
            everyone = str(ipaddress.ip_network(f"{a.address}/{a.netmask}", strict=False).broadcast_address)
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                try:
                    s.bind((a.address, 0))
                    for target in (everyone, "255.255.255.255"):
                        for port in (9, 7):
                            s.sendto(packet, (target, port))
                    sent += 1
                except OSError:
                    continue
    if not sent:
        raise ValueError(T("Δεν είσαι συνδεδεμένος σε δίκτυο"))
    history.log(T(t"Άνοιγμα υπολογιστή: στάλθηκε σήμα στο {mac}"))


# --- Κανάλια Wi-Fi
class _Guid(ctypes.Structure):
    _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]


class _Card(ctypes.Structure):
    _fields_ = [("guid", _Guid), ("name", wintypes.WCHAR * 256), ("state", ctypes.c_int)]


class _Bss(ctypes.Structure):
    _fields_ = [("length", wintypes.ULONG), ("ssid", ctypes.c_ubyte * 32), ("phy", wintypes.ULONG), ("bssid", ctypes.c_ubyte * 6), ("type", ctypes.c_int), ("kind", ctypes.c_int), ("rssi", ctypes.c_long),
                ("quality", wintypes.ULONG), ("reg", ctypes.c_ubyte), ("beacon", ctypes.c_ushort), ("stamp", ctypes.c_uint64), ("host", ctypes.c_uint64), ("cap", ctypes.c_ushort),
                ("khz", wintypes.ULONG), ("rates", wintypes.ULONG), ("rate", ctypes.c_ushort * 126), ("ie", wintypes.ULONG), ("iesize", wintypes.ULONG)]


def channel(mhz):
    if mhz == 2484:
        return 14
    if mhz < 2500:
        return (mhz - 2407) // 5
    return (mhz - 5950) // 5 if mhz >= 5955 else (mhz - 5000) // 5


def networks(task):
    """(όνομα, MHz, σήμα dBm, δικό μου) για κάθε σημείο Wi-Fi που ακούει ο υπολογιστής."""
    try:
        wlan = ctypes.WinDLL("wlanapi")
    except OSError:
        raise ValueError(T("Αυτός ο υπολογιστής δεν έχει Wi-Fi"))
    handle, version, cards = wintypes.HANDLE(), wintypes.DWORD(), ctypes.c_void_p()
    wlan.WlanFreeMemory.argtypes = [ctypes.c_void_p]
    if wlan.WlanOpenHandle(2, None, ctypes.byref(version), ctypes.byref(handle)):
        raise ValueError(T("Αυτός ο υπολογιστής δεν έχει Wi-Fi"))
    try:
        if wlan.WlanEnumInterfaces(handle, None, ctypes.byref(cards)) or not cards.value:
            raise ValueError(T("Αυτός ο υπολογιστής δεν έχει Wi-Fi"))
        count = ctypes.c_uint32.from_address(cards.value).value
        guids = [_Card.from_address(cards.value + 8 + i * ctypes.sizeof(_Card)).guid for i in range(count)]
        guids = [_Guid.from_buffer_copy(g) for g in guids]
        wlan.WlanFreeMemory(cards)
        if not guids:
            raise ValueError(T("Αυτός ο υπολογιστής δεν έχει Wi-Fi"))
        for g in guids:
            wlan.WlanScan(handle, ctypes.byref(g), None, None, None)
        task.step(T("Ακούω ποια δίκτυα υπάρχουν γύρω"))
        task.wait(4.5)
        out, denied = [], False
        for g in guids:
            mine, length, info = None, wintypes.DWORD(), ctypes.c_void_p()
            if wlan.WlanQueryInterface(handle, ctypes.byref(g), 7, None, ctypes.byref(length), ctypes.byref(info), None) == 0 and info.value:
                mine = ctypes.string_at(info.value + 560, 6)
                wlan.WlanFreeMemory(info)
            found = ctypes.c_void_p()
            error = wlan.WlanGetNetworkBssList(handle, ctypes.byref(g), None, 3, False, None, ctypes.byref(found))
            denied = denied or error == 5
            if error or not found.value:
                continue
            for i in range(ctypes.c_uint32.from_address(found.value + 4).value):
                b = _Bss.from_address(found.value + 8 + i * ctypes.sizeof(_Bss))
                out.append((bytes(b.ssid[:b.length]).decode("utf-8", "replace") or T("(κρυφό)"), b.khz // 1000, b.rssi, bytes(b.bssid) == mine))
            wlan.WlanFreeMemory(found)
        if denied and not out:
            raise ValueError(T("Τα Windows θέλουν άδεια τοποθεσίας για να δείξουν τα δίκτυα γύρω. Ρυθμίσεις, Απόρρητο και ασφάλεια, Τοποθεσία, και άνοιξε και το «Οι εφαρμογές υπολογιστή έχουν πρόσβαση στην τοποθεσία»."))
        return out
    finally:
        wlan.WlanCloseHandle(handle, None)


def advise(found):
    """Πόσο φορτωμένο είναι κάθε κανάλι, χωρίς το δικό μου δίκτυο."""
    mine = {name for name, _, _, own in found if own}
    others = [(channel(mhz), mhz, max(0, rssi + 95)) for name, mhz, rssi, _ in found if name not in mine]
    low = {c: sum(p * max(0, 1 - abs(c - ch) / 5) for ch, mhz, p in others if mhz < 2500) for c in (1, 6, 11)}
    high = {c: sum(p for ch, mhz, p in others if 5000 < mhz < 5900 and ch // 16 == c // 16) for c in (36, 52, 100, 149)}
    return low, high


def wifi(task, args):
    found = networks(task)
    if not found:
        raise ValueError(T("Δεν άκουσα κανένα δίκτυο. Έλεγξε ότι το Wi-Fi είναι ανοιχτό."))
    low, high = advise(found)
    best, own = min(low, key=low.get), next((n for n in found if n[3]), None)
    bands = {2: "2,4 GHz", 5: "5 GHz", 6: "6 GHz"}

    def band(mhz):
        return bands[2 if mhz < 2500 else 5 if mhz < 5950 else 6]
    facts = [[T("Δίκτυα γύρω"), str(len(found))], *([[T("Το δικό σου"), T(t"{own[0]}, κανάλι {channel(own[1])} στα {band(own[1])}")]] if own else []),
             [T("Καλύτερο κανάλι στα 2,4 GHz"), str(best)]]
    if any(4900 < mhz < 5900 for _, mhz, _, _ in found):
        facts.append([T("Πιο ήσυχη περιοχή στα 5 GHz"), {36: "36–48", 52: "52–64", 100: "100–112", 149: "149–161"}[min((36, 52, 100), key=high.get)]])
    order = sorted(found, key=lambda n: -n[2])
    return {"facts": facts, "notes": [T("Το κανάλι αλλάζει από τις ρυθμίσεις του router, όχι από εδώ. Αν η συσκευή το αφήνει στο αυτόματο και το Wi-Fi πάει καλά, μην αλλάξεις κάτι."),
                                     T("Στα 2,4 GHz έχουν νόημα μόνο τα 1, 6 και 11. Τα ενδιάμεσα ενοχλούν και ενοχλούνται από δύο γείτονες.")],
            "tables": [{"heads": [T("Δίκτυο"), T("Ζώνη"), T("Κανάλι"), T("Σήμα")], "rows": [[n + (T(" (δικό σου)") if own_ else ""), band(m), str(channel(m)), f"{r} dBm"] for n, m, r, own_ in order]}]}

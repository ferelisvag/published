"""Veagle Core: τοπική εφαρμογή. Ο server ακούει μόνο στο 127.0.0.1, με νέο κωδικό σε κάθε εκκίνηση."""
import hmac
import json
import mimetypes
import os
import queue
import re
import secrets
import select
import sys
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from core import backup, companions, drop, extras, history, lang, machine, moves, net, phone, power, qr, quick, registry, space, store, tasks, together, tray
from core.jobs import Job
from core.lang import T

APP_VERSION = "2712 1845"
ROOT = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")
TYPES = {".js": "text/javascript", ".css": "text/css", ".html": "text/html", ".woff2": "font/woff2", ".png": "image/png", ".json": "application/json", ".svg": "image/svg+xml", ".txt": "text/plain"}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; "
       "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
CLOSE_GRACE, FIRST_PAGE = 6, 180


class Nexus:
    def __init__(self):
        lang.load(WEB)
        self.tools = registry.load(os.path.join(ROOT, "tools"))
        apps = os.path.join(ROOT, "apps")
        self.local = {"eye": companions.Eye(apps), "toolkit": companions.Toolkit(apps)}
        self.pc = companions.PcCheck(apps)
        self.icon = tray.Icon(ROOT)
        self.awake = quick.Awake()
        self.shutdown = quick.Shutdown(lambda: self.busy() or self.pc.running() or self.task_on())
        self.lock = threading.RLock()
        self.folders, self.plan, self.job = set(), None, None
        self.picked = set()  # αρχεία που διάλεξε ο χρήστης για τις ομάδες του
        self.space = None
        self.task, self.outages, self.phone = None, net.Outages(), phone.Phone()
        self.pages, self.empty_since = 0, time.monotonic() + FIRST_PAGE
        self.dialogs = queue.Queue()
        self.dialog_open = threading.Lock()
        self.stop = threading.Event()

    # --- σελίδα ανοιχτή / κλειστή: κάθε σελίδα κρατά μία σύνδεση, που κόβεται σίγουρα όταν κλείσει
    def page_opened(self):
        with self.lock:
            self.pages += 1

    def page_closed(self):
        with self.lock:
            self.pages -= 1
            self.empty_since = time.monotonic()

    def busy(self):
        return bool(self.job and not self.job.finished)

    def task_on(self):
        return bool(self.task and not self.task.finished)

    def in_use(self):
        return self.awake.on or self.outages.on or self.shutdown.at is not None or any(p.running() for p in self.local.values())

    def watch(self):
        last, told = time.monotonic(), False
        while not self.stop.wait(1):
            now = time.monotonic()
            with self.lock:
                if now - last > 20:  # ο υπολογιστής κοιμήθηκε: δώσε χρόνο στη σελίδα να ξανασυνδεθεί
                    self.empty_since = max(self.empty_since, now)
                last = now
                if self.pages:
                    told = False
                if self.pages or self.busy() or self.pc.running() or self.dialog_open.locked() or now - self.empty_since <= CLOSE_GRACE:
                    continue
                # Με ορατό εικονίδιο, ό,τι άνοιξε ο χρήστης συνεχίζει. Χωρίς εικονίδιο δεν θα είχε πώς να το κλείσει.
                if not (self.in_use() and tray.visible()):
                    self.stop.set()
                    continue
            # Μένει ανοιχτό για κάτι άλλο, όμως χωρίς σελίδα κανείς δεν βλέπει αυτά τα δύο.
            self.phone.stop()
            if self.task_on():
                self.task.cancel()
            if not told:
                told = True
                self.icon.say(T("Μένω ανοιχτό γιατί ") + self.why_open() + T(". Για να κλείσω, δεξί κλικ στο εικονίδιο και Έξοδος."))

    def why_open(self):
        if self.shutdown.at is not None:
            return T("τρέχει το χρονόμετρο τερματισμού")
        if self.awake.on:
            return T("κρατάω ανοιχτή την οθόνη")
        if self.outages.on:
            return T("σημειώνω τις διακοπές του internet")
        return T("χρησιμοποιείς το ") + next((p.title for p in self.local.values() if p.running()), "Veagle PC Pulse")

    # --- ενέργειες
    def api(self, name, data):
        handler = getattr(self, "do_" + name, None)
        if not handler:
            raise KeyError(name)
        return handler(data)

    def tool(self, data):
        tool = self.tools.get(data.get("tool"))
        if not tool:
            raise ValueError(T("Άγνωστο εργαλείο"))
        return tool

    def folder(self, data):
        folder = data.get("folder")
        if folder not in self.folders:
            raise ValueError(T("Διάλεξε πρώτα φάκελο"))
        if not os.path.isdir(folder):
            raise ValueError(T("Ο φάκελος δεν βρέθηκε. Αν είναι σε εξωτερικό δίσκο, έλεγξε ότι είναι συνδεδεμένος."))
        return folder

    def do_start(self, data):
        return {"version": APP_VERSION, "tools": [lang.deep(t["info"]) for t in self.tools.values()],
                **{name: [x["id"] for x in store.get(name)] for name in ("stars", "recent", "panel", "motion")},
                "busy": self.busy(), "exe": sys.executable if getattr(sys, "frozen", False) else None}

    def do_language(self, data):
        if self.busy():
            raise ValueError(T("Περίμενε να τελειώσει η εργασία που τρέχει"))
        lang.choose(data.get("lang"))
        with self.lock:
            self.plan = None  # η προεπισκόπηση έχει κείμενα στην προηγούμενη γλώσσα
        return {}

    def do_pick(self, data):
        if not self.dialog_open.acquire(blocking=False):
            raise ValueError(T("Το παράθυρο επιλογής είναι ήδη ανοιχτό. Κοίταξε πίσω από τον browser."))
        try:
            answer = queue.Queue()
            self.dialogs.put((data.get("title") or T("Διάλεξε φάκελο"), data.get("from"), answer, data.get("file") is True))
            folder = answer.get()
        finally:
            self.dialog_open.release()
        if folder and data.get("file") is True:
            self.picked.add(os.path.abspath(folder))
            return {"file": os.path.abspath(folder)}
        if folder:
            folder = os.path.abspath(folder)
            self.folders.add(folder)
        return {"folder": folder or None}

    def do_drop(self, data):
        """Αυτό που άφησε ο χρήστης πάνω στη σελίδα: βρίσκει τους φακέλους και, αν ήταν αρχεία, ποια."""
        items = data.get("items")
        if not isinstance(items, list) or not 0 < len(items) <= 1000 or not all(
                isinstance(i, dict) and isinstance(i.get("name"), str) and i["name"] not in ("", ".", "..") and not re.search(r'[\\/:*?"<>|]', i["name"]) for i in items):
            raise ValueError(T("Αυτό δεν είναι φάκελος ή αρχείο του υπολογιστή. Πάτα το κουμπί για να διαλέξεις."))
        paths = drop.locate(self.icon.exe, [(i["name"], i.get("dir") is True) for i in items])
        folders = [p for p, i in zip(paths, items) if i.get("dir") is True]
        files = [i["name"] for i in items if i.get("dir") is not True]
        if not folders:
            folders = [os.path.dirname(paths[0])]
        self.folders.update(folders)
        return {"folders": folders, "files": files}

    def do_scan(self, data):
        tool = self.tool(data)
        names = sorted((e.name for e in tool["module"].scan(self.folder(data))), key=moves.key)
        if not any(s["type"] == "files" for s in tool["info"]["settings"]):
            return {"count": len(names)}
        if len(names) > 1000:
            raise ValueError(T(t"Ο φάκελος έχει {len(names)} αρχεία. Βάλε όσα θέλεις σε έναν δικό τους φάκελο, έως 1000."))
        return {"count": len(names), "names": names}

    def do_preview(self, data):
        tool, folder = self.tool(data), self.folder(data)
        plan = tool["module"].preview(folder, registry.clean_options(tool["info"], data.get("options")))
        plan_id = secrets.token_hex(8)
        return self.keep(plan_id, data["tool"], folder, plan)

    def keep(self, plan_id, tool, folder, plan):
        with self.lock:
            self.plan = (plan_id, tool, folder, plan)
        return {"plan": plan_id, "count": len(plan["items"]), **{k: plan.get(k) for k in
                ("summary", "table", "skipped", "run_label", "warnings", "confirm", "empty")}}

    def do_run(self, data):
        """Εκτελεί ΑΚΡΙΒΩΣ το σχέδιο που είδε ο χρήστης στην προεπισκόπηση, μία φορά."""
        with self.lock:
            if self.busy():
                raise ValueError(T("Τρέχει ήδη μια εργασία"))
            if not self.plan or self.plan[0] != data.get("plan"):
                raise ValueError(T("Η προεπισκόπηση έληξε. Πάτα Πίσω και δες την ξανά."))
            _, tool, folder, plan = self.plan
            if plan["confirm"] and data.get("confirmed") is not True:
                raise ValueError(T("Χρειάζεται επιβεβαίωση"))
            if not plan["items"]:
                raise ValueError(T("Δεν υπάρχει κάτι να γίνει"))
            self.plan = None
            self.job = Job(tool, self.tools[tool]["module"], T(self.tools[tool]["info"]["name"]), folder, plan)
            self.folders.add(plan["open"])
            self.job.start()
        return {}

    def do_job(self, data):
        return self.job.state() if self.job else {"finished": True, "none": True}

    def do_cancel(self, data):
        if self.job:
            self.job.cancel()
        return {}

    def do_history(self, data):
        running = [self.job.entry["id"]] if self.busy() else []
        if self.pc.running():
            running.append(self.pc.entry_id)
        return {"entries": [{"id": e["id"], "title": lang.retell(e["title"]), "folder": e["folder"], "when": e["when"],
                             "result": T("Τρέχει τώρα") if e["id"] in running else lang.retell(e["result"]), "undone": e["undone"],
                             "can_undo": bool(e["undo"]) and not e["undone"] and e["id"] not in running}
                            for e in history.all_entries()[:300]]}

    def do_undo(self, data):
        with self.lock:
            if self.busy():
                raise ValueError(T("Περίμενε να τελειώσει η εργασία που τρέχει"))
            entry = history.get(str(data.get("id")))
            if not entry["undo"] or entry["undone"]:
                raise ValueError(T("Αυτό δεν μπορεί να αναιρεθεί"))
            back, failed = self.tools[entry["tool"]]["module"].undo(entry["undo"])
            entry["undone"] = not failed
            entry["result"] = T(t"Αναιρέθηκε: {back} γύρισαν όπως ήταν") + (T(t", {failed} δεν βρέθηκαν ή δεν άλλαξαν") if failed else "")
            history.save(entry)
            history.log(T(t"Αναίρεση, {entry['title']}: {entry['result']}"))
            return {"result": entry["result"]}

    def do_open(self, data):
        if data.get("what") == "log":
            if not os.path.exists(history.LOG):
                raise ValueError(T("Δεν έχει γίνει ακόμα καμία ενέργεια"))
            os.startfile(history.LOG)
        else:
            os.startfile(self.folder(data))
        return {}

    # --- Veagle PC Pulse, Toolkit, PC Check
    def do_pc(self, data):
        return {"state": self.pc.state, "message": lang.retell(self.pc.message), "last": self.pc.last(),
                "open": [name for name, program in self.local.items() if program.running()]}

    def do_meters(self, data):
        return companions.meters()

    def do_launch(self, data):
        program = self.local.get(data.get("app"))
        if not program:
            raise ValueError(T("Άγνωστο πρόγραμμα"))
        if data["app"] == "toolkit" and not companions.find_pwsh():
            return {"missing": "pwsh"}
        program.open()
        return {}

    def do_close(self, data):
        program = self.local.get(data.get("app"))
        if program:
            with program.lock:
                program.stop()
        return {}

    def do_check(self, data):
        self.pc.start(data.get("quick") is True)
        return {}

    def do_report(self, data):
        self.pc.open_last()
        return {}

    # --- Αντίγραφο ασφαλείας
    def do_backups(self, data):
        return {"known": [{"id": k, "name": T(v[0])} for k, v in backup.KNOWN.items()],
                "sets": [{"id": s["id"], "sources": [x["path"] for x in s["sources"]], "dest": s["dest"], "disk": s["disk"],
                          "here": bool(backup.locate(s)), "last": s["last"], "result": lang.retell(s["result"])} for s in backup.load()]}

    def do_backup_known(self, data):
        path = backup.known_folder(data["id"]) if data.get("id") in backup.KNOWN else None
        if not path:
            raise ValueError(T("Αυτός ο φάκελος δεν υπάρχει σε αυτόν τον υπολογιστή"))
        self.folders.add(path)
        return {"folder": path}

    def do_backup_save(self, data):
        sources = data.get("sources")
        if not isinstance(sources, list):
            raise ValueError(T("Διάλεξε φακέλους"))
        return {"id": backup.create([self.folder({"folder": p}) for p in sources], self.folder({"folder": data.get("dest")}) if data.get("dest") else None)["id"]}

    def do_backup_remove(self, data):
        if self.busy():
            raise ValueError(T("Περίμενε να τελειώσει η εργασία που τρέχει"))
        backup.remove(data.get("id"))
        return {}

    def do_backup_preview(self, data):
        if self.busy():
            raise ValueError(T("Τρέχει ήδη μια εργασία"))
        plan = backup.preview(data.get("id"))
        return self.keep(secrets.token_hex(8), "backup", plan["base"], plan)

    def do_backup_open(self, data):
        s = backup.get(data.get("id"))
        dest = backup.locate(s)
        if not dest or not os.path.isdir(backup.home(s, dest)):
            raise ValueError(T("Δεν βρίσκω το αντίγραφο. Σύνδεσε τον δίσκο, ή φτιάξ' το πρώτα."))
        os.startfile(backup.home(s, dest))
        return {}

    # --- Τι πιάνει χώρο
    def do_space(self, data):
        return {"drives": space.drives(), "scan": self.space.progress() if self.space else None}

    def do_space_start(self, data):
        path = data.get("path")
        if path not in [d["path"] for d in space.drives()]:
            path = self.folder({"folder": path})
        with self.lock:
            if self.space:
                self.space.cancel()
            self.space = space.Scan(path)
            self.space.start()
        return {}

    def do_space_cancel(self, data):
        if self.space:
            self.space.cancel()
        return {}

    def _measured(self):
        if not self.space:
            raise ValueError(T("Διάλεξε πρώτα τι να μετρήσω"))
        return self.space

    def do_space_top(self, data):
        return self._measured().top()

    def do_space_rows(self, data):
        return self._measured().rows(data.get("path"), data.get("start"))

    def do_space_show(self, data):
        self._measured().show(data.get("path"))
        return {}

    # --- Βοηθός στην μπάρα
    def do_agent(self, data):
        return self.icon.settings()

    def do_agent_set(self, data):
        with self.lock:
            self.icon.configure(data.get("on") is True, data.get("auto") is True, {k: data.get(k) is True for k in tray.CHECKS})
        return self.icon.settings()

    # --- Γρήγορες κινήσεις
    def do_quick(self, data):
        return {"windows": [{"id": k, "name": T(v[0]), "help": T(v[1])} for k, v in quick.WINDOWS.items()],
                "awake": self.awake.on, "left": self.shutdown.left(), "message": lang.retell(self.shutdown.message)}

    def do_windows(self, data):
        quick.open_windows(data.get("id"))
        return {}

    def do_awake(self, data):
        self.awake.set(data.get("on") is True)
        return {}

    def do_shutdown(self, data):
        if data.get("cancel") is True:
            self.shutdown.cancel()
        else:
            self.shutdown.start(data.get("minutes"))
        return {}

    # --- Μετρήσεις, αναφορές και έλεγχοι δικτύου
    def do_task_start(self, data):
        args = extras.clean(data.get("id"), data.get("args"), self.folder)
        with self.lock:
            if self.task_on():
                self.task.cancel()
                self.task.thread.join(3)
                if self.task_on():
                    raise ValueError(T("Η προηγούμενη εργασία δεν έχει σταματήσει ακόμα. Δοκίμασε ξανά σε λίγο."))
            self.task = tasks.Task(data["id"], extras.TASKS[data["id"]][0], args)
            self.task.start()
        return {}

    def do_task(self, data):
        return self.task.state() if self.task else {"finished": True, "cancelled": True, "kind": None}

    def do_task_cancel(self, data):
        if self.task:
            self.task.cancel()
        return {}

    def do_task_show(self, data):
        if not self.task:
            raise ValueError(T("Δεν υπάρχει στο αποτέλεσμα"))
        self.task.show(data.get("path"))
        return {}

    def do_drives(self, data):
        return {"drives": machine.drives()}

    def do_store(self, data):
        name = str(data.get("name"))
        if "items" in data:
            store.put(name, store.clean(name, data["items"]))
        return {"items": store.get(name)}

    def do_speed_log(self, data):
        if data.get("clear") is True:
            store.put("speed", [])
        return {"tables": net.speed_table()}

    def do_outages(self, data):
        if data.get("clear") is True:
            if self.outages.on:
                raise ValueError(T("Σταμάτα πρώτα την καταγραφή"))
            store.put("outages", [])
        elif data.get("on") is True:
            self.outages.start()
        elif data.get("on") is False:
            self.outages.stop()
        return self.outages.state()

    def do_devices(self, data):
        return {"devices": net.devices()}

    def do_wake(self, data):
        net.wake(str(data.get("mac")))
        return {}

    def do_phone(self, data):
        if data.get("stop") is True:
            self.phone.stop()
        elif data.get("folder"):
            self.phone.start(self.folder(data))
        state = self.phone.state()
        return {**state, "qr": qr.matrix(state["url"]) if state["url"] else None}

    def do_qr(self, data):
        if not isinstance(data.get("text"), str):
            raise ValueError(T("Λάθος αίτημα"))
        return {"qr": qr.matrix(data["text"])}

    def do_power(self, data):
        return {"groups": power.listing()}

    def do_power_open(self, data):
        power.launch(data.get("cmd"))
        return {}

    def do_power_shortcut(self, data):
        return power.shortcut(data.get("cmd"))

    # --- Άνοιξέ τα όλα μαζί
    def do_sets(self, data):
        if "sets" in data:
            together.save(data["sets"], self.folders | self.picked)
        return {"sets": store.get("sets")}

    def do_apps(self, data):
        return {"apps": sorted(({"id": k, "name": v} for k, v in together.apps().items()), key=lambda a: a["name"].lower())}

    def do_sets_open(self, data):
        return together.start(data.get("number"))

    def do_break(self, data):
        self.icon.say(T("Ώρα για διάλειμμα. Σήκω λίγο από την καρέκλα.") if data.get("rest") is True else T("Τέλος το διάλειμμα. Πίσω στη δουλειά."))
        return {}

    def do_quit(self, data):
        if self.pc.running():
            raise ValueError(T("Τρέχει ο έλεγχος υγείας. Περίμενε να τελειώσει ή κλείσε πρώτα το παράθυρό του."))
        if self.busy():
            raise ValueError(T("Τρέχει μια εργασία. Περίμενε να τελειώσει ή πάτα πρώτα Ακύρωση."))
        threading.Timer(0.4, self.stop.set).start()
        return {"helper": bool(self.icon.settings()["running"])}


def make_handler(nexus, token):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version, sys_version = "VeagleCore", ""

        def log_message(self, *args):
            pass

        def _send(self, code, body, kind):
            self.send_response(code)
            for key, value in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"),
                               ("Content-Security-Policy", CSP), ("Referrer-Policy", "no-referrer"),
                               ("X-Content-Type-Options", "nosniff")):
                self.send_header(key, value)
            if code >= 400:
                self.send_header("Connection", "close")
                self.close_connection = True
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code, data):
            self._send(code, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        def _path(self):
            host = f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host") != host or self.headers.get("Origin") not in (None, "http://" + host):
                return None
            parts = unquote(urlsplit(self.path).path).split("/", 2)
            if len(parts) < 3 or not hmac.compare_digest(parts[1].encode(), token.encode()):
                return None
            return parts[2]

        def do_GET(self):
            path = self._path()
            if path is None:
                return self._send(403, "Άνοιξε ξανά το Veagle Core από το εικονίδιό του.\nPlease open Veagle Core again from its icon.".encode(), "text/plain; charset=utf-8")
            if path == "api/alive":
                return self._alive()
            full = os.path.abspath(os.path.join(WEB, path or "index.html"))
            kind = TYPES.get(os.path.splitext(full)[1])
            if not full.startswith(WEB + os.sep) or not kind or not os.path.isfile(full):
                return self._send(404, b"404", "text/plain")
            with open(full, "rb") as fp:
                body = fp.read()
                if full.endswith("index.html"):
                    body = body.replace(b'<html lang="el">', b'<html lang="%s">' % lang.current().encode())
                self._send(200, body, kind + ("; charset=utf-8" if kind.startswith("text") else ""))

        def _alive(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.close_connection = True
            nexus.page_opened()
            try:
                self.end_headers()
                self.wfile.write(b"retry: 1000\n\n")
                while not nexus.stop.is_set():
                    # ο browser δεν στέλνει τίποτα εδώ: αν γίνει αναγνώσιμο, η σύνδεση έκλεισε
                    if select.select([self.connection], [], [], 1)[0] and not self.connection.recv(1):
                        break
                    self.wfile.write(b":\n\n")
            except OSError:
                pass
            finally:
                nexus.page_closed()

        def do_POST(self):
            path = self._path()
            if path is None or not path.startswith("api/"):
                return self._json(403, {"error": T("Δεν επιτρέπεται")})
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 <= size <= 2_000_000:
                    return self._json(413, {"error": T("Πολύ μεγάλο αίτημα")})
                data = json.loads(self.rfile.read(size) or b"{}")
                if not isinstance(data, dict):
                    raise ValueError(T("Λάθος αίτημα"))
                self._json(200, nexus.api(path[4:], data))
            except KeyError:
                self._json(404, {"error": T("Δεν υπάρχει")})
            except (ValueError, OSError) as error:
                text = T("Τα Windows δεν επιτρέπουν την πρόσβαση") if isinstance(error, PermissionError) else (
                    T("Κάτι δεν διαβάζεται: ") + str(error.strerror) if isinstance(error, OSError) else str(error))
                self._json(400, {"error": text})
            except Exception:
                history.log(T("Εσωτερικό σφάλμα: ") + traceback.format_exc())
                self._json(500, {"error": T("Κάτι πήγε στραβά. Λεπτομέρειες στο αρχείο καταγραφής.")})

    return Handler


def pick_folder(title, start, file=False):
    import tkinter
    from tkinter import filedialog
    window = tkinter.Tk()
    try:
        window.withdraw()
        window.attributes("-topmost", True)
        window.update()
        window.focus_force()
        if file:
            return filedialog.askopenfilename(parent=window, title=title)
        return filedialog.askdirectory(parent=window, title=title, mustexist=True,
                                       initialdir=start if start and os.path.isdir(start) else None)
    finally:
        window.destroy()


def main():
    testing = "--no-browser" in sys.argv  # για δοκιμές: η διεύθυνση γράφεται σε αρχείο
    page = sys.argv[sys.argv.index("--page") + 1] if "--page" in sys.argv[:-1] else ""
    page = "#" + page if re.fullmatch(r"[a-z_/]{1,40}", page) else ""
    if not testing:
        running = tray.other_nexus(APP_VERSION)
        if running:  # είναι ήδη ανοιχτό: δείξε το ίδιο, όχι δεύτερο
            webbrowser.open(running + page)
            return
    nexus = Nexus()
    token = secrets.token_urlsafe(24)
    server = ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("NEXUS_PORT", "0"))), make_handler(nexus, token))
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    threading.Thread(target=nexus.watch, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/{token}/"
    if sys.stdout:
        print("Veagle Core:", url, flush=True)
    nexus.icon.start(url)
    if testing:
        os.makedirs(history.DATA, exist_ok=True)
        with open(os.path.join(history.DATA, "address.txt"), "w", encoding="ascii") as fp:
            fp.write(url)
    else:
        webbrowser.open(url + page)
    # Το παράθυρο επιλογής φακέλου πρέπει να ανοίγει από το κύριο νήμα.
    while not nexus.stop.is_set():
        try:
            title, start, answer, file = nexus.dialogs.get(timeout=0.3)
        except queue.Empty:
            continue
        try:
            answer.put(pick_folder(title, start, file))
        except Exception:
            history.log(T("Παράθυρο επιλογής: ") + traceback.format_exc())
            answer.put(None)
    nexus.shutdown.cancel()
    nexus.awake.set(False)
    nexus.outages.stop()
    nexus.phone.stop()
    if nexus.task_on():  # για να σβήσει τα δοκιμαστικά του αρχεία
        nexus.task.cancel()
        nexus.task.thread.join(15)
    for program in nexus.local.values():
        with program.lock:
            program.stop()
    nexus.icon.stop()
    server.shutdown()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--run-eye"]:
        sys.exit(companions.run_eye(os.path.join(ROOT, "apps"), sys.argv[2]))
    try:
        main()
    except Exception:
        history.log(T("Δεν ξεκίνησε: ") + traceback.format_exc())
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, T("Το Veagle Core δεν μπόρεσε να ξεκινήσει.\nΛεπτομέρειες: ") + history.LOG, "Veagle Core", 0x10)
        sys.exit(1)

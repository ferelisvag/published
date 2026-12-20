"""Ό,τι φαίνεται στην οθόνη υπάρχει και στα ελληνικά και στα αγγλικά."""
import ast
import glob
import json
import os
import re
import shutil
import sys
import unittest
import urllib.request
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_nexus import TMP, Base, app, companions, history, jpg  # noqa: E402

import app_looks  # noqa: E402
from core import lang  # noqa: E402

GREEK = app_looks.GREEK
STRING = r'"((?:[^"\\\n]|\\.)*)"'


def read(*path):
    with open(os.path.join(app.ROOT, *path), encoding="utf-8") as fp:
        return fp.read()


def python_keys(path):
    """Κάθε ελληνικό κείμενο του αρχείου εκτός από τα docstring."""
    tree = ast.parse(read(path))
    docs = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
    inside = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.TemplateStr):
            key, i = "", 0
            for v in n.values:
                if isinstance(v, ast.Constant):
                    key += v.value
                    inside.add(id(v))
                else:
                    key += "{%d}" % i
                    i += 1
            yield key
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs | inside:
            yield n.value


def js_keys(text):
    """Όσα περνούν από το t("…") ή t`…`, και όσα ξέφυγαν."""
    for m in re.finditer(r"\bt\(" + STRING + r"\)", text):
        yield json.loads(f'"{m[1]}"')
    for m in re.finditer(r"\bt`", text):
        i, key, holes = m.end(), "", 0
        while text[i] != "`":
            if text.startswith("${", i):
                depth, i, key, holes = 1, i + 2, key + "{%d}" % holes, holes + 1
                while depth:
                    depth += {"{": 1, "}": -1}.get(text[i], 0)
                    i += 1
            else:
                key, i = key + text[i], i + 1
        yield key


class Language(Base):
    def setUp(self):
        super().setUp()
        self.addCleanup(setattr, lang, "_now", lang.current())
        lang._now = "en"

    def test_every_text_has_english(self):
        keys = set()
        # Οι πίνακες αυτών των εργαλείων έχουν ήδη και τις δύο γλώσσες ή αναγνωρίζουν ονόματα αρχείων.
        pairs = {os.path.join("core", "power.py"), *(os.path.join("tools", t, "backend.py") for t in ("sort_by_type", "clean_photos", "sort_by_date", "duplicates"))}
        for path in ["app.py", *glob.glob("core/*.py", root_dir=app.ROOT), *glob.glob("tools/*/backend.py", root_dir=app.ROOT)]:
            found = {k for k in python_keys(path) if GREEK.search(k)}
            if path.endswith("lang.py"):
                found = set(lang.RESULTS)
            keys |= {(k, path) for k in found if path not in pairs or k in lang.EN}
        keys = {(k, p) for k, p in keys if "Please open" not in k}  # δίγλωσσο μήνυμα: εκεί δεν ξέρουμε ποιος ρωτά
        keys |= {(k, "app.js") for name in ("app.js", "nexus-tips.js", "extra.js", "small.js", "home.js", "guide.js", "space.js") for k in js_keys(read("web", name)) if GREEK.search(k)}
        for name in ("guides.js", "nexus-tips.js"):
            text = re.sub(r"(?m)^\s*(//|/\*).*$", "", read("web", name)).split("startTips(")[0]
            keys |= {(json.loads(f'"{m[1]}"'), name) for m in re.finditer(STRING, text) if GREEK.search(m[1])}
        for m in re.finditer(r'>([^<>]+)<|aria-label="([^"]+)"', read("web", "index.html")):
            if GREEK.search(m[0]):
                keys.add(((m[1] or m[2]).strip(), "index.html"))

        def walk(value, path):
            if isinstance(value, (dict, list)):
                for x in value.values() if isinstance(value, dict) else value:
                    walk(x, path)
            elif isinstance(value, str) and GREEK.search(value):
                keys.add((value, path))
        for path in glob.glob("tools/*/tool.json", root_dir=app.ROOT):
            walk(json.loads(read(path)), path)
        both = ("Ελληνικά", "Αλλάζει το πρόγραμμα στα ελληνικά")
        self.assertEqual(sorted((p, k) for k, p in keys if k not in lang.EN and k not in both), [])
        self.assertGreater(len(keys), 900)

    def test_english_is_complete(self):
        missing = []
        for el, en in lang.EN.items():
            self.assertFalse(GREEK.search(en), en)
            holes, used = (set(re.findall(r"\{\d+\}", x)) for x in (el, en))
            self.assertLessEqual(used, holes, el)
            if used != holes:
                missing.append(el)
            self.assertTrue(en.strip(), el)
        # Στα ελληνικά αλλάζει και το ρήμα (πάει / πάνε), στα αγγλικά όχι.
        self.assertEqual(missing, ["Ναι, θέλω {0} να {1} στον Κάδο."])

    def test_no_greek_outside_t(self):
        text = re.sub(r"(?s)/\*.*?\*/|(?m:(?<!:)//[^\n]*$)", "", read("web", "app.js"))
        text = re.sub(r"\bt\(" + STRING + r"\)", "", text)
        while (new := re.sub(r"\bt`[^`]*`", "", text)) != text:
            text = new
        self.assertEqual([x.strip()[:120] for x in text.splitlines() if re.search(r"[\u0370-\u03ff\u1f00-\u1fff]{2}", x)], [])

    def test_pairs_have_both_languages(self):
        """Στα extra.js, small.js και home.js: L("ελληνικά", "english"). Κανένα ελληνικό κείμενο έξω από L ή t."""
        text, pairs = "", 0
        piece = r'("(?:[^"\\\n]|\\.)*"|`[^`]*`)'
        for name in ("extra.js", "small.js", "home.js", "guide.js", "space.js"):
            body = re.sub(r"(?s)/\*.*?\*/|(?m:(?:^|(?<=\s))//[^\n]*$)", "", read("web", name))
            for el, en in re.findall(r"\bL\(" + piece + ", " + piece + r"\)", body):
                pairs += 1
                self.assertFalse(GREEK.search(en) and "π.χ." not in el and "χ" not in en and "ξ" not in en, en)
                self.assertEqual(sorted(re.findall(r"\$\{(\w+)", el)), sorted(re.findall(r"\$\{(\w+)", en)), el)
            body = re.sub(r"\bL\(" + piece + ", " + piece + r"\)", "", body)
            text += re.sub(r"\bt`[^`]*`", "", re.sub(r"\bt\(" + STRING + r"\)", "", body))
        text = re.sub(r"const SKIP = [^\n]*", "", re.sub(r"(?s)const TO_GREEK = .*?(?=const choice)", "", text))  # οι πίνακες με τα γράμματα και οι λέξεις που δεν μετρούν
        self.assertEqual([x.strip()[:140] for x in text.splitlines() if re.search(r"[\u0370-\u03ff\u1f00-\u1fff]{2}", x)], [])
        self.assertGreater(pairs, 300)

    def test_tools_speak_english(self):
        for info in self.nexus.tools.values():
            shown = lang.deep({k: v for k, v in info.items() if isinstance(v, (str, list, dict))})
            self.assertFalse(GREEK.search(json.dumps(shown, ensure_ascii=False)), shown)
        for tool in ("rename_by_date", "sort_by_date", "resize_images", "duplicates", "sort_by_type"):
            shutil.rmtree(self.dir)
            os.mkdir(self.dir)
            jpg(self.p("a.jpg"), (3000, 2000), date="2024:07:15 10:00:00")
            shutil.copy(self.p("a.jpg"), self.p("b.jpg"))
            open(self.p("note.txt"), "w").close()
            plan = self.preview(tool)
            out = self.go(plan, True)
            self.assertFalse(GREEK.search(json.dumps([plan, out], ensure_ascii=False)), (tool, plan, out))
        self.assertTrue(os.path.isdir(self.p("_Images")))

    def test_greek_folders_continue_in_english(self):
        os.mkdir(self.p("_Εικόνες"))
        jpg(self.p("a.jpg"))
        open(self.p("note.txt"), "w").close()
        self.go(self.preview("sort_by_type"))
        self.assertEqual(sorted(x for x in os.listdir(self.dir) if x.startswith("_")), ["_Έγγραφα", "_Εικόνες"])

    def test_old_history_in_the_new_language(self):
        self.assertEqual(lang.retell("Έγιναν 3, απέτυχαν 1"), "3 done, 1 failed")
        lang._now = "el"
        self.assertEqual(lang.retell("3 done, 1 failed"), "Έγιναν 3, απέτυχαν 1")
        self.assertEqual(lang.retell("κάτι δικό μου"), "κάτι δικό μου")

    def test_choice_is_remembered(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("NEXUS_LANG")
            self.nexus.do_language({"lang": "el"})
            lang._now = None
            self.assertEqual(lang.current(), "el")
            os.remove(lang._file())
        with self.assertRaises(ValueError):
            self.nexus.do_language({"lang": "fr"})

    def test_health_report_follows_nexus(self):
        page = read("apps", "pc_check", "app", "template.html").encode()
        self.assertIn(b"else if (true) V.lang = 'el'", companions.report_page(page, "el"))
        self.assertIn(b"else if (false) V.lang = 'el'", companions.report_page(page, "en"))

    @unittest.skipUnless(companions.find_pwsh(), "λείπει το PowerShell 7")
    def test_toolkit_language_button(self):
        """Δύο φορές, για να γυρίσει κι εκεί απ' όπου ξεκίνησε: ίδια διεύθυνση, άλλη γλώσσα και στα αποτελέσματα."""
        def ask(path, **more):
            with urllib.request.urlopen(urllib.request.Request(kit.url + path, **more), timeout=60) as answer:
                return answer.read().decode()
        kit = companions.Toolkit(os.path.join(app.ROOT, "apps"))
        kit.language = "el"
        try:
            kit._start()
            for language, other in (("el", "en"), ("en", "el"), ("el", "en")):
                self.assertIn(f'<html lang="{language}">', ask(""))
                self.assertEqual(bool(GREEK.search(ask("api/vpn"))), language == "el")
                self.assertEqual(json.loads(ask("api/language", data=b"")), {"ok": True})
            self.assertTrue(kit.running())
        finally:
            kit.stop()

    def test_toolkit_copy_is_fresh(self):
        """Το apps/toolkit/en είναι ό,τι βγάζει σήμερα το app_looks.py."""
        made = os.path.join(TMP, "toolkit-copy")
        shutil.copytree(os.path.join(app.ROOT, "apps", "toolkit"), made)
        app_looks.english(made)
        for name in ("veagle.ps1", "web/index.html", "web/app.js", "web/safe.js", "web/my-tips.js", "web/tips.js"):
            with open(os.path.join(made, "en", name), encoding="utf-8") as fp:
                self.assertEqual(fp.read(), read("apps", "toolkit", "en", name), name)

    def test_eye_port_names(self):
        names = re.search(r"(?s)PORT_NAMES = (\{.*?\n\})", read("apps", "eye", "veagle_eye.py"))[1]
        self.assertEqual({x for x in ast.literal_eval(names).values() if GREEK.search(x)} - set(app_looks.PORTS), set())
        self.assertIn("PORTS_EN[v]", read("apps", "eye", "static", "js", "i18n.js"))

    def test_apps_open_in_the_chosen_language(self):
        with mock.patch("webbrowser.open") as browser, mock.patch.object(history, "log"):
            eye = companions.Eye("apps")
            with mock.patch.object(eye, "_start", lambda: setattr(eye, "url", "http://x/?t=1")):
                eye.open("#net")
            browser.assert_called_with("http://x/?t=1&lang=en#net")
            toolkit, started = companions.Toolkit("apps"), []

            def start():
                started.append(toolkit.language)
                toolkit.url = "http://x/"
            with mock.patch.object(toolkit, "_start", start), mock.patch.object(toolkit, "running", lambda: bool(toolkit.url)):
                toolkit.open()
                toolkit.open()
                lang._now = "el"
                toolkit.open()
        self.assertEqual(started, ["en", "el"])


if __name__ == "__main__":
    unittest.main()

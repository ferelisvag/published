"""Ελληνικά και αγγλικά. Ο κώδικας γράφει ελληνικά μέσα σε T(...) και το web/en.js έχει τα αγγλικά τους.

T("κείμενο") ή T(t"Βρέθηκαν {n} αρχεία"): στο en.js το κλειδί είναι «Βρέθηκαν {0} αρχεία».
"""
import ctypes
import json
import locale
import os
import re

from . import history

EN, _now = {}, None


def _file():
    return os.path.join(history.DATA, "language.txt")


def load(web):
    with open(os.path.join(web, "en.js"), encoding="utf-8") as fp:
        source = fp.read()
    EN.update(json.loads(source[source.index("{"):source.rindex("}") + 1]))


def _windows():
    """Ελληνικά αν τα Windows είναι ή γράφουν στα ελληνικά, αλλιώς αγγλικά."""
    kernel = ctypes.windll.kernel32
    ids = (kernel.GetUserDefaultUILanguage(), kernel.GetUserDefaultLCID() & 0xFFFF)
    return "el" if any(locale.windows_locale.get(i, "").startswith("el") for i in ids) else "en"


def current():
    global _now
    if not _now:
        _now = os.environ.get("NEXUS_LANG")
        try:
            if not _now:
                with open(_file(), encoding="ascii") as fp:
                    _now = fp.read().strip()
        except (OSError, ValueError):
            pass
        _now = _now if _now in ("el", "en") else _windows()
    return _now


def choose(value):
    global _now
    if value not in ("el", "en"):
        raise ValueError("el / en")
    os.makedirs(history.DATA, exist_ok=True)
    with open(_file(), "w", encoding="ascii") as fp:
        fp.write(value)
    _now = value


def T(text):
    if isinstance(text, str):
        return EN.get(text, text) if current() == "en" else text
    key, values = text.strings[0], []
    for i, (part, hole) in enumerate(zip(text.strings[1:], text.interpolations)):
        key += "{%d}" % i + part
        value = {"r": repr, "s": str, "a": ascii, None: lambda v: v}[hole.conversion](hole.value)
        values.append(format(value, hole.format_spec))
    if current() == "en":
        key = EN.get(key, key)
    return re.sub(r"\{(\d+)\}", lambda m: values[int(m[1])], key)


def deep(value):
    """Το ίδιο για ολόκληρη δομή, όπως ένα tool.json."""
    if isinstance(value, dict):
        return {k: deep(v) for k, v in value.items()}
    if isinstance(value, list):
        return [deep(v) for v in value]
    return T(value) if isinstance(value, str) else value


def existing(folder, greek):
    """Όνομα φακέλου που φτιάχνει το Veagle Core: αν υπάρχει ήδη σε μία γλώσσα, συνεχίζει σε αυτόν."""
    return next((name for name in both(greek) if os.path.isdir(os.path.join(folder, name))), T(greek))


def both(greek):
    return greek, EN.get(greek, greek)


# Αποτελέσματα με αριθμούς που αποθηκεύονται στο ιστορικό.
RESULTS = ["Έγιναν {0}", "προσπεράστηκαν {0}", "απέτυχαν {0}", "Αναιρέθηκε: {0} γύρισαν όπως ήταν", "{0} δεν βρέθηκαν ή δεν άλλαξαν",
           "{0} αρχεία δεν αντιγράφηκαν", "Αντιγράφηκαν {0} αρχεία"]


def retell(text):
    """Κείμενο που γράφτηκε παλιότερα, στη γλώσσα που ισχύει τώρα. Ό,τι δεν αναγνωρίζεται μένει όπως γράφτηκε."""
    english = current() == "en"
    if not text or text in (EN.values() if english else EN):
        return text
    for el in [text] if english and text in EN else [el for el, en in EN.items() if not english and en == text]:
        return T(el)
    for el in RESULTS:
        source, target = (el, EN.get(el, el)) if english else (EN.get(el, el), el)
        match = re.fullmatch(re.escape(source).replace(r"\{0\}", r"(\d+)"), text)
        if match:
            return target.replace("{0}", match[1])
    parts = text.split(", ")
    return ", ".join(map(retell, parts)) if len(parts) > 1 else text

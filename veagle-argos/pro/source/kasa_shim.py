"""Το pytapo εισάγει το python-kasa (GPL) για έναν τρόπο σύνδεσης που δεν χρησιμοποιούμε.
Δίνουμε κενά ονόματα στη θέση του, ώστε το .exe να μη χρειάζεται καθόλου εκείνη τη βιβλιοθήκη."""
import sys
import types


class _Any(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        base = Exception if name.endswith(("Error", "Exception")) else object
        cls = type(name, (base,), {})
        setattr(self, name, cls)
        return cls


def install():
    if "kasa" in sys.modules:
        return
    for n in ("kasa", "kasa.deviceconfig", "kasa.exceptions", "kasa.transports", "kasa.protocols",
              "kasa.transports.klaptransport", "kasa.transports.sslaestransport"):
        m = _Any(n)
        m.__path__ = []
        sys.modules[n] = m

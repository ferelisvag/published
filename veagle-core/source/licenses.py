"""Γράφει το web/licenses.txt: οι άδειες του Veagle Core και όσων έχει μέσα του το .exe. Το τρέχει το build.py."""
import glob
import importlib.metadata
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGES = ("pillow", "pillow_heif", "rawpy", "numpy", "pypdf", "psutil", "send2trash", "pyinstaller")
INTRO = """Veagle Core - licences / άδειες

The source code of Veagle Core is free under the MIT licence:
  https://github.com/ferelisvag/published/tree/main/veagle-core/source

The ready-made VeagleCore.exe also contains the x265 library (GPL version 2 or later) and
libheif / libde265 (LGPL version 3), which read iPhone photos. For that reason the .exe as a
whole is given to you under the GNU General Public License, version 3. You may use it, copy it,
share it and change it. There is NO WARRANTY.

Ο κώδικας του Veagle Core είναι ελεύθερος με άδεια MIT. Το έτοιμο .exe περιέχει και βιβλιοθήκες
με άδεια GPL και LGPL, γι' αυτό ολόκληρο το .exe δίνεται με την άδεια GNU GPL, έκδοση 3.
Μπορείς να το χρησιμοποιείς, να το αντιγράφεις, να το μοιράζεσαι και να το αλλάζεις.
Δεν υπάρχει καμία εγγύηση.

Source code of the libraries inside the .exe:
  pillow-heif {pillow_heif}   https://github.com/bigcat88/pillow_heif/tree/v{pillow_heif}
  libheif 1.23.7       https://github.com/strukturag/libheif/tree/v1.23.7
  libde265 1.1.3       https://github.com/strukturag/libde265/tree/v1.1.3
  x265 4.3             https://github.com/Multicorewareinc/x265/tree/4.3
  LibRaw (LGPL 2.1)    https://github.com/LibRaw/LibRaw
  rawpy {rawpy}         https://github.com/letmaik/rawpy/tree/v{rawpy}
  Pillow {pillow}       https://github.com/python-pillow/Pillow/tree/{pillow}
  NumPy {numpy}         https://github.com/numpy/numpy/tree/v{numpy}
  pypdf, psutil, Send2Trash, PyInstaller, Python: https://pypi.org  https://python.org

Data and fonts:
  Country of each address (Veagle PC Pulse): IP geolocation by DB-IP, https://db-ip.com, CC BY 4.0
  Place names on the photo map: GeoNames, https://geonames.org, CC BY 4.0
  Map outline: Natural Earth, public domain
  Fonts: Space Grotesk, IBM Plex Sans, IBM Plex Mono, SIL Open Font License 1.1

The full texts follow.
"""


def write():
    parts = [("Veagle Core (source code, MIT)", os.path.join(HERE, "LICENSE"))]
    parts += [(os.path.basename(p)[:-4], p) for p in sorted(glob.glob(os.path.join(HERE, "assets", "licenses", "*.txt")))]
    parts += [("Python", os.path.join(sys.base_prefix, "LICENSE.txt"))]
    parts += [("Font: " + os.path.basename(p)[8:-4], p) for p in sorted(glob.glob(os.path.join(HERE, "web", "fonts", "LICENSE*.txt")))]
    for name in PACKAGES:
        found = [f for f in importlib.metadata.files(name) or [] if "dist-info" in str(f) and any(w in f.name.upper() for w in ("LICEN", "COPYING", "NOTICE"))]
        if not found:
            raise SystemExit(f"Δεν βρέθηκε η άδεια του {name}")
        parts += [(f"{name}: {f.name}", str(f.locate())) for f in found]
    versions = {name: importlib.metadata.version(name) for name in PACKAGES}
    text = INTRO.format(**versions)
    for title, path in parts:
        with open(path, encoding="utf-8", errors="replace") as fp:
            text += f"\n\n{'=' * 90}\n{title}\n{'=' * 90}\n\n{fp.read().strip()}\n"
    with open(os.path.join(HERE, "web", "licenses.txt"), "w", encoding="utf-8", newline="\n") as fp:
        fp.write(text)


if __name__ == "__main__":
    write()

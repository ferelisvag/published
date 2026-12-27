"""Φέρνει στο apps/ τα Veagle PC Pulse (πρώην Eye), Toolkit και PC Check όπως είναι δημοσιευμένα στο repo published.
   py update_apps.py [διαδρομή του published]      (διαβάζει μόνο, δεν αλλάζει το published)"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile

import app_looks

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "..", "published")
REF = "origin/main"
APPS = {
    "eye": ("veagle-pc-pulse/source", ["veagle_eye.py", "static", "geo", "LICENSE"], "veagle_eye.py", r'APP_VERSION = "([^"]+)"'),
    "toolkit": ("veagle-toolkit", ["veagle.ps1", "lib", "web"], "web/index.html", r"Έκδοση (\d{4} \d{4})"),
    "pc_check": ("veagle-pc-check/source", ["app"], "app/collector.ps1", r"\$script:Version = '([\d.]+)'"),
}


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], check=True, capture_output=True).stdout


git("fetch", "-q", "origin")
versions = {"commit": git("rev-parse", "--short", REF).decode().strip()}
for name, (source, parts, version_file, pattern) in APPS.items():
    target = os.path.join(HERE, "apps", name)
    shutil.rmtree(target, ignore_errors=True)
    os.makedirs(target)
    # core.autocrlf=false: τα αρχεία μένουν ακριβώς όπως είναι στο GitHub
    data = git("-c", "core.autocrlf=false", "archive", "--format=tar", f"{REF}:{source}", *parts)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(target, filter="data")
    with open(os.path.join(target, version_file), encoding="utf-8-sig") as fp:
        versions[name] = re.search(pattern, fp.read()).group(1)
app_looks.apply(os.path.join(HERE, "apps"))
with open(os.path.join(HERE, "apps", "versions.json"), "w", encoding="utf-8", newline="\n") as fp:
    json.dump(versions, fp, indent=2)
print(versions)

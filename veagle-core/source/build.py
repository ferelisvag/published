"""Χτίζει το dist/VeagleCore.exe. Τρέξε το build.bat, όχι αυτό."""
import ast
import datetime
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import licenses

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
licenses.write()
# Το εικονίδιο της μπάρας χτίζεται με τον μεταγλωττιστή που έχουν ήδη τα Windows.
os.makedirs("build/tray", exist_ok=True)
net = os.path.join(os.environ["SystemRoot"], "Microsoft.NET", "Framework64", "v4.0.30319")
subprocess.run([os.path.join(net, "csc.exe"), "/nologo", "/target:winexe", "/platform:anycpu", "/optimize+", "/codepage:65001",
                "/win32icon:assets\\veagle.ico", "/resource:assets\\veagle.ico,veagle.ico", "/win32manifest:tray\\NexusTray.manifest", "/out:build\\tray\\NexusTray.exe",
                "/r:System.dll", "/r:System.Core.dll", "/r:Microsoft.CSharp.dll", "/r:System.Drawing.dll", "/r:System.Windows.Forms.dll", "tray\\NexusTray.cs"], check=True)
# Κάθε ομάδα δοκιμών σε δική της διεργασία, έως οκτώ μαζί. Αν αποτύχει έστω μία, δεν χτίζεται τίποτα.
suites = []
for name in sorted(os.listdir("tests")):
    if name.startswith("test_") and name.endswith(".py"):
        with open(os.path.join("tests", name), encoding="utf-8") as fp:
            tree = ast.parse(fp.read())
        suites += [f"{name[:-3]}.{c.name}" for c in tree.body if isinstance(c, ast.ClassDef) and any(getattr(f, "name", "").startswith("test_") for f in c.body)]


def check(suite):
    return subprocess.run([sys.executable, "-X", "utf8", "-W", "ignore", "-m", "unittest", suite], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
                          env={**os.environ, "PYTHONPATH": os.pathsep.join(["tests", "."])})


with ThreadPoolExecutor(8) as pool:
    results = list(pool.map(check, suites))
for suite, result in zip(suites, results):
    print(suite, result.stdout if result.returncode else (re.findall(r"Ran .*", result.stdout) or ["?"])[0], flush=True)
if not suites or any(r.returncode for r in results):
    sys.exit("Απέτυχαν δοκιμές")
print("Δοκιμές:", sum(int(n) for r in results for n in re.findall(r"Ran (\d+) test", r.stdout)), flush=True)

version = datetime.datetime.now().strftime("%d%m %H%M")
with open("app.py", encoding="utf-8") as fp:
    source = fp.read()
with open("app.py", "w", encoding="utf-8", newline="\n") as fp:
    fp.write(re.sub(r'APP_VERSION = "[^"]*"', f'APP_VERSION = "{version}"', source))

name = "VeagleCore"
try:  # αν το πρόγραμμα είναι ανοιχτό, τα Windows δεν αφήνουν να αντικατασταθεί
    with open("dist/VeagleCore.exe", "ab"):
        pass
except FileNotFoundError:
    pass
except PermissionError:
    name = "VeagleCore-" + version.replace(" ", "-")
os.makedirs("build", exist_ok=True)
with open("build/version_info.txt", "w", encoding="utf-8") as fp:
    fp.write(f"""VSVersionInfo(ffi=FixedFileInfo(), kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'VEAGLE - ferelis.gr'), StringStruct('FileDescription', 'Veagle Core'),
    StringStruct('FileVersion', '{version}'), StringStruct('OriginalFilename', '{name}.exe'),
    StringStruct('ProductName', 'Veagle Core'), StringStruct('ProductVersion', '{version}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])])""")


def data(name):
    return ["--add-data", os.path.join(HERE, name) + os.pathsep + name]


# Τα εργαλεία φορτώνονται δυναμικά, γι' αυτό δηλώνονται εδώ οι βιβλιοθήκες τους.
hidden = ["rawpy", "PIL.Image", "PIL.ImageOps", "core.photo", "core.recycle", "send2trash", "psutil", "pypdf", "core.moves", "core.pdf", "core.backup", "core.space", "core.drop", "core.lang", "pillow_heif", "PIL.ImageFilter", "PIL.ImageDraw", "PIL.ImageFont", "core.tidy", "core.kinds", "core.shortcuts"]
# Το Veagle PC Pulse είναι αρχείο δεδομένων, οπότε οι βιβλιοθήκες του βρίσκονται από τα import του.
with open("apps/eye/veagle_eye.py", encoding="utf-8") as fp:
    for node in ast.walk(ast.parse(fp.read())):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) else []
        hidden += [n for n in names if n and n not in hidden and n.split(".")[0] not in ("__future__", "pystray")]
subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
                "--name", name, "--icon", os.path.join(HERE, "assets", "veagle.ico"),
                "--version-file", os.path.join(HERE, "build", "version_info.txt"),
                *data("web"), *data("tools"), *data("apps"),
                "--add-data", os.path.join(HERE, "build", "tray", "NexusTray.exe") + os.pathsep + "tray", "--collect-all", "rawpy", "--collect-all", "pillow_heif",
                *[a for h in hidden for a in ("--hidden-import", h)],
                "--distpath", "dist", "--workpath", "build", "--specpath", "build", "app.py"], check=True)
print(f"\nETOIMO: dist\\{name}.exe  ({version})")

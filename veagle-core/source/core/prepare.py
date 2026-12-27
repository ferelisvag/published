"""Πριν το format: μαζεύει σε έναν νέο φάκελο ό,τι ξεχνιέται. Μόνο αντιγράφει, δεν πειράζει τον υπολογιστή."""
import csv
import datetime
import os
import shutil
import subprocess
import time
import winreg

from . import history, machine
from .lang import T


def separator():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\International") as key:
            mark = winreg.QueryValueEx(key, "sList")[0]
        return mark if mark in (";", ",") else ";"
    except OSError:
        return ";"


def save_csv(path, heads, rows):
    def cell(c):
        return "'" + c if c[:1] in ("=", "+", "-", "@", "\t") else c  # για να μην τρέξει κάτι σαν τύπος στο Excel
    with open(path, "x", encoding="utf-8-sig", newline="") as fp:
        csv.writer(fp, delimiter=separator()).writerows([heads, *([cell(str(c)) for c in r] for r in rows)])


def save_wifi(folder, keys):
    """Τα δίκτυα που θυμούνται τα Windows, ένα αρχείο για το καθένα. Επιστρέφει (πόσα, σε πόσα γράφτηκε ο κωδικός)."""
    os.mkdir(folder)
    try:
        netsh = os.path.join(os.environ["SystemRoot"], "System32", "netsh.exe")
        subprocess.run(f'"{netsh}" wlan export profile folder="{folder}"' + (" key=clear" if keys else ""), capture_output=True, timeout=60, creationflags=machine.HIDE)
    except (OSError, subprocess.TimeoutExpired):
        pass
    files, known = [e.path for e in os.scandir(folder)], 0
    for path in files:
        with open(path, encoding="utf-8", errors="replace") as fp:
            known += "<protected>false</protected>" in fp.read()
    if not files:
        os.rmdir(folder)
    return len(files), known


def save_winget(task, path):
    """Αρχείο με το οποίο το winget ξαναβάζει τα προγράμματα. Χωρίς αυτόματη αποδοχή όρων."""
    exe = shutil.which("winget")
    if not exe:
        return False
    process = subprocess.Popen([exe, "export", "--output", path, "--source", "winget", "--disable-interactivity"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, creationflags=machine.HIDE)
    start = time.monotonic()
    try:
        while process.poll() is None and time.monotonic() - start < 180:
            task.wait(0.3)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
    return os.path.isfile(path) and os.path.getsize(path) > 0


def before_format(task, args):
    if len(os.path.splitdrive(args["folder"])[0]) != 2:
        raise ValueError(T("Διάλεξε φάκελο σε δίσκο του υπολογιστή ή σε USB, όχι στο δίκτυο."))
    out = os.path.join(args["folder"], T("Πριν το format") + datetime.datetime.now().strftime(" %Y-%m-%d %H%M"))
    os.mkdir(out)
    steps, rows, notes, tips = 4, [], [], []
    task.step(T("Γράφω τη λίστα με τα προγράμματα"), 0, steps)
    table = machine.programs(task, {})["tables"][0]
    save_csv(os.path.join(out, T("Προγράμματα") + ".csv"), table["heads"], table["rows"])
    rows.append([T("Λίστα προγραμμάτων"), str(len(table["rows"]))])
    tips.append(T("Προγράμματα: άνοιξε τη λίστα στο Excel και ξαναβάλε όσα χρειάζεσαι."))
    if args["winget"]:
        task.step(T("Ρωτάω τη Microsoft ποια μπορούν να μπουν μόνα τους"), 1, steps)
        name = "winget.json"
        done = save_winget(task, os.path.join(out, name))
        rows.append([T("Αρχείο για επανεγκατάσταση"), T("Ναι") if done else T("Δεν έγινε")])
        if done:
            tips.append(T(t"Για να μπουν πολλά μαζί: άνοιξε το Τερματικό μέσα σε αυτόν τον φάκελο και γράψε: winget import -i {name}"))
        else:
            notes.append(T("Το winget της Microsoft δεν έδωσε αρχείο. Η λίστα προγραμμάτων γράφτηκε κανονικά."))
    task.step(T("Κρατάω τα δίκτυα Wi-Fi"), 2, steps)
    wifi = T("Δίκτυα Wi-Fi")
    count, known = save_wifi(os.path.join(out, wifi), args["keys"])
    rows.append([wifi, T(t"{count}, με κωδικό {known}") if count and args["keys"] else str(count)])
    if count:
        tips.append(T("Wi-Fi: στο Τερματικό, μέσα στον φάκελο με τα δίκτυα, γράψε για κάθε αρχείο: netsh wlan add profile filename=\"όνομα.xml\""))
        if known:
            notes.append(T("Ο φάκελος έχει κωδικούς Wi-Fi που διαβάζονται. Μην τον στείλεις σε κανέναν και μην τον αφήσεις σε κοινό δίσκο."))
        elif args["keys"]:
            notes.append(T("Τα Windows δεν έδωσαν τους κωδικούς Wi-Fi. Γράψε τον κωδικό του σπιτιού σου σε χαρτί."))
        else:
            notes.append(T("Τα δίκτυα γράφτηκαν χωρίς κωδικούς. Θα τους ξαναγράψεις εσύ."))
    if args["drivers"]:
        task.step(T("Ετοιμάζω τους οδηγούς"), 3, steps)
        try:
            made = machine.save_drivers(task, {"folder": out})
            rows.append([T("Οδηγοί"), made["facts"][0][1]])
            tips.append(T("Οδηγοί: αν λείπει κάποιος, Διαχείριση συσκευών, δεξί κλικ στη συσκευή, Ενημέρωση προγράμματος οδήγησης, και δείξε αυτόν τον φάκελο."))
        except (ValueError, OSError) as error:
            rows.append([T("Οδηγοί"), T("Δεν έγινε")])
            notes.append(T("Οδηγοί: ") + str(error))
    todo = [T("Αρχεία: Επιφάνεια εργασίας, Έγγραφα, Εικόνες, Λήψεις. Αυτό το εργαλείο ΔΕΝ τα αντιγράφει. Χρησιμοποίησε το «Αντίγραφο ασφαλείας»."),
            T("Browser: δες ότι οι σελιδοδείκτες και οι κωδικοί σου είναι συγχρονισμένοι στον λογαριασμό σου."),
            T("Κλειδιά και άδειες προγραμμάτων που έχεις αγοράσει."),
            T("Κωδικοί μιας χρήσης: αν τους βγάζει αυτός ο υπολογιστής, μετέφερέ τους πρώτα."),
            T("Αν ο δίσκος είναι κλειδωμένος με BitLocker, κράτα το κλειδί ανάκτησης."),
            T("Email που κατεβαίνουν μόνο εδώ, π.χ. σε παλιό Outlook ή Thunderbird.")]
    with open(os.path.join(out, T("Διάβασέ με") + ".txt"), "x", encoding="utf-8-sig") as fp:
        fp.write("\n".join([T("ΠΡΙΝ ΤΟ FORMAT, ΕΛΕΓΞΕ ΚΑΙ ΑΥΤΑ"), *("- " + x for x in todo), "", T("ΜΕΤΑ ΤΟ FORMAT"), *("- " + x for x in tips), ""]))
    if os.path.splitdrive(out)[0].lower() == os.environ.get("SystemDrive", "C:").lower():
        notes.insert(0, T("Προσοχή: ο φάκελος είναι στον δίσκο των Windows και θα σβηστεί με το format. Αντίγραψέ τον τώρα σε στικάκι."))
    history.log(T(t"Πριν το format: {out}"))
    return {"facts": [[T("Φάκελος"), out]], "notes": notes, "tables": [{"title": T("Τι κράτησα"), "heads": [T("Τι"), T("Πόσα")], "rows": rows, "paths": [out] + [""] * (len(rows) - 1)},
                                                                      {"title": T("Αυτά κάν' τα εσύ"), "heads": [T("Πριν πατήσεις format")], "rows": [[x] for x in todo]}]}

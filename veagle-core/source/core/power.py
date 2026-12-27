"""Powertools: όσα έχουν ήδη τα Windows αλλά δύσκολα βρίσκονται. Το Veagle Core μόνο τα ανοίγει, δεν αλλάζει κάτι.

Κάθε γραμμή έχει και τις δύο γλώσσες: (εντολή, δικαιώματα διαχειριστή, όνομα, name, εξήγηση, help).
Η εντολή γράφεται όπως μπαίνει σε συντόμευση ή στο παράθυρο Windows + R.
"""
import os
import re
import subprocess
import tempfile

from . import history
from .lang import T, current

SYSTEM = os.path.join(os.environ["SystemRoot"], "System32")
S = "explorer.exe ms-settings:"
GROUPS = [
    ("Δίκτυο", "Network", [
        ("control.exe ncpa.cpl", 0, "Συνδέσεις δικτύου", "Network Connections", "Όλες οι κάρτες δικτύου. Το παλιό παράθυρο του Πίνακα Ελέγχου.", "All network adapters. The classic Control Panel window."),
        (S + "network-status", 0, "Κατάσταση δικτύου", "Network status", "Αν έχεις internet και από πού", "Whether you have internet and through what"),
        (S + "network-wifi", 0, "Wi-Fi", "Wi-Fi", "Δίκτυα και γνωστά δίκτυα", "Networks and known networks"),
        (S + "network-ethernet", 0, "Ενσύρματο δίκτυο", "Ethernet", "IP και DNS της σύνδεσης με καλώδιο", "IP and DNS of the wired connection"),
        (S + "network-vpn", 0, "VPN", "VPN", "Πρόσθεσε ή σύνδεσε ένα VPN", "Add or connect a VPN"),
        (S + "network-proxy", 0, "Διακομιστής μεσολάβησης", "Proxy", "Δες εδώ αν δεν ανοίγουν σελίδες ενώ έχεις internet", "Look here if pages fail while you have internet"),
        (S + "datausage", 0, "Χρήση δεδομένων", "Data usage", "Πόσα GB κατέβασε κάθε πρόγραμμα", "How many GB each program downloaded"),
        ("control.exe /name Microsoft.NetworkAndSharingCenter", 0, "Κέντρο δικτύου και κοινής χρήσης", "Network and Sharing Center", "Η παλιά σελίδα δικτύου των Windows", "The classic Windows network page"),
        ("control.exe firewall.cpl", 0, "Τείχος προστασίας", "Windows Firewall", "Ποια προγράμματα επιτρέπεται να δέχονται συνδέσεις", "Which programs may accept connections"),
        ("mmc.exe wf.msc", 1, "Τείχος προστασίας, για προχωρημένους", "Firewall with Advanced Security", "Κανόνες για κάθε πρόγραμμα και θύρα", "Rules for every program and port"),
        ("control.exe inetcpl.cpl", 0, "Επιλογές Internet", "Internet Options", "Παλιές ρυθμίσεις που διαβάζουν ακόμα πολλά προγράμματα", "Old settings many programs still read"),
        ("mstsc.exe", 0, "Απομακρυσμένη επιφάνεια εργασίας", "Remote Desktop", "Δούλεψε σε άλλον υπολογιστή του δικτύου σου", "Work on another computer in your network"),
    ]),
    ("Ήχος και οθόνη", "Sound and display", [
        (S + "apps-volume", 0, "Ένταση για κάθε πρόγραμμα", "Volume per app", "Άλλη ένταση και άλλα ηχεία σε κάθε πρόγραμμα", "A different volume and speakers for each program"),
        ("sndvol.exe", 0, "Μίκτης έντασης", "Volume Mixer", "Το παλιό μικρό παράθυρο με τις εντάσεις", "The small classic window with the volumes"),
        ("control.exe mmsys.cpl", 0, "Συσκευές ήχου", "Sound devices", "Ηχεία και μικρόφωνα, με όλες τις παλιές καρτέλες", "Speakers and microphones, with all the classic tabs"),
        (S + "display", 0, "Οθόνη", "Display", "Ανάλυση, μέγεθος γραμμάτων, θέση οθονών", "Resolution, text size, screen arrangement"),
        (S + "display-advanced", 0, "Ρυθμός ανανέωσης", "Refresh rate", "Δες αν η οθόνη τρέχει στα Hz που πλήρωσες", "Check that the screen runs at the Hz you paid for"),
        (S + "display-advancedgraphics", 0, "Γραφικά για κάθε πρόγραμμα", "Graphics per app", "Ποια κάρτα γραφικών χρησιμοποιεί το καθένα", "Which graphics card each one uses"),
        (S + "nightlight", 0, "Νυχτερινός φωτισμός", "Night light", "Πιο ζεστά χρώματα το βράδυ", "Warmer colours in the evening"),
        ("colorcpl.exe", 0, "Διαχείριση χρώματος", "Color Management", "Προφίλ χρώματος οθόνης και εκτυπωτή", "Colour profiles for screen and printer"),
        ("dccw.exe", 0, "Βαθμονόμηση χρώματος", "Display color calibration", "Οδηγός με εικόνες για σωστά χρώματα", "A picture guide to correct colours"),
        ("cttune.exe", 0, "Καθαρότερα γράμματα", "ClearType text tuner", "Διαλέγεις ποια γράμματα διαβάζεις πιο εύκολα", "You pick the letters you read most easily"),
    ]),
    ("Υπολογιστής και συσκευές", "Computer and devices", [
        ("mmc.exe devmgmt.msc", 0, "Διαχείριση συσκευών", "Device Manager", "Τι είναι συνδεδεμένο και τι δεν έχει οδηγό", "What is connected and what has no driver"),
        ("msinfo32.exe", 0, "Πληροφορίες συστήματος", "System Information", "Μητρική, BIOS, μνήμη και όλα τα εξαρτήματα", "Motherboard, BIOS, memory and every component"),
        ("dxdiag.exe", 0, "Διαγνωστικά DirectX", "DirectX diagnostics", "Κάρτα γραφικών και ήχος, για προβλήματα σε παιχνίδια", "Graphics card and sound, for trouble in games"),
        (S + "about", 0, "Σχετικά με τον υπολογιστή", "About this PC", "Όνομα, μνήμη, έκδοση Windows", "Name, memory, Windows edition"),
        ("winver.exe", 0, "Έκδοση των Windows", "Windows version", "Ο ακριβής αριθμός, σε ένα μικρό παράθυρο", "The exact number, in a small window"),
        ("control.exe sysdm.cpl", 1, "Ιδιότητες συστήματος", "System Properties", "Όνομα υπολογιστή, εικονική μνήμη, επαναφορά", "Computer name, virtual memory, restore"),
        ("control.exe powercfg.cpl", 0, "Σχέδια παροχής ενέργειας", "Power plans", "Πότε κοιμάται και πόσο γρήγορα δουλεύει", "When it sleeps and how fast it works"),
        (S + "powersleep", 0, "Ενέργεια και ύπνος", "Power and sleep", "Πότε σβήνει η οθόνη", "When the screen turns off"),
        ("control.exe main.cpl", 0, "Ποντίκι", "Mouse", "Ταχύτητα, δείκτες, διπλό κλικ", "Speed, pointers, double click"),
        ("control.exe printers", 0, "Εκτυπωτές, το παλιό παράθυρο", "Printers, the classic window", "Όλοι μαζί, με δεξί κλικ για ρυθμίσεις", "All together, right-click for settings"),
        ("control.exe joy.cpl", 0, "Χειριστήρια παιχνιδιών", "Game controllers", "Δοκίμασε κάθε κουμπί του χειριστηρίου", "Test every button of the controller"),
    ]),
    ("Δίσκοι", "Drives", [
        ("mmc.exe diskmgmt.msc", 1, "Διαχείριση δίσκων", "Disk Management", "Διαμερίσματα και γράμματα δίσκων. Προσοχή: μπορεί να σβήσει ολόκληρο δίσκο.", "Partitions and drive letters. Careful: it can erase a whole drive."),
        ("cleanmgr.exe", 0, "Εκκαθάριση δίσκου", "Disk Cleanup", "Σβήνει προσωρινά αρχεία των Windows, αφού διαλέξεις", "Removes temporary Windows files, after you choose"),
        (S + "storagesense", 0, "Χώρος αποθήκευσης", "Storage", "Τι πιάνει χώρο, με κατηγορίες", "What takes up space, by category"),
        ("dfrgui.exe", 1, "Βελτιστοποίηση δίσκων", "Optimize Drives", "Τα Windows το κάνουν μόνα τους κάθε εβδομάδα. Εδώ βλέπεις πότε έγινε.", "Windows does it every week. Here you see when."),
        (S + "disksandvolumes", 1, "Δίσκοι και τόμοι", "Disks and volumes", "Η νέα σελίδα, με την υγεία των NVMe", "The new page, with NVMe health"),
        ("control.exe /name Microsoft.StorageSpaces", 1, "Χώροι αποθήκευσης", "Storage Spaces", "Πολλοί δίσκοι μαζί σαν ένας", "Several drives acting as one"),
        ("fsmgmt.msc", 1, "Κοινόχρηστοι φάκελοι", "Shared Folders", "Τι μοιράζεσαι στο δίκτυο και ποιος το έχει ανοιχτό", "What you share on the network and who has it open"),
    ]),
    ("Για διαχειριστές", "For administrators", [
        ("mmc.exe services.msc", 1, "Υπηρεσίες", "Services", "Προγράμματα που τρέχουν χωρίς παράθυρο. Μη σταματάς κάτι που δεν ξέρεις.", "Programs that run with no window. Don't stop what you don't know."),
        ("mmc.exe eventvwr.msc", 0, "Προβολή συμβάντων", "Event Viewer", "Τι κατέγραψαν τα Windows όταν κάτι κράσαρε", "What Windows recorded when something crashed"),
        ("mmc.exe taskschd.msc", 0, "Χρονοδιάγραμμα εργασιών", "Task Scheduler", "Τι ξεκινά μόνο του και πότε", "What starts on its own and when"),
        ("mmc.exe compmgmt.msc", 1, "Διαχείριση υπολογιστή", "Computer Management", "Δίσκοι, υπηρεσίες και συμβάντα σε ένα παράθυρο", "Disks, services and events in one window"),
        ("perfmon.exe /rel", 0, "Ιστορικό αξιοπιστίας", "Reliability Monitor", "Ημερολόγιο με κάθε κρασάρισμα. Το πιο χρήσιμο που δεν ξέρει κανείς.", "A calendar of every crash. The most useful tool nobody knows."),
        ("resmon.exe", 1, "Εποπτεία πόρων", "Resource Monitor", "Ποιο πρόγραμμα γράφει στον δίσκο ή στο δίκτυο", "Which program is writing to disk or network"),
        ("perfmon.exe", 0, "Εποπτεία επιδόσεων", "Performance Monitor", "Μετρήσεις σε γράφημα, για ώρες", "Measurements in a graph, over hours"),
        ("taskmgr.exe", 0, "Διαχείριση εργασιών", "Task Manager", "Και με Ctrl + Shift + Esc", "Also with Ctrl + Shift + Esc"),
        ("msconfig.exe", 1, "Ρύθμιση συστήματος", "System Configuration", "Ασφαλής εκκίνηση και εκκίνηση χωρίς ξένες υπηρεσίες", "Safe mode and starting without third-party services"),
        ("regedit.exe", 1, "Επεξεργαστής μητρώου", "Registry Editor", "Όλες οι κρυφές ρυθμίσεις. Ένα λάθος εδώ μπορεί να χαλάσει τα Windows.", "Every hidden setting. A mistake here can break Windows."),
        ("mmc.exe gpedit.msc", 1, "Πολιτικές ομάδας", "Group Policy Editor", "Κανόνες για όλο τον υπολογιστή. Μόνο σε Windows Pro.", "Rules for the whole computer. Windows Pro only."),
        ("mmc.exe secpol.msc", 1, "Τοπική πολιτική ασφαλείας", "Local Security Policy", "Κωδικοί, δικαιώματα, έλεγχοι. Μόνο σε Windows Pro.", "Passwords, rights, audits. Windows Pro only."),
        ("mmc.exe lusrmgr.msc", 1, "Τοπικοί χρήστες και ομάδες", "Local Users and Groups", "Λογαριασμοί και ποιος είναι διαχειριστής. Μόνο σε Windows Pro.", "Accounts and who is an administrator. Windows Pro only."),
        ("netplwiz.exe", 1, "Λογαριασμοί χρηστών", "User Accounts", "Το παλιό παράθυρο με τους χρήστες", "The classic window with the users"),
        ("mmc.exe certmgr.msc", 0, "Πιστοποιητικά", "Certificates", "Ψηφιακά πιστοποιητικά του λογαριασμού σου, π.χ. για υπογραφή", "Your account's digital certificates, e.g. for signing"),
        ("mdsched.exe", 1, "Έλεγχος μνήμης", "Memory Diagnostic", "Ελέγχει τη RAM στην επόμενη εκκίνηση. Αποθήκευσε πρώτα ό,τι έχεις ανοιχτό.", "Checks the RAM at the next start. Save your work first."),
        ("optionalfeatures.exe", 1, "Δυνατότητες των Windows", "Windows Features", "Πρόσθεσε Hyper-V, Sandbox, παλιό .NET", "Add Hyper-V, Sandbox, old .NET"),
        ("rstrui.exe", 1, "Επαναφορά συστήματος", "System Restore", "Γυρίζει τα Windows σε προηγούμενη μέρα. Τα αρχεία σου μένουν.", "Takes Windows back to an earlier day. Your files stay."),
        ("SystemPropertiesProtection.exe", 1, "Προστασία συστήματος", "System Protection", "Φτιάξε σημείο επαναφοράς πριν από μια μεγάλη αλλαγή", "Make a restore point before a big change"),
        ("rundll32.exe sysdm.cpl,EditEnvironmentVariables", 0, "Μεταβλητές περιβάλλοντος", "Environment variables", "Το PATH, χωρίς να ψάχνεις σε τρία παράθυρα", "The PATH, without digging through three windows"),
        ("control.exe admintools", 0, "Όλα τα εργαλεία των Windows", "All Windows Tools", "Ο φάκελος της Microsoft με τα εργαλεία διαχείρισης", "Microsoft's folder of admin tools"),
    ]),
    ("Προγράμματα και ασφάλεια", "Programs and security", [
        (S + "startupapps", 0, "Εφαρμογές εκκίνησης", "Startup apps", "Κλείσε όσα ανοίγουν μόνα τους", "Turn off what opens on its own"),
        ("explorer.exe shell:startup", 0, "Φάκελος εκκίνησης", "Startup folder", "Ό,τι συντόμευση βάλεις εδώ, ανοίγει με τα Windows", "Any shortcut you put here opens with Windows"),
        ("control.exe appwiz.cpl", 0, "Προγράμματα και δυνατότητες", "Programs and Features", "Η παλιά λίστα για απεγκατάσταση", "The classic uninstall list"),
        (S + "defaultapps", 0, "Προεπιλεγμένες εφαρμογές", "Default apps", "Με ποιο πρόγραμμα ανοίγει κάθε αρχείο", "Which program opens each file"),
        (S + "windowsupdate", 0, "Windows Update", "Windows Update", "Έλεγξε για ενημερώσεις", "Check for updates"),
        (S + "windowsupdate-history", 0, "Ιστορικό ενημερώσεων", "Update history", "Τι μπήκε και πότε, και αφαίρεση ενημέρωσης", "What was installed and when, and removing an update"),
        (S + "windowsupdate-optionalupdates", 0, "Προαιρετικές ενημερώσεις", "Optional updates", "Οδηγοί που δεν μπαίνουν μόνοι τους", "Drivers that don't install on their own"),
        ("explorer.exe windowsdefender:", 0, "Ασφάλεια των Windows", "Windows Security", "Ιοί, τείχος προστασίας, προστασία από ransomware", "Viruses, firewall, ransomware protection"),
        (S + "recovery", 0, "Αποκατάσταση", "Recovery", "Επαναφορά του υπολογιστή και ειδική εκκίνηση", "Reset this PC and advanced startup"),
        (S + "troubleshoot", 0, "Αντιμετώπιση προβλημάτων", "Troubleshoot", "Οι έτοιμοι οδηγοί της Microsoft", "Microsoft's ready-made troubleshooters"),
        (S + "privacy-location", 0, "Άδεια τοποθεσίας", "Location permission", "Ποιος βλέπει πού είσαι", "Who can see where you are"),
        (S + "privacy-webcam", 0, "Άδεια κάμερας", "Camera permission", "Ποιος ανοίγει την κάμερα", "Who can open the camera"),
        (S + "privacy-microphone", 0, "Άδεια μικροφώνου", "Microphone permission", "Ποιος ακούει το μικρόφωνο", "Who can hear the microphone"),
        ("control.exe /name Microsoft.CredentialManager", 0, "Αποθηκευμένοι κωδικοί", "Credential Manager", "Κωδικοί δικτύου που θυμούνται τα Windows", "Network passwords Windows remembers"),
        ("control.exe /name Microsoft.BitLockerDriveEncryption", 1, "BitLocker", "BitLocker", "Κλείδωμα δίσκου και το κλειδί ανάκτησης. Φύλαξέ το αλλού.", "Drive encryption and its recovery key. Keep it elsewhere."),
        ("mrt.exe", 1, "Αφαίρεση κακόβουλου λογισμικού", "Malicious Software Removal", "Το εργαλείο της Microsoft που κρύβεται στα Windows", "Microsoft's tool hidden inside Windows"),
    ]),
    ("Κρυφοί φάκελοι και κόλπα", "Hidden folders and tricks", [
        ("explorer.exe shell:::{ED7BA470-8E54-465E-825C-99712043E01C}", 0, "Όλες οι ρυθμίσεις σε μία λίστα", "All settings in one list", "Το λεγόμενο «God Mode»: πάνω από 200 ρυθμίσεις", "The so-called “God Mode”: over 200 settings"),
        ("control.exe", 0, "Πίνακας Ελέγχου", "Control Panel", "Ο παλιός, υπάρχει ακόμα", "The old one, it still exists"),
        ("explorer.exe shell:AppsFolder", 0, "Όλες οι εφαρμογές", "All apps", "Και του Store. Σύρε μία στην επιφάνεια για συντόμευση.", "Store apps too. Drag one to the desktop for a shortcut."),
        ("explorer.exe shell:SendTo", 0, "Μενού «Αποστολή προς»", "“Send to” menu", "Βάλε εδώ φακέλους, για να στέλνεις με δεξί κλικ", "Put folders here, to send files with a right-click"),
        ("explorer.exe shell:Local AppData", 0, "Φάκελος AppData Local", "AppData Local folder", "Εκεί κρατούν τα δεδομένα τους τα προγράμματα", "Where programs keep their data"),
        ("explorer.exe shell:RecycleBinFolder", 0, "Κάδος Ανακύκλωσης", "Recycle Bin", "Χρήσιμο αν χάθηκε το εικονίδιό του", "Handy if its icon is gone"),
        ("explorer.exe shell:PrintersFolder", 0, "Φάκελος εκτυπωτών", "Printers folder", "Απευθείας, για συντόμευση", "Straight there, for a shortcut"),
        ("explorer.exe ms-screenclip:", 0, "Φωτογραφία της οθόνης", "Screenshot", "Σαν το Windows + Shift + S, με ένα κλικ", "Like Windows + Shift + S, in one click"),
        ("osk.exe", 1, "Πληκτρολόγιο στην οθόνη", "On-screen keyboard", "Αν χάλασε ένα πλήκτρο", "When a key is broken"),
        ("charmap.exe", 0, "Χάρτης χαρακτήρων", "Character Map", "Σύμβολα που δεν έχει το πληκτρολόγιο", "Symbols the keyboard doesn't have"),
        ("rundll32.exe user32.dll,LockWorkStation", 0, "Κλείδωμα", "Lock", "Κλειδώνει την οθόνη αμέσως", "Locks the screen at once"),
        ("psr.exe", 0, "Καταγραφή βημάτων", "Steps Recorder", "Φωτογραφίζει κάθε κλικ, για να δείξεις ένα πρόβλημα", "Takes a picture at every click, to show a problem"),
        ("SystemPropertiesPerformance.exe", 1, "Εφέ των Windows", "Visual effects", "Κλείσε κινήσεις και σκιές σε αργό υπολογιστή", "Turn off animations and shadows on a slow computer"),
    ]),
]


def _parts(command):
    exe, _, args = command.partition(" ")
    return (exe, args) if exe.endswith(".exe") else ("mmc.exe", command)


def _path(name):
    return next((p for p in (os.path.join(SYSTEM, name), os.path.join(os.environ["SystemRoot"], name)) if os.path.isfile(p)), None)


def here(command):
    """Υπάρχει σε αυτή την έκδοση των Windows;"""
    exe, args = _parts(command)
    file = re.match(r"([\w.-]+\.(?:msc|cpl))\b", args)
    return bool(_path(exe) and (not file or _path(file[1])))


def listing():
    en = current() == "en"
    return [{"name": g[en], "items": [{"cmd": c, "admin": bool(a), "name": names[en], "help": helps[en], "here": here(c)}
                                      for c, a, *names_helps in g[2] for names, helps in [(names_helps[:2], names_helps[2:])]]} for g in GROUPS]


def _known(command):
    if not any(command == row[0] for g in GROUPS for row in g[2]):
        raise ValueError(T("Άγνωστη ρύθμιση"))
    if not here(command):
        raise ValueError(T("Δεν υπάρχει σε αυτή την έκδοση των Windows"))
    exe, args = _parts(command)
    return _path(exe), args


def launch(command):
    exe, args = _known(command)
    os.startfile(exe, "open", args)  # αν χρειάζεται άδεια διαχειριστή, τη ζητούν τα Windows


def shortcut(command):
    """Συντόμευση στην επιφάνεια εργασίας. Δεν αντικαθιστά άλλη με το ίδιο όνομα."""
    from .backup import known_folder
    exe, args = _known(command)
    name = next(row[2 + (current() == "en")] for g in GROUPS for row in g[2] if row[0] == command)
    name = re.sub(r'[<>:"/\\|?*]', " ", name).strip()
    desktop = known_folder("desktop")
    if not desktop:
        raise ValueError(T("Δεν βρίσκω την επιφάνεια εργασίας"))
    final, n = os.path.join(desktop, name + ".lnk"), 1
    while os.path.exists(final):
        n += 1
        final = os.path.join(desktop, f"{name} {n}.lnk")
    with tempfile.TemporaryDirectory() as temp:
        made = os.path.join(temp, "x.lnk")  # με λατινικό όνομα: το WScript.Shell δεν γράφει ελληνικά
        script = "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:NX_LNK);$s.TargetPath=$env:NX_EXE;$s.Arguments=$env:NX_ARGS;$s.Save()"
        subprocess.run([os.path.join(SYSTEM, "WindowsPowerShell", "v1.0", "powershell.exe"), "-NoProfile", "-NonInteractive", "-Command", script], creationflags=0x08000000, timeout=40,
                       env={**os.environ, "NX_LNK": made, "NX_EXE": exe, "NX_ARGS": args}, capture_output=True)
        if not os.path.isfile(made):
            raise ValueError(T("Η συντόμευση δεν φτιάχτηκε"))
        with open(made, "rb") as a, open(final, "xb") as b:
            b.write(a.read())
    history.log(T(t"Νέα συντόμευση: {final}"))
    return {"name": os.path.basename(final)[:-4]}

"""Γλώσσα EL / EN. Τα κείμενα γράφονται στα ελληνικά μέσα σε T("…") και εδώ είναι η αγγλική τους μετάφραση.

Νέο ή αλλαγμένο κείμενο θέλει και γραμμή στο EN, αλλιώς μένει ελληνικό. Οι τιμές μπαίνουν με {0}, {1}.
Η γλώσσα διαβάζεται στο άνοιγμα από το argos_config.json ("lang": "auto", "el" ή "en").
"""
import json
import os
import sys


def _config_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def system_lang() -> str:
    """Η γλώσσα των Windows: ελληνικά αν είναι ελληνικά, αλλιώς αγγλικά."""
    try:
        import ctypes
        return "el" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x08 else "en"
    except Exception:
        return "el" if os.environ.get("LANG", "el").lower().startswith("el") else "en"


def chosen_lang() -> str:
    try:
        with open(os.path.join(_config_dir(), "argos_config.json"), encoding="utf-8") as f:
            v = json.load(f).get("lang")
    except Exception:
        v = None
    return v if v in ("el", "en") else system_lang()


LANG = chosen_lang()


def T(s: str) -> str:
    return EN.get(s, s) if LANG == "en" else s


EN = {
    "ΚΙΝ ✕":
        "MOT ✕",
    "ΚΙΝ 1":
        "MOT 1",
    "ΚΙΝ 2":
        "MOT 2",
    "ΚΙΝ 3":
        "MOT 3",
    "Λάθος χρήστης ή κωδικός":
        "Wrong user or password",
    "Λάθος διεύθυνση ροής (404)":
        "Wrong stream address (404)",
    "Δεν απαντά η κάμερα":
        "No answer from the camera",
    "Η κάμερα αρνήθηκε τη σύνδεση":
        "The camera refused the connection",
    "Δεν βρέθηκε η ροή":
        "The stream was not found",
    "Δεν συνδέεται":
        "Cannot connect",
    "Δεν βρέθηκε σύστημα ήχου":
        "No sound system was found",
    "Δεν άνοιξε η κάρτα ήχου: {0}":
        "The sound card did not open: {0}",
    "Σύνδεση…":
        "Connecting…",
    "{0} — νέα προσπάθεια σε λίγο":
        "{0}, trying again soon",
    "Η ροή δεν έχει εικόνα":
        "The stream has no picture",
    " · ήχος":
        " · sound",
    "Χάθηκε το σήμα — επανασύνδεση…":
        "Signal lost, reconnecting…",
    "Κενή θέση":
        "Empty place",
    "Δεν έχει οριστεί RTSP διεύθυνση":
        "No RTSP address is set",
    "🔍 {0:.1f}×  (δεξί κλικ: επαναφορά)":
        "🔍 {0:.1f}×  (right click: reset)",
    "Αναμονή εικόνας…":
        "Waiting for the picture…",
    "Δεν":
        "No ",
    "Χάθηκε":
        "lost",
    "Λάθος":
        "Wrong",
    "αρνήθηκε":
        "refused",
    "⚠ ΚΙΝΗΣΗ ":
        "⚠ MOTION ",
    "τελευταία κίνηση ":
        "last motion ",
    " {0} · δοκιμαστική έκδοση":
        " {0} · test version",
    "Αυτόματη εναλλαγή κάθε {0} δευτ. (C)":
        "Automatic page change every {0} sec (C)",
    "Σχετικά":
        "About",
    "Πλήρης οθόνη (F11)":
        "Full screen (F11)",
    "Στιγμιότυπο επιλεγμένης κάμερας (S)":
        "Snapshot of the selected camera (S)",
    "Εγγραφή επιλεγμένης κάμερας σε HD (R)":
        "Record the selected camera in HD (R)",
    "Ένταση {0}%":
        "Volume {0}%",
    "Σίγαση / ήχος (M) — ο ήχος παίζει από την επιλεγμένη κάμερα":
        "Mute / sound (M): the sound comes from the selected camera",
    "⚙ Κάμερες":
        "⚙ Cameras",
    "Δεν υπάρχουν κάμερες ακόμα":
        "There are no cameras yet",
    "Πρόσθεσε τις κάμερες του σπιτιού: αυτόματη αναζήτηση ONVIF ή RTSP διεύθυνση.":
        "Add the cameras of your home: automatic ONVIF search or RTSP address.",
    "⚙  Προσθήκη καμερών":
        "⚙  Add cameras",
    "Κάμερα":
        "Camera",
    "Σελίδα":
        "Page",
    "Αυτή η κάμερα δεν στέλνει ήχο (έλεγξε ότι το μικρόφωνο είναι ενεργό)":
        "This camera sends no sound (check that its microphone is on)",
    "Ο ήχος δεν είναι διαθέσιμος":
        "Sound is not available",
    "Αυτή η κάμερα έχει μόνο μία ροή (δεν έχει οριστεί SD)":
        "This camera has only one stream (no SD is set)",
    "AUTO: SD στο πλέγμα, HD στο 1×1":
        "AUTO: SD in the grid, HD in 1×1",
    "Πάντα HD (υψηλή ανάλυση)":
        "Always HD (high resolution)",
    "Πάντα SD (ελαφριά ροή)":
        "Always SD (light stream)",
    "Ανίχνευση κίνησης: κλειστή":
        "Motion detection: off",
    "Ανίχνευση κίνησης: χαμηλή ευαισθησία":
        "Motion detection: low sensitivity",
    "Ανίχνευση κίνησης: μεσαία ευαισθησία":
        "Motion detection: medium sensitivity",
    "Ανίχνευση κίνησης: υψηλή ευαισθησία":
        "Motion detection: high sensitivity",
    "Πλήρης οθόνη — Esc για έξοδο · 1 / 2 / 4 διάταξη · ◀ ▶ σελίδα":
        "Full screen: Esc to leave · 1 / 2 / 4 layout · ◀ ▶ page",
    "Όλες οι κάμερες χωράνε σε μία σελίδα — διάλεξε 1×1 ή 1×2 για εναλλαγή":
        "All cameras fit on one page: choose 1×1 or 1×2 to change pages",
    "Αυτόματη εναλλαγή κάθε {0} δευτ.":
        "Automatic page change every {0} sec",
    "Άλλαξε η σειρά των καμερών":
        "The order of the cameras has changed",
    "Η εγγραφή σταμάτησε: {0}":
        "The recording stopped: {0}",
    "Κάνε πρώτα κλικ σε μια κάμερα για να την επιλέξεις":
        "First click a camera to select it",
    "Δεν υπάρχει ακόμα εικόνα από αυτή την κάμερα":
        "There is no picture from this camera yet",
    "Αποθηκεύτηκε: snapshots\\{0}":
        "Saved: snapshots\\{0}",
    "Αποτυχία αποθήκευσης: {0}":
        "Saving failed: {0}",
    "⏺ Εγγραφή σε HD: {0} → recordings\\":
        "⏺ Recording in HD: {0} → recordings\\",
    "Η εγγραφή σταμάτησε ({0}) — recordings\\{1}":
        "The recording stopped ({0}): recordings\\{1}",
    "Δεν αποθηκεύτηκαν οι ρυθμίσεις:\n{0}":
        "The settings were not saved:\n{0}",
    "«Ο Άργος Πανόπτης αποτελεί μία από τις πιο εμβληματικές μορφές της αρχαίας ελληνικής μυθολογίας. Γνωστός ως ο γίγαντας με τα εκατό μάτια, ο Άργος προσωποποιεί την απόλυτη εγρήγορση, την αδιάκοπη επιτήρηση και την πανταχού παρούσα γνώση. Το προσωνύμιό του, Πανόπτης (αυτός που βλέπει τα πάντα), δεν είναι απλώς περιγραφικό· είναι ο πυρήνας της μυθικής του ταυτότητας.»":
        "“Argos Panoptis is one of the most iconic figures of ancient Greek mythology. Known as the giant with a hundred eyes, Argos stands for absolute alertness, constant watching and knowledge that is present everywhere. His surname, Panoptis (the one who sees everything), is not just a description; it is the heart of his mythical identity.”",
    "Το Veagle Argos παρέχεται «ως έχει», δωρεάν και χωρίς καμία εγγύηση λειτουργίας, διαθεσιμότητας ή καταλληλότητας για συγκεκριμένο σκοπό. Ο δημιουργός δεν ευθύνεται για οποιαδήποτε ζημία, απώλεια δεδομένων ή εικόνας, ή για γεγονότα που δεν καταγράφηκαν.\n\nΕίναι εργαλείο προβολής για προσωπική, οικιακή χρήση. Δεν αντικαθιστά επαγγελματικό σύστημα ασφαλείας ή συναγερμού.\n\nΟ χρήστης είναι αποκλειστικά υπεύθυνος για τη νόμιμη χρήση των καμερών και των εγγραφών, και για τον σεβασμό της ιδιωτικότητας τρίτων (ΓΚΠΔ / GDPR): όχι λήψη δημόσιων χώρων, γειτόνων ή προσώπων χωρίς ενημέρωση, και κατάλληλη ειδοποίηση όπου απαιτείται.\n\nΔεν στέλνονται δεδομένα στο διαδίκτυο. Οι ρυθμίσεις και οι κωδικοί των καμερών αποθηκεύονται μόνο τοπικά, στο αρχείο argos_config.json δίπλα στο πρόγραμμα, σε απλό κείμενο: φύλαξε το στικάκι.\n\nΤα ONVIF, TP-Link και Tapo είναι εμπορικά σήματα των κατόχων τους. Το κείμενο για τον Άργο Πανόπτη παρατίθεται με αναφορά στην πηγή του (mythoi.org).":
        "Veagle Argos is provided “as is”, free of charge and with no guarantee of operation, availability or fitness for a particular purpose. Its creator is not responsible for any damage, loss of data or picture, or for events that were not recorded.\n\nIt is a viewing tool for personal, home use. It does not replace a professional security or alarm system.\n\nThe user alone is responsible for the lawful use of the cameras and the recordings, and for respecting the privacy of others (GDPR): no recording of public places, neighbours or people without informing them, and a suitable notice where required.\n\nNo data is sent to the internet. The settings and the camera passwords are stored only locally, in the file argos_config.json next to the program, as plain text: keep the USB stick safe.\n\nONVIF, TP-Link and Tapo are trademarks of their owners. The text about Argos Panoptis is given with a reference to its source (mythoi.org).",
    "Σχετικά με το {0}":
        "About {0}",
    "Το πρόγραμμα":
        "The program",
    "Ο Άργος Πανόπτης":
        "Argos Panoptis",
    "Όροι χρήσης":
        "Terms of use",
    "Κλείσιμο":
        "Close",
    "Φορητό πρόγραμμα προβολής καμερών ONVIF / RTSP για το σπίτι. Χωρίς εγκατάσταση, χωρίς cloud: όλα μένουν στο τοπικό δίκτυο.":
        "Portable program for viewing ONVIF / RTSP cameras at home. No installation, no cloud: everything stays on your local network.",
    "1 / 2 / 4   διάταξη 1×1 · 1×2 · 2×2          ← →   σελίδα ή κάμερα\nκλικ   επιλογή κάμερας + ήχος (ξανά κλικ: αποεπιλογή)\nδιπλό κλικ   μεγέθυνση σε 1×1 και πίσω\nροδέλα   ζουμ · σύρσιμο   μετακίνηση εικόνας · δεξί κλικ   επαναφορά\nσύρσιμο χωρίς ζουμ   αλλαγή σειράς καμερών\nAUTO / HD / SD   ποιότητα ανά κάμερα (πάνω δεξιά σε κάθε πλαίσιο)\nβελάκια στο πλαίσιο   περιστροφή κάμερας (PTZ)\nS στιγμιότυπο · R εγγραφή · M σίγαση · C εναλλαγή · F11 πλήρης οθόνη":
        "1 / 2 / 4   layout 1×1 · 1×2 · 2×2          ← →   page or camera\nclick   select a camera + sound (click again: unselect)\ndouble click   enlarge to 1×1 and back\nwheel   zoom · drag   move the picture · right click   reset\ndrag without zoom   change the order of the cameras\nAUTO / HD / SD   quality per camera (top right in each frame)\narrows in the frame   turn the camera (PTZ)\nS snapshot · R record · M mute · C page change · F11 full screen",
    "📁  Στιγμιότυπα":
        "📁  Snapshots",
    "📁  Εγγραφές":
        "📁  Recordings",
    "Πηγή: mythoi.org — Άργος Πανόπτης":
        "Source: mythoi.org, Argos Panoptis (in Greek)",
    "\nΓι' αυτό το όνομα: ένα πρόγραμμα που βλέπει από πολλά μάτια μαζί, χωρίς να κοιμάται.":
        "\nThat is why it has this name: a program that sees through many eyes at once, without ever sleeping.",
    "Κάμερες":
        "Cameras",
    "Οι κάμερές μου":
        "My cameras",
    "Η σειρά εδώ είναι η σειρά στο πλέγμα (ή σύρε τα πλαίσια). Διπλό κλικ για επεξεργασία.":
        "The order here is the order in the grid (or drag the frames). Double click to edit.",
    "Όνομα":
        "Name",
    "Διεύθυνση":
        "Address",
    "Ροές":
        "Streams",
    "🔍  Αναζήτηση στο δίκτυο":
        "🔍  Search the network",
    "＋  Προσθήκη χειροκίνητα":
        "＋  Add by hand",
    "✎  Επεξεργασία":
        "✎  Edit",
    "▲  Πάνω":
        "▲  Up",
    "▼  Κάτω":
        "▼  Down",
    "✕  Διαγραφή":
        "✕  Delete",
    "AUTO: ελαφριά ροή (SD) στο πλέγμα, HD μόνο στο 1×1":
        "AUTO: light stream (SD) in the grid, HD only in 1×1",
    "Ώρα και ημερομηνία πάνω σε κάθε κάμερα":
        "Time and date on top of each camera",
    "Άνοιγμα κατευθείαν σε πλήρη οθόνη":
        "Open straight in full screen",
    "Αυτόματη εναλλαγή κάθε":
        "Automatic page change every",
    "δευτερόλεπτα":
        "seconds",
    "Όπως τα Windows / As in Windows":
        "Όπως τα Windows / As in Windows",
    "Ελληνικά":
        "Ελληνικά",
    "Γλώσσα / Language":
        "Γλώσσα / Language",
    "Ρυθμίσεις: {0}":
        "Settings: {0}",
    "Η γλώσσα θα αλλάξει στο επόμενο άνοιγμα του προγράμματος.\n\nThe language will change the next time you open the program.":
        "Η γλώσσα θα αλλάξει στο επόμενο άνοιγμα του προγράμματος.\n\nThe language will change the next time you open the program.",
    "Κάμερα {0}":
        "Camera {0}",
    "Διαγραφή":
        "Delete",
    "Να αφαιρεθεί η κάμερα «{0}»;":
        "Remove the camera “{0}”?",
    "Αναζήτηση ONVIF":
        "ONVIF search",
    "Κάμερες στο δίκτυο":
        "Cameras on the network",
    "Μοντέλο":
        "Model",
    "↻  Ξανά":
        "↻  Again",
    "＋  Προσθήκη επιλεγμένης":
        "＋  Add the selected one",
    "Αναζήτηση… (3 δευτερόλεπτα)":
        "Searching… (3 seconds)",
    "Σφάλμα: {0}":
        "Error: {0}",
    "✓ υπάρχει":
        "✓ exists",
    "Βρέθηκαν {0}. Διάλεξε μία και πάτα «Προσθήκη».":
        "Found {0}. Choose one and press “Add”.",
    "Δεν βρέθηκε καμία. Έλεγξε ότι είσαι στο ίδιο δίκτυο, ότι το ONVIF είναι ενεργό στην κάμερα και ότι το Windows Firewall επιτρέπει το πρόγραμμα. Μπορείς και χειροκίνητα με την IP.":
        "None was found. Check that you are on the same network, that ONVIF is turned on in the camera and that the Windows Firewall allows the program. You can also add it by hand with its IP.",
    "IP ή ONVIF διεύθυνση":
        "IP or ONVIF address",
    "π.χ. 192.168.1.50 ή 192.168.1.50:2020 (Tapo)":
        "e.g. 192.168.1.50 or 192.168.1.50:2020 (Tapo)",
    "Χρήστης":
        "User",
    "Κωδικός":
        "Password",
    "RTSP κύρια ροή (HD)":
        "RTSP main stream (HD)",
    "RTSP δευτερεύουσα (SD)":
        "RTSP second stream (SD)",
    "προαιρετικό, για το πλέγμα":
        "optional, for the grid",
    "⟳  Ανάκτηση ροών μέσω ONVIF":
        "⟳  Get the streams through ONVIF",
    "Συμπλήρωσε IP, χρήστη, κωδικό και πάτα «Ανάκτηση», ή γράψε απευθείας RTSP.":
        "Fill in IP, user and password and press “Get the streams”, or write the RTSP address yourself.",
    "▶  Δοκιμή":
        "▶  Test",
    "Αποθήκευση":
        "Storage",
    "Άκυρο":
        "Cancel",
    "Γράψε πρώτα την IP της κάμερας.":
        "First write the IP of the camera.",
    "Επικοινωνία με την κάμερα…":
        "Talking to the camera…",
    "✓ {0}{1} προφίλ: {2}{3}":
        "✓ {0}{1} profiles: {2}{3}",
    "Δεν υπάρχει RTSP διεύθυνση για δοκιμή.":
        "There is no RTSP address to test.",
    "Άνοιγμα ροής…":
        "Opening the stream…",
    "Άνοιξε αλλά δεν ήρθε εικόνα":
        "It opened but no picture came",
    "✓ Λειτουργεί — {0}x{1} {2} · ":
        "✓ It works: {0}x{1} {2} · ",
    "ήχος {0}":
        "sound {0}",
    "χωρίς ήχο":
        "no sound",
    "Χρειάζεται τουλάχιστον μία RTSP διεύθυνση (ή πάτα «Ανάκτηση ροών»).":
        "At least one RTSP address is needed (or press “Get the streams”).",
    "Η διεύθυνση ροής πρέπει να ξεκινά με rtsp://":
        "The stream address must start with rtsp://",
    "Λάθος χρήστης ή κωδικός (HTTP %d)":
        "Wrong user or password (HTTP %d)",
    "HTTP %d από την κάμερα":
        "HTTP %d from the camera",
    "Δεν απαντά η κάμερα: {0}":
        "No answer from the camera: {0}",
    "Μη έγκυρη απάντηση ONVIF":
        "Invalid ONVIF answer",
    "Λάθος χρήστης ή κωδικός (":
        "Wrong user or password (",
    "κωδικός":
        "password",
    "Η κάμερα δεν έδωσε RTSP διεύθυνση":
        "The camera gave no RTSP address",
    "Δεν βρέθηκαν προφίλ βίντεο":
        "No video profiles were found",
    "Δεν βρέθηκε RTSP stream":
        "No RTSP stream was found",
}

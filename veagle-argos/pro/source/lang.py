"""Γλώσσα EL / EN. Τα κείμενα γράφονται στα ελληνικά μέσα σε T("…") και εδώ είναι η αγγλική τους μετάφραση.

Νέο ή αλλαγμένο κείμενο θέλει και γραμμή στο EN, αλλιώς μένει ελληνικό. Οι τιμές μπαίνουν με {0}, {1}.
Η γλώσσα διαβάζεται στο άνοιγμα από το argos_pro_config.json ("lang": "auto", "el" ή "en").
"""
import json
import os
import sys


def _config_dir():
    if getattr(sys, "frozen", False):
        return os.environ.get("VEAGLE_ARGOS_DIR") or os.path.dirname(os.path.abspath(sys.executable))
    return os.environ.get("VEAGLE_ARGOS_DIR") or os.path.dirname(os.path.abspath(__file__))


def system_lang() -> str:
    """Η γλώσσα των Windows: ελληνικά αν είναι ελληνικά, αλλιώς αγγλικά."""
    try:
        import ctypes
        return "el" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x08 else "en"
    except Exception:
        return "el" if os.environ.get("LANG", "el").lower().startswith("el") else "en"


def chosen_lang() -> str:
    try:
        with open(os.path.join(_config_dir(), "argos_pro_config.json"), encoding="utf-8") as f:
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
    "Ναι":
        "Yes",
    "Όχι":
        "No",
    "Εμφάνιση":
        "Display",
    "Χρώματα":
        "Colours",
    "Φόντο":
        "Background",
    "Σκούρο μπλε":
        "Dark blue",
    "Μαύρο":
        "Black",
    "Ανθρακί":
        "Charcoal",
    "Χρώμα έμφασης":
        "Accent colour",
    "Κόκκινο VEAGLE":
        "VEAGLE red",
    "Μπλε":
        "Blue",
    "Πράσινο":
        "Green",
    "Κεχριμπαρί":
        "Amber",
    "Μοβ":
        "Violet",
    "Πάνω σε κάθε κάμερα":
        "On top of each camera",
    "Όνομα κάμερας":
        "Camera name",
    "Κουμπί ποιότητας (AUTO / HD / SD)":
        "Quality button (AUTO / HD / SD)",
    "Κουμπί ανίχνευσης κίνησης (ΚΙΝ)":
        "Motion detection button (MOT)",
    "Κουκκίδα κατάστασης":
        "Status dot",
    "Βελάκια περιστροφής όταν περνά το ποντίκι":
        "Turning arrows when the mouse is over it",
    "Ανάλυση και καρέ όταν περνά το ποντίκι":
        "Resolution and frame rate when the mouse is over it",
    "Ώρα και ημερομηνία":
        "Time and date",
    "Μορφή ώρας":
        "Time format",
    "π.χ. %H:%M ή %d/%m/%Y  %H:%M:%S":
        "e.g. %H:%M or %d/%m/%Y  %H:%M:%S",
    "Μέγεθος γραμμάτων ονόματος":
        "Size of the name letters",
    "Κενό ανάμεσα στις κάμερες":
        "Gap between cameras",
    "Γέμισμα πλαισίου (κόβει λίγο τις άκρες της εικόνας)":
        "Fill the frame (cuts the edges of the picture a little)",
    "Γραμμή εργαλείων":
        "Toolbar",
    "Αλλαγή σελίδας":
        "Page change",
    "Ένταση και σίγαση":
        "Volume and mute",
    "Εγγραφή":
        "Recording",
    "Στιγμιότυπο":
        "Snapshot",
    "Βιβλιοθήκη εγγραφών":
        "Recordings library",
    "Σύνδεσμος ferelis.gr":
        "ferelis.gr link",
    "Διατάξεις":
        "Layouts",
    "Ποιες διατάξεις φαίνονται στη γραμμή":
        "Layouts shown in the toolbar",
    "1+5 (μία μεγάλη και πέντε μικρές)":
        "1+5 (one large and five small)",
    "3×3 (εννέα κάμερες)":
        "3×3 (nine cameras)",
    "4×4 (δεκαέξι κάμερες)":
        "4×4 (sixteen cameras)",
    "Δική μου διάταξη (▦)":
        "My layout (▦)",
    "Δική μου: γραμμές":
        "My layout: rows",
    "Δική μου: στήλες":
        "My layout: columns",
    "Ροές και απόδοση":
        "Streams and performance",
    "AUTO: ελαφριά ροή (SD) στο πλέγμα, HD μόνο στο 1×1":
        "AUTO: light stream (SD) in the grid, HD only in 1×1",
    "Όριο καρέ ανά κάμερα στο πλέγμα":
        "Frame limit per camera in the grid",
    "0 = χωρίς όριο. Βάλε 8–12 αν ο υπολογιστής ζορίζεται με 9 ή 16 κάμερες.":
        "0 = no limit. Use 8–12 if the computer struggles with 9 or 16 cameras.",
    "Σύνδεση RTSP":
        "RTSP connection",
    "TCP (σταθερή)":
        "TCP (steady)",
    "UDP (μικρότερη καθυστέρηση)":
        "UDP (less delay)",
    "Αυτόματη εναλλαγή":
        "Automatic page change",
    "Αλλαγή σελίδας κάθε":
        "Change page every",
    "δευτ.":
        "sec",
    "Να ξεκινά μόνη της στο άνοιγμα":
        "Start by itself when the program opens",
    "Κίνηση":
        "Motion",
    "Λειτουργίες κίνησης (γενικός διακόπτης)":
        "Motion functions (main switch)",
    "Η ευαισθησία ορίζεται σε κάθε κάμερα χωριστά, με το κουμπί ΚΙΝ ή από τις επιλογές της.":
        "The sensitivity is set for each camera separately, with the MOT button or in its options.",
    "Έλεγχος και στις κάμερες που δεν φαίνονται στην οθόνη":
        "Also check cameras that are not on the screen",
    "Κρατά ανοιχτή την ελαφριά ροή κάθε κάμερας που έχει ενεργή κίνηση.":
        "Keeps the light stream open for every camera that has motion turned on.",
    "Ευαισθησία: πόσο της εικόνας πρέπει να αλλάξει":
        "Sensitivity: how much of the picture must change",
    "ΚΙΝ 1 (χαμηλή)":
        "MOT 1 (low)",
    "ΚΙΝ 2 (μεσαία)":
        "MOT 2 (medium)",
    "ΚΙΝ 3 (υψηλή)":
        "MOT 3 (high)",
    "Πόσο να διαφέρει κάθε σημείο":
        "How much each point must differ",
    "Συνεχόμενοι έλεγχοι πριν μετρήσει ως κίνηση":
        "Checks in a row before it counts as motion",
    "Έλεγχος κάθε":
        "Check every",
    "Αγνόησε απότομη αλλαγή φωτός σε όλη την εικόνα":
        "Ignore a sudden change of light in the whole picture",
    "Ωράριο":
        "Schedule",
    "Κίνηση μόνο σε συγκεκριμένες ώρες":
        "Motion only at certain hours",
    "Από":
        "From",
    "Έως":
        "Until",
    "Στην οθόνη":
        "On the screen",
    "Κόκκινο περίγραμμα και ώρα κίνησης":
        "Red frame and time of motion",
    "Ένδειξη τελευταίας κίνησης":
        "Show the last motion",
    "Αυτόματη μεγέθυνση της κάμερας που βλέπει κίνηση":
        "Automatically enlarge the camera that sees motion",
    "Διάρκεια μεγέθυνσης":
        "Stay enlarged for",
    "Στην κίνηση":
        "On motion",
    "Αυτόματη εγγραφή στην κίνηση":
        "Record automatically on motion",
    "Κράτα πριν από την κίνηση":
        "Keep before the motion",
    "Για να γίνει, η ροή εγγραφής μένει συνεχώς ανοιχτή.":
        "For this, the recording stream stays open all the time.",
    "Συνέχισε μετά την τελευταία κίνηση":
        "Continue after the last motion",
    "Μέγιστη διάρκεια ενός αρχείου κίνησης":
        "Longest length of one motion file",
    "λεπτά":
        "minutes",
    "Στιγμιότυπο στην κίνηση":
        "Snapshot on motion",
    "Συνεχής εγγραφή":
        "Continuous recording",
    "Συνεχής εγγραφή όλων των καμερών":
        "Continuous recording of all cameras",
    "Μπορείς να την αλλάξεις ανά κάμερα. Πιάνει πολύ χώρο: όρισε όριο στην «Αποθήκευση».":
        "You can change it for each camera. It takes a lot of space: set a limit in “Storage”.",
    "Αρχεία":
        "Files",
    "Ποιότητα εγγραφής":
        "Recording quality",
    "HD (κύρια ροή)":
        "HD (main stream)",
    "SD (ελαφριά ροή)":
        "SD (light stream)",
    "Εγγραφή και του ήχου":
        "Record the sound too",
    "Νέο αρχείο κάθε":
        "New file every",
    "Ποιότητα στιγμιοτύπων":
        "Snapshot quality",
    "Ειδοποιήσεις":
        "Notifications",
    "Ειδοποίηση των Windows στην κίνηση":
        "Windows notification on motion",
    "Ήχος στην κίνηση":
        "Sound on motion",
    "Δικός μου ήχος (.wav)":
        "My own sound (.wav)",
    "Κενό = ήχος των Windows":
        "Empty = the Windows sound",
    "Όχι πάνω από μία ειδοποίηση ανά κάμερα κάθε":
        "No more than one notification per camera every",
    "Ειδοποίηση όταν χαθεί κάμερα":
        "Notification when a camera is lost",
    "Αφού λείπει για":
        "After it has been missing for",
    "Ώρες ησυχίας":
        "Quiet hours",
    "Χωρίς ήχο και ειδοποιήσεις σε συγκεκριμένες ώρες":
        "No sound and no notifications at certain hours",
    "Οι εγγραφές συνεχίζουν κανονικά.":
        "Recordings continue normally.",
    "🔔  Δοκιμή ειδοποίησης":
        "🔔  Test the notification",
    "Αποθήκευση":
        "Storage",
    "Φάκελοι":
        "Folders",
    "Εγγραφές":
        "Recordings",
    "Κενό = φάκελος recordings δίπλα στο πρόγραμμα":
        "Empty = folder recordings next to the program",
    "Στιγμιότυπα":
        "Snapshots",
    "Κενό = φάκελος snapshots δίπλα στο πρόγραμμα":
        "Empty = folder snapshots next to the program",
    "Ξεχωριστός υποφάκελος για κάθε ημέρα":
        "Separate subfolder for each day",
    "Αυτόματη διαγραφή παλιών":
        "Automatic deletion of old files",
    "Διαγραφή παλιών αυτόματων εγγραφών":
        "Delete old automatic recordings",
    "Σβήνονται ΟΡΙΣΤΙΚΑ μόνο εγγραφές κίνησης, συνεχείς και στιγμιότυπα κίνησης. Ποτέ όσα έγραψες με το χέρι ή κλείδωσες.":
        "Only motion recordings, continuous ones and motion snapshots are deleted FOR EVER. Never those you recorded by hand or locked.",
    "Κράτα τις τελευταίες":
        "Keep the last",
    "ημέρες":
        "days",
    "0 = χωρίς όριο ημερών":
        "0 = no limit of days",
    "Το πολύ":
        "At most",
    "0 = χωρίς όριο χώρου":
        "0 = no limit of space",
    "Σταμάτα τις αυτόματες εγγραφές αν μείνουν λιγότερα από":
        "Stop automatic recordings if there is less left than",
    "Πρόγραμμα":
        "Program",
    "Άνοιγμα και κλείσιμο":
        "Opening and closing",
    "Γλώσσα / Language":
        "Γλώσσα / Language",
    "Όπως τα Windows / As in Windows":
        "Όπως τα Windows / As in Windows",
    "Ελληνικά":
        "Ελληνικά",
    "Άνοιγμα σε πλήρη οθόνη":
        "Open in full screen",
    "Άνοιγμα δίπλα στο ρολόι":
        "Open next to the clock",
    "Να ξεκινά μαζί με τα Windows":
        "Start together with Windows",
    "Όταν πατάω το ✕":
        "When I press ✕",
    "Κλείνει το πρόγραμμα":
        "The program closes",
    "Συνεχίζει δίπλα στο ρολόι":
        "It continues next to the clock",
    "Πάντα πάνω από τα άλλα παράθυρα":
        "Always on top of other windows",
    "Να μην κοιμάται ο υπολογιστής όσο τρέχει":
        "Keep the computer awake while it runs",
    "Ρυθμίσεις":
        "Settings",
    "⇪  Εξαγωγή ρυθμίσεων (χωρίς κάμερες)":
        "⇪  Export settings (without cameras)",
    "⇩  Εισαγωγή ρυθμίσεων":
        "⇩  Import settings",
    "↺  Επαναφορά αρχικών ρυθμίσεων":
        "↺  Back to the original settings",
    "Πλήκτρα":
        "Keys",
    "Διάταξη 1×1":
        "Layout 1×1",
    "Διάταξη 1×2":
        "Layout 1×2",
    "Διάταξη 2×2":
        "Layout 2×2",
    "Διάταξη 2×3":
        "Layout 2×3",
    "Διάταξη 1+5":
        "Layout 1+5",
    "Διάταξη 3×3":
        "Layout 3×3",
    "Διάταξη 4×4":
        "Layout 4×4",
    "Δική μου διάταξη":
        "My layout",
    "Προηγούμενη σελίδα":
        "Previous page",
    "Επόμενη σελίδα":
        "Next page",
    "Πλήρης οθόνη":
        "Full screen",
    "Σίγαση":
        "Mute",
    "Βιβλιοθήκη":
        "Library",
    "Παύση/συνέχεια λειτουργιών κίνησης":
        "Pause/continue motion functions",
    "Εγγραφή στην κίνηση":
        "Recording on motion",
    "Ειδοποίηση Windows":
        "Windows notification",
    "Ήχος":
        "Sound",
    "Αυτόματη μεγέθυνση":
        "Automatic enlarging",
    "Κάμερα":
        "Camera",
    "όχι αντικείμενο":
        "not an object",
    "Δεν είναι αρχείο ρυθμίσεων του Argos Pro":
        "This is not a settings file of Argos Pro",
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
    "Εικόνα":
        "Picture",
    "Επανεκκίνηση κάμερας":
        "Restart the camera",
    "Συσκευή":
        "Device",
    "Η κάμερα θα χαθεί για 1–2 λεπτά. Να γίνει επανεκκίνηση;":
        "The camera will be gone for 1–2 minutes. Restart it?",
    "Φωτεινότητα":
        "Brightness",
    "Κορεσμός χρώματος":
        "Colour saturation",
    "Αντίθεση":
        "Contrast",
    "Οξύτητα":
        "Sharpness",
    "Αυτόματα":
        "Automatic",
    "Ημέρα (έγχρωμη)":
        "Day (colour)",
    "Νύχτα (ασπρόμαυρη)":
        "Night (black and white)",
    "Η κάμερα δεν έχει διεύθυνση ONVIF":
        "The camera has no ONVIF address",
    "Μοντέλο":
        "Model",
    "κωδικός":
        "password",
    "Ημέρα / νύχτα":
        "Day / night",
    "Αυτή η κάμερα δεν δέχεται τον χρήστη της για τις ρυθμίσεις Tapo (ζητά τον λογαριασμό TP-Link, που το Argos Pro δεν χρησιμοποιεί). Η εικόνα δουλεύει κανονικά και πιο κάτω έχεις όσες ρυθμίσεις δίνει μέσω ONVIF.":
        "This camera does not accept its user for the Tapo settings (it asks for the TP-Link account, which Argos Pro does not use). The picture works normally, and below you have the settings it gives through ONVIF.",
    "Η κάμερα κλείδωσε προσωρινά τις συνδέσεις. Δοκίμασε ξανά σε μισή ώρα.":
        "The camera has locked connections for a while. Try again in half an hour.",
    "Δεν απάντησε η υπηρεσία ρυθμίσεων της κάμερας":
        "The settings service of the camera did not answer",
    "Ανίχνευση από την κάμερα":
        "Detection by the camera",
    "{0}: ευαισθησία":
        "{0}: sensitivity",
    "Συναγερμός όταν ανιχνεύει":
        "Alarm when it detects something",
    "Συναγερμός":
        "Alarm",
    "Τρόπος συναγερμού":
        "Type of alarm",
    "Ήχος και φως":
        "Sound and light",
    "Μόνο ήχος":
        "Sound only",
    "Μόνο φως":
        "Light only",
    "Μικρόφωνο ανοιχτό":
        "Microphone on",
    "Ένταση μικροφώνου":
        "Microphone volume",
    "Ένταση ηχείου":
        "Speaker volume",
    "Ήχος στις εγγραφές της SD":
        "Sound in the SD card recordings",
    "Υπέρυθρο (ασπρόμαυρη)":
        "Infrared (black and white)",
    "Λευκό φως (έγχρωμη)":
        "White light (colour)",
    "Έξυπνη (φως στην κίνηση)":
        "Smart (light on motion)",
    "Διπλή":
        "Double",
    "Με το φως του χώρου":
        "With the light of the place",
    "Φωτισμός τη νύχτα":
        "Light at night",
    "κανονική":
        "normal",
    "χωρίς διαμόρφωση":
        "not formatted",
    "Κάρτα SD":
        "SD card",
    "Απόρρητο (κλείνει η εικόνα)":
        "Privacy (turns the picture off)",
    "Η κάμερα θα σταματήσει να βλέπει μέχρι να το ξανακλείσεις. Συνέχεια;":
        "The camera will stop seeing until you turn this off again. Continue?",
    "Λυχνία κάμερας (LED)":
        "Camera light (LED)",
    "Ειδοποιήσεις στο κινητό (εφαρμογή Tapo)":
        "Notifications on the phone (Tapo app)",
    "Νύχτα":
        "Night",
    "Αναστροφή εικόνας":
        "Flip the picture",
    "Διόρθωση παραμόρφωσης φακού":
        "Lens distortion correction",
    "Συχνότητα φωτισμού":
        "Light frequency",
    "50 Hz (Ελλάδα)":
        "50 Hz (Greece, Europe)",
    "Άνθρωπος":
        "Person",
    "Όχημα":
        "Vehicle",
    "Κατοικίδιο":
        "Pet",
    "Αυτόματη παρακολούθηση στόχου":
        "Follow the target automatically",
    "Σειρήνα τώρα":
        "Siren now",
    "Θα ακουστεί δυνατά η σειρήνα της κάμερας. Συνέχεια;":
        "The siren of the camera will sound loudly. Continue?",
    "Σταμάτα τη σειρήνα":
        "Stop the siren",
    "Η κάμερα συνδέθηκε, αλλά δεν έδωσε καμία ρύθμιση":
        "The camera connected but gave no settings",
    "Απόχρωση":
        "Hue",
    "WDR (έντονες αντιθέσεις φωτός)":
        "WDR (strong light contrast)",
    "Ένταση WDR":
        "WDR strength",
    "Αντιστάθμιση φωτός από πίσω (BLC)":
        "Backlight compensation (BLC)",
    "Μείωση έντονων φώτων (HLC)":
        "Strong light reduction (HLC)",
    "Ευαισθησία ημέρας/νύχτας":
        "Day/night sensitivity",
    "Μείωση θορύβου":
        "Noise reduction",
    "Ένταση μείωσης θορύβου":
        "Noise reduction strength",
    "Ένταση υπέρυθρου":
        "Infrared strength",
    "Ένταση λευκού φωτός":
        "White light strength",
    "Καθαρισμός ομίχλης":
        "Fog removal",
    "Κάθετη λήψη (διάδρομος)":
        "Vertical view (corridor)",
    "Ισορροπία λευκού":
        "White balance",
    "Ταχύτητα κλείστρου":
        "Shutter speed",
    "Ενίσχυση (gain)":
        "Gain",
    "Σταθεροποίηση εικόνας":
        "Picture stabilisation",
    "Ανοιχτό":
        "On",
    "Κλειστό":
        "Off",
    "Με ωράριο":
        "By schedule",
    "Υπέρυθρο":
        "Infrared",
    "Έξυπνο":
        "Smart",
    "Γενική":
        "General",
    "Προχωρημένη":
        "Advanced",
    "Χειροκίνητα":
        "Manual",
    "Ο χρήστης δεν έχει δικαίωμα αλλαγής ρυθμίσεων στην κάμερα":
        "The user is not allowed to change settings on the camera",
    "Κλείσε πρώτα το WDR":
        "Turn off WDR first",
    "Δεν γίνεται μαζί με το WDR":
        "Not possible together with WDR",
    "Κλείσε πρώτα το BLC":
        "Turn off BLC first",
    "Κλείσε πρώτα το HLC":
        "Turn off HLC first",
    "Δεν το υποστηρίζει η κάμερα":
        "The camera does not support it",
    "Η κάμερα το αρνήθηκε ({0})":
        "The camera refused it ({0})",
    "Δεν απαντά η υπηρεσία ρυθμίσεων (ISAPI) της κάμερας":
        "The settings service (ISAPI) of the camera does not answer",
    "Ευαισθησία κίνησης":
        "Motion sensitivity",
    "Η κάμερα δεν δίνει πια αυτή τη ρύθμιση. Πάτα «Ανανέωση».":
        "The camera no longer gives this setting. Press “Refresh”.",
    "Δεν απαντά η υπηρεσία ρυθμίσεων της Reolink (έλεγξε ότι το HTTPS είναι ενεργό στην κάμερα)":
        "The Reolink settings service does not answer (check that HTTPS is turned on in the camera)",
    "Η κάμερα δεν μοιάζει με Reolink":
        "The camera does not look like a Reolink",
    "Έγχρωμη":
        "Colour",
    "Ασπρόμαυρη":
        "Black and white",
    "Περιστροφή 180°":
        "Rotate 180°",
    "Καθρέφτης":
        "Mirror",
    "Υπέρυθρο φως":
        "Infrared light",
    "Προβολέας":
        "Spotlight",
    "Ένταση προβολέα":
        "Spotlight strength",
    "Μόνο ONVIF":
        "ONVIF only",
    "Κενή θέση":
        "Empty place",
    "Δεν έχει οριστεί RTSP διεύθυνση":
        "No RTSP address is set",
    "Σύνδεση…":
        "Connecting…",
    "⏺ ΚΙΝ":
        "⏺ MOT",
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
    "Δική μου: {0}×{1}":
        "My layout: {0}×{1}",
    "Αυτόματη εναλλαγή κάθε {0} δευτ.":
        "Automatic page change every {0} sec",
    "Όλες οι κάμερες":
        "All cameras",
    "Σχετικά":
        "About",
    "Στιγμιότυπο επιλεγμένης κάμερας":
        "Snapshot of the selected camera",
    "Εγγραφή επιλεγμένης κάμερας":
        "Record the selected camera",
    "Ένταση {0}%":
        "Volume {0}%",
    "Σίγαση / ήχος — παίζει η επιλεγμένη κάμερα":
        "Mute / sound: the selected camera plays",
    "⚙ Ρυθμίσεις":
        "⚙ Settings",
    "📹 Κάμερες":
        "📹 Cameras",
    "Δεν υπάρχουν κάμερες ακόμα":
        "There are no cameras yet",
    "Πρόσθεσε τις κάμερες του σπιτιού: αυτόματη αναζήτηση ONVIF ή RTSP διεύθυνση.":
        "Add the cameras of your home: automatic ONVIF search or RTSP address.",
    "⚙  Προσθήκη καμερών":
        "⚙  Add cameras",
    "⇩  Φέρε τις κάμερες από το Veagle Argos":
        "⇩  Bring the cameras from Veagle Argos",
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
    "Πλήρης οθόνη — Esc για έξοδο":
        "Full screen: Esc to leave",
    "Όλες οι κάμερες χωράνε σε μία σελίδα — διάλεξε 1×1 ή 1×2 για εναλλαγή":
        "All cameras fit on one page: choose 1×1 or 1×2 to change pages",
    "Άλλαξε η σειρά των καμερών":
        "The order of the cameras has changed",
    "Η εγγραφή σταμάτησε: {0}":
        "The recording stopped: {0}",
    "Κάνε πρώτα κλικ σε μια κάμερα για να την επιλέξεις":
        "First click a camera to select it",
    "Αποθηκεύτηκε: {0}":
        "Saved: {0}",
    "Δεν υπάρχει ακόμα εικόνα από αυτή την κάμερα":
        "There is no picture from this camera yet",
    "Αποτυχία αποθήκευσης: {0}":
        "Saving failed: {0}",
    "⏺ Εγγραφή: {0}":
        "⏺ Recording: {0}",
    "Η εγγραφή σταμάτησε ({0}) — {1}":
        "The recording stopped ({0}): {1}",
    "Διάλεξε το argos_config.json":
        "Choose argos_config.json",
    "Ρυθμίσεις Argos":
        "Argos settings",
    "Δεν διαβάστηκε το αρχείο. Διάλεξε το argos_config.json του Veagle Argos.":
        "The file could not be read. Choose the argos_config.json of Veagle Argos.",
    "Προστέθηκαν {0} κάμερες από το Veagle Argos":
        "{0} cameras were added from Veagle Argos",
    "Υπάρχουν ήδη όλες":
        "They are all here already",
    "📷  Στιγμιότυπο":
        "📷  Snapshot",
    "⏹  Τέλος εγγραφής":
        "⏹  Stop recording",
    "⏺  Εγγραφή":
        "⏺  Record",
    "🎞  Εγγραφές αυτής της κάμερας":
        "🎞  Recordings of this camera",
    "Κλειστή":
        "Off",
    "Χαμηλή ευαισθησία":
        "Low sensitivity",
    "Μεσαία":
        "Medium",
    "Υψηλή":
        "High",
    "Ποιότητα":
        "Quality",
    "Θέσεις":
        "Positions",
    "▦  Περιοχές κίνησης…":
        "▦  Motion areas…",
    "🎛  Ρυθμίσεις της συσκευής…":
        "🎛  Device settings…",
    "✎  Επιλογές κάμερας…":
        "✎  Camera options…",
    "Λειτουργίες κίνησης: ενεργές":
        "Motion functions: on",
    "Λειτουργίες κίνησης: σε παύση":
        "Motion functions: paused",
    "Δεν αποθηκεύτηκαν οι ρυθμίσεις: {0}":
        "The settings were not saved: {0}",
    "Δεν άλλαξε η αυτόματη εκκίνηση: {0}":
        "Automatic start was not changed: {0}",
    "Δεν αποθηκεύτηκαν οι ρυθμίσεις:\n{0}":
        "The settings were not saved:\n{0}",
    "Συνεχίζω δίπλα στο ρολόι. Για κλείσιμο: δεξί κλικ στο εικονίδιο, Έξοδος.":
        "I continue next to the clock. To close me: right click on the icon, Exit.",
    "«Ο Άργος Πανόπτης αποτελεί μία από τις πιο εμβληματικές μορφές της αρχαίας ελληνικής μυθολογίας. Γνωστός ως ο γίγαντας με τα εκατό μάτια, ο Άργος προσωποποιεί την απόλυτη εγρήγορση, την αδιάκοπη επιτήρηση και την πανταχού παρούσα γνώση. Το προσωνύμιό του, Πανόπτης (αυτός που βλέπει τα πάντα), δεν είναι απλώς περιγραφικό· είναι ο πυρήνας της μυθικής του ταυτότητας.»":
        "“Argos Panoptis is one of the most iconic figures of ancient Greek mythology. Known as the giant with a hundred eyes, Argos stands for absolute alertness, constant watching and knowledge that is present everywhere. His surname, Panoptis (the one who sees everything), is not just a description; it is the heart of his mythical identity.”",
    "Το Veagle Argos Pro παρέχεται «ως έχει», δωρεάν και χωρίς καμία εγγύηση λειτουργίας, διαθεσιμότητας ή καταλληλότητας για συγκεκριμένο σκοπό. Ο δημιουργός δεν ευθύνεται για οποιαδήποτε ζημία, απώλεια δεδομένων ή εικόνας, ή για γεγονότα που δεν καταγράφηκαν.\n\nΕίναι εργαλείο προβολής και καταγραφής για προσωπική, οικιακή χρήση. Δεν αντικαθιστά επαγγελματικό σύστημα ασφαλείας ή συναγερμού.\n\nΟ χρήστης είναι αποκλειστικά υπεύθυνος για τη νόμιμη χρήση των καμερών και των εγγραφών, και για τον σεβασμό της ιδιωτικότητας τρίτων (ΓΚΠΔ / GDPR): όχι λήψη δημόσιων χώρων, γειτόνων ή προσώπων χωρίς ενημέρωση, και κατάλληλη ειδοποίηση όπου απαιτείται.\n\nΟι αυτόματες εγγραφές και οι ειδοποιήσεις δουλεύουν μόνο όσο τρέχει το πρόγραμμα και ο υπολογιστής είναι ανοιχτός. Η αυτόματη διαγραφή, αν την ενεργοποιήσεις, σβήνει οριστικά.\n\nΔεν στέλνονται δεδομένα στο διαδίκτυο. Οι ρυθμίσεις και οι κωδικοί των καμερών αποθηκεύονται μόνο τοπικά, στο αρχείο argos_pro_config.json δίπλα στο πρόγραμμα, σε απλό κείμενο: φύλαξε το στικάκι.\n\nΟι ρυθμίσεις συσκευών Tapo γίνονται με την ανεπίσημη βιβλιοθήκη pytapo (άδεια MIT). Τα ONVIF, TP-Link, Tapo, Hikvision και Reolink είναι εμπορικά σήματα των κατόχων τους. Το κείμενο για τον Άργο Πανόπτη παρατίθεται με αναφορά στην πηγή του (mythoi.org).":
        "Veagle Argos Pro is provided “as is”, free of charge and with no guarantee of operation, availability or fitness for a particular purpose. Its creator is not responsible for any damage, loss of data or picture, or for events that were not recorded.\n\nIt is a viewing and recording tool for personal, home use. It does not replace a professional security or alarm system.\n\nThe user alone is responsible for the lawful use of the cameras and the recordings, and for respecting the privacy of others (GDPR): no recording of public places, neighbours or people without informing them, and a suitable notice where required.\n\nAutomatic recordings and notifications work only while the program is running and the computer is on. Automatic deletion, if you turn it on, deletes for ever.\n\nNo data is sent to the internet. The settings and the camera passwords are stored only locally, in the file argos_pro_config.json next to the program, as plain text: keep the USB stick safe.\n\nThe settings of Tapo devices use the unofficial library pytapo (MIT licence). ONVIF, TP-Link, Tapo, Hikvision and Reolink are trademarks of their owners. The text about Argos Panoptis is given with a reference to its source (mythoi.org).",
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
    "Φορητό πρόγραμμα προβολής και καταγραφής καμερών ONVIF / RTSP για το σπίτι. Χωρίς εγκατάσταση, χωρίς cloud: όλα μένουν στο τοπικό δίκτυο.":
        "Portable program for viewing and recording ONVIF / RTSP cameras at home. No installation, no cloud: everything stays on your local network.",
    "κλικ   επιλογή κάμερας + ήχος (ξανά κλικ: αποεπιλογή)\nδιπλό κλικ   μεγέθυνση σε 1×1 και πίσω\nδεξί κλικ   μενού κάμερας: κίνηση, περιοχές, θέσεις, ρυθμίσεις συσκευής\nροδέλα   ζουμ · σύρσιμο   μετακίνηση εικόνας · δεξί κλικ με ζουμ   επαναφορά\nσύρσιμο χωρίς ζουμ   αλλαγή σειράς καμερών\nAUTO / HD / SD και ΚΙΝ   ποιότητα και ευαισθησία κίνησης ανά κάμερα\nβελάκια στο πλαίσιο   περιστροφή κάμερας (PTZ)\nΤα πλήκτρα φαίνονται και αλλάζουν στις Ρυθμίσεις → Πλήκτρα.":
        "click   select a camera + sound (click again: unselect)\ndouble click   enlarge to 1×1 and back\nright click   camera menu: motion, areas, positions, device settings\nwheel   zoom · drag   move the picture · right click while zoomed   reset\ndrag without zoom   change the order of the cameras\nAUTO / HD / SD and MOT   quality and motion sensitivity per camera\narrows in the frame   turn the camera (PTZ)\nThe keys are shown and changed in Settings → Keys.",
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
    "Ομάδα":
        "Group",
    "🔍  Αναζήτηση στο δίκτυο":
        "🔍  Search the network",
    "＋  Προσθήκη χειροκίνητα":
        "＋  Add by hand",
    "⇩  Από το Veagle Argos":
        "⇩  From Veagle Argos",
    "✎  Επιλογές":
        "✎  Options",
    "🎛  Ρυθμίσεις συσκευής":
        "🎛  Device settings",
    "▦  Περιοχές κίνησης":
        "▦  Motion areas",
    "▲  Πάνω":
        "▲  Up",
    "▼  Κάτω":
        "▼  Down",
    "✕  Διαγραφή":
        "✕  Delete",
    "Ρυθμίσεις: {0}":
        "Settings: {0}",
    "ΚΙΝ ":
        "MOT ",
    " (κρυφή)":
        " (hidden)",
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
    "Σύνδεση":
        "Connection",
    "Κίνηση, εγγραφή, ομάδα":
        "Motion, recording, group",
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
    "Άκυρο":
        "Cancel",
    "Χαμηλή (ΚΙΝ 1)":
        "Low (MOT 1)",
    "Μεσαία (ΚΙΝ 2)":
        "Medium (MOT 2)",
    "Υψηλή (ΚΙΝ 3)":
        "High (MOT 3)",
    "Ποιος ανιχνεύει":
        "Who detects",
    "Το πρόγραμμα, από την εικόνα":
        "The program, from the picture",
    "Η ίδια η κάμερα (ONVIF)":
        "The camera itself (ONVIF)",
    "Και τα δύο":
        "Both",
    "Η κάμερα ξεχωρίζει συνήθως καλύτερα άνθρωπο ή όχημα, αλλά πρέπει να έχει ενεργή τη δική της ανίχνευση. Μέχρι να στείλει το πρώτο της σήμα, ελέγχεται και η εικόνα.":
        "The camera usually tells a person or a vehicle apart better, but its own detection must be turned on. Until it sends its first signal, the picture is checked too.",
    "Όπως οι γενικές ρυθμίσεις":
        "Same as the general settings",
    "π.χ. Αυλή. Με ομάδες εμφανίζεται επιλογή στη γραμμή εργαλείων.":
        "e.g. Yard. With groups, a choice appears in the toolbar.",
    "Κρυφή από το πλέγμα (συνεχίζει να ελέγχεται και να γράφει)":
        "Hidden from the grid (it is still checked and recorded)",
    "Μάρκα για ρυθμίσεις":
        "Brand, for the settings",
    "Κανάλι (Hikvision)":
        "Channel (Hikvision)",
    "1 για απλή κάμερα. Σε καταγραφικό, ο αριθμός της κάμερας.":
        "1 for a single camera. On a recorder, the number of the camera.",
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
    "Η ροή δεν έχει εικόνα":
        "The stream has no picture",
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
    "Κενό":
        "Space",
    "📹 Κάμερες…":
        "📹 Cameras…",
    "Με τα τωρινά όρια θα σβηστούν {0} αρχεία.":
        "With the current limits {0} files will be deleted.",
    "Με τα τωρινά όρια δεν σβήνεται τίποτα αυτή τη στιγμή.":
        "With the current limits nothing is deleted right now.",
    "Αυτόματη διαγραφή":
        "Automatic deletion",
    "Οι παλιές αυτόματες εγγραφές θα σβήνονται ΟΡΙΣΤΙΚΑ, χωρίς κάδο ανακύκλωσης.\n\n{0}\nΌσα έγραψες με το χέρι ή κλείδωσες δεν πειράζονται.\n\nΝα ενεργοποιηθεί;":
        "Old automatic recordings will be deleted FOR EVER, without the recycle bin.\n\n{0}\nThose you recorded by hand or locked are not touched.\n\nTurn it on?",
    "Ισχύει από το επόμενο άνοιγμα του προγράμματος":
        "It takes effect the next time you open the program",
    "Αρχείο ρυθμίσεων: {0}":
        "Settings file: {0}",
    "Ήχος WAV":
        "WAV sound",
    "Πάτα πλήκτρο…":
        "Press a key…",
    "Δοκιμή ειδοποίησης":
        "Test of the notification",
    "Έτσι θα φαίνεται η ειδοποίηση κίνησης.":
        "This is how the motion notification will look.",
    "Τα Windows δεν δέχτηκαν την ειδοποίηση.":
        "Windows did not accept the notification.",
    "argos-pro-ρυθμίσεις.json":
        "argos-pro-settings.json",
    "Δεν αποθηκεύτηκε: {0}":
        "Not saved: {0}",
    "Δεν διαβάστηκε: {0}":
        "Could not be read: {0}",
    "Να επανέλθουν όλες οι ρυθμίσεις στις αρχικές;\nΟι κάμερες και οι εγγραφές μένουν.":
        "Bring all settings back to the original ones?\nThe cameras and the recordings stay.",
    "Περιοχές κίνησης — {0}":
        "Motion areas: {0}",
    "Σύρε το ποντίκι πάνω σε ό,τι δεν θέλεις να ελέγχεται, π.χ. δρόμο ή δέντρα. Δεξί κουμπί: σβήσιμο.":
        "Drag the mouse over what you do not want to be checked, e.g. a road or trees. Right button: erase.",
    "Καθάρισε όλα":
        "Clear all",
    "Αλλαγή τώρα: {0:.1f}%   ·   όριο κίνησης: {1:.1f}%   (με τις αποθηκευμένες περιοχές)":
        "Change now: {0:.1f}%   ·   motion limit: {1:.1f}%   (with the saved areas)",
    "Η ανίχνευση κίνησης είναι κλειστή σε αυτή την κάμερα· άνοιξέ την για ζωντανό μετρητή.":
        "Motion detection is off for this camera; turn it on to see a live meter.",
    "Ρυθμίσεις συσκευής — {0}":
        "Device settings: {0}",
    "Σύνδεση με την κάμερα…":
        "Connecting to the camera…",
    "↻  Ανανέωση":
        "↻  Refresh",
    "Διαβάζω τις ρυθμίσεις από την κάμερα…":
        "Reading the settings from the camera…",
    "Δεν διαβάστηκαν: {0}":
        "Could not be read: {0}",
    "Σύνδεση μέσω {0}. Κάθε αλλαγή στέλνεται αμέσως στην κάμερα.":
        "Connected through {0}. Every change is sent to the camera at once.",
    "Η κάμερα δεν έδωσε καμία ρύθμιση.":
        "The camera gave no settings.",
    "Αποστολή: {0}…":
        "Sending: {0}…",
    "✓ {0}: η κάμερα το δέχτηκε":
        "✓ {0}: the camera accepted it",
    "η κάμερα δεν το δέχτηκε":
        "the camera did not accept it",
    "Αποθηκευμένες θέσεις":
        "Saved positions",
    "＋  Αποθήκευση της τωρινής θέσης":
        "＋  Save the current position",
    "Θέση":
        "Position",
    "Να διαγραφεί η θέση «{0}» από την κάμερα;":
        "Delete the position “{0}” from the camera?",
    "Νέα θέση":
        "New position",
    "Όνομα θέσης:":
        "Name of the position:",
    "Συνδεδεμένο":
        "Connected",
    "Η κάμερα δεν παραδίδει συμβάντα· ελέγχεται η εικόνα":
        "The camera does not deliver events; the picture is checked",
    "Σταμάτησε η εγγραφή: {0} — {1}":
        "The recording stopped: {0}: {1}",
    "Κίνηση: {0}":
        "Motion: {0}",
    " · πάτησε για άνοιγμα":
        " · press to open",
    "Χάθηκε η κάμερα {0}":
        "Camera lost: {0}",
    "Χάθηκε η κάμερα: {0}":
        "Camera lost: {0}",
    "Δεν στέλνει εικόνα από ":
        "It has sent no picture since ",
    "Λίγος χώρος στον δίσκο ({0:.1f} GB): σταμάτησαν οι αυτόματες εγγραφές":
        "Little space on the disk ({0:.1f} GB): automatic recordings stopped",
    "Λίγος χώρος στον δίσκο ({0:.1f} GB). Σταμάτησαν οι αυτόματες εγγραφές.":
        "Little space on the disk ({0:.1f} GB). Automatic recordings stopped.",
    "Καθαρισμός: σβήστηκαν {0} παλιά αυτόματα αρχεία":
        "Clean-up: {0} old automatic files were deleted",
    "Άνοιγμα":
        "Open",
    "Παύση / συνέχεια κίνησης":
        "Pause / continue motion",
    "Έξοδος":
        "Exit",
    "Μόνο σε Windows":
        "Only on Windows",
    "Δεν βρέθηκε σύστημα ήχου":
        "No sound system was found",
    "Δεν άνοιξε η κάρτα ήχου: {0}":
        "The sound card did not open: {0}",
    "{0} — νέα προσπάθεια σε λίγο":
        "{0}, trying again soon",
    " · ήχος":
        " · sound",
    "Χάθηκε το σήμα — επανασύνδεση…":
        "Signal lost, reconnecting…",
    "Συνεχής":
        "Continuous",
    "Με το χέρι":
        "By hand",
    "Φωτό κίνησης":
        "Motion photo",
    "Άλλο":
        "Other",
    "Δεν ανοίγει το αρχείο (ίσως γράφεται ακόμη)":
        "The file does not open (it may still be recording)",
    "Ημερομηνία":
        "Date",
    "Διάρκεια":
        "Length",
    "Είδος":
        "Type",
    "🔒 Κλείδωμα":
        "🔒 Lock",
    "📁 Στον φάκελο":
        "📁 Show in folder",
    "✕ Διαγραφή":
        "✕ Delete",
    "Διάλεξε εγγραφή από τη λίστα":
        "Choose a recording from the list",
    "10 δευτερόλεπτα πίσω":
        "10 seconds back",
    "Αναπαραγωγή / παύση (κενό)":
        "Play / pause (space)",
    "10 δευτερόλεπτα μπροστά":
        "10 seconds forward",
    "Επόμενο καρέ":
        "Next frame",
    "Διάβασμα φακέλων…":
        "Reading folders…",
    "Όλα τα είδη":
        "All types",
    "Όλες οι ημέρες":
        "All days",
    "{0} αρχεία · {1:.2f} GB":
        "{0} files · {1:.2f} GB",
    "Δεν υπάρχουν εγγραφές εδώ":
        "There are no recordings here",
    "Κάποιο από αυτά γράφεται τώρα. Σταμάτησε πρώτα την εγγραφή.":
        "One of these is being recorded now. Stop the recording first.",
    "Να σβηστούν οριστικά {0} αρχεία;":
        "Delete {0} files for ever?",
    "\nΤα {0} είναι κλειδωμένα.":
        "\n{0} of them are locked.",
    "\n\nΔεν πάνε στον κάδο ανακύκλωσης.":
        "\n\nThey do not go to the recycle bin.",
    "{0} αρχεία δεν σβήστηκαν (ίσως είναι ανοιχτά αλλού).":
        "{0} files were not deleted (they may be open somewhere else).",
    "Δεν ανοίγει η φωτογραφία":
        "The photo does not open",
    "Αποθηκεύτηκε":
        "Saved",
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
    "Η κάμερα δεν έδωσε RTSP διεύθυνση":
        "The camera gave no RTSP address",
    "Δεν βρέθηκαν προφίλ βίντεο":
        "No video profiles were found",
    "Δεν βρέθηκε RTSP stream":
        "No RTSP stream was found",
    "Η κάμερα δεν το υποστηρίζει μέσω ONVIF":
        "The camera does not support it through ONVIF",
    "Δεν βρέθηκε πηγή εικόνας":
        "No picture source was found",
    "Η κάμερα δεν έδωσε συνδρομή συμβάντων":
        "The camera did not give an event subscription",
}

"use strict";
// Μετρήσεις, αναφορές, δίκτυο και powertools. Εδώ κάθε κείμενο έχει δίπλα του τα αγγλικά: L("ελληνικά", "english").
const pause = ms => new Promise(r => setTimeout(r, ms));
const FILES = t("Αρχεία"), PC = t("Ο υπολογιστής μου"), PICS = t("Φωτογραφίες"), NET = L("Internet και δίκτυο", "Internet and network"), TEXTS = L("Κείμενα και υπολογισμοί", "Text and calculations"), QUICKLY = t("Γρήγορες κινήσεις");
const READS = L("Μόνο διαβάζει. Δεν αλλάζει, δεν μετακινεί και δεν σβήνει τίποτα.", "It only reads. It doesn't change, move or delete anything.");
const NOTHING = L("Τίποτα.", "Nothing."), PICK = L("Διαλέγεις φάκελο.", "You pick a folder."), ONLINE = L("Σύνδεση στο internet.", "An internet connection.");
const deep = { id: "deep", type: "check", label: L("Και οι υποφάκελοι", "Subfolders too"), value: true };

// Κάθε κάρτα έχει οδηγίες και ή εργασία (task, fields) ή δική της σελίδα (page).
const EXTRAS = {
  cameras: { cat: PICS, icon: "photo", name: L("Μηχανές και φακοί", "Cameras and lenses"), desc: L("Με τι τραβάς πιο πολύ, σε ποια ώρα και ISO", "What you shoot with most, at what hour and ISO"),
    need: [L("Έναν φάκελο με τις αρχικές φωτογραφίες.", "A folder with the original photos.")],
    see: [PICK, L("Πίνακες με μηχανές, φακούς, εστιακή απόσταση, ISO και ώρες.", "Tables with cameras, lenses, focal length, ISO and hours.")],
    know: [READS, L("Βοηθά πριν αγοράσεις φακό: δείχνει ποιον χρησιμοποιείς στ' αλήθεια.", "Useful before buying a lens: it shows which one you really use."), L("RAW και JPG της ίδιας λήψης μετρούν μία φορά.", "RAW and JPG of the same shot count once.")],
    task: "cameras", fields: [{ id: "folder", type: "folder" }, deep], go: L("Μέτρησε", "Count") },
  "photo-map": { cat: PICS, icon: "pin", name: L("Φωτογραφίες σε χάρτη", "Photos on a map"), desc: L("Πού τραβήχτηκαν, χωρίς να ανέβουν πουθενά", "Where they were taken, without uploading them"),
    need: [L("Φωτογραφίες που γράφουν την τοποθεσία τους, συνήθως από κινητό.", "Photos that carry their location, usually from a phone.")],
    see: [PICK, L("Έναν χάρτη με κουκκίδες και μια λίστα με τους τόπους.", "A map with dots and a list of places.")],
    know: [READS, L("Ο χάρτης είναι μέσα στο πρόγραμμα. Μόνο αν πατήσεις «Άνοιξε» σε έναν τόπο, ανοίγει το OpenStreetMap και μαθαίνει αυτό το σημείο.", "The map is inside the program. Only if you press “Open” on a place, OpenStreetMap opens and learns that point."),
      L("Φωτογραφίες από Viber και social δεν γράφουν τοποθεσία.", "Photos from Viber and social media carry no location.")],
    task: "photo_map", fields: [{ id: "folder", type: "folder" }, deep], go: L("Φτιάξε τον χάρτη", "Make the map") },
  "search-text": { cat: FILES, icon: "search", name: L("Λέξη μέσα σε έγγραφα", "Search inside documents"), desc: L("Ψάχνει σε PDF, Word, Excel και PowerPoint μαζί", "Searches PDF, Word, Excel and PowerPoint together"),
    need: [L("Μια λέξη ή φράση που θυμάσαι.", "A word or phrase you remember."), L("Τον φάκελο όπου μπορεί να είναι το έγγραφο.", "The folder where the document might be.")],
    see: [L("Ποια έγγραφα την έχουν, πόσες φορές και σε ποια πρόταση.", "Which documents contain it, how many times and in what sentence."), L("Με το «Δείξε» ανοίγει το σημείο του στα Windows.", "“Show” opens its place in Windows.")],
    know: [READS, L("Δεν πειράζουν οι τόνοι και τα κεφαλαία.", "Accents and capitals don't matter."), L("Σε σκαναρισμένα PDF δεν μπορεί να διαβάσει, γιατί είναι εικόνες.", "It can't read scanned PDFs, because they are pictures.")],
    task: "search_text", fields: [{ id: "folder", type: "folder" }, { id: "words", type: "text", label: L("Τι ψάχνεις;", "What are you looking for?"), max: 200 }, deep], go: L("Ψάξε", "Search") },
  "old-files": { cat: FILES, icon: "clock", name: L("Τι δεν άνοιξες για χρόνια", "Files untouched for years"), desc: L("Μεγάλα αρχεία που μάλλον ξέχασες", "Big files you probably forgot"),
    need: [L("Έναν φάκελο ή ολόκληρο δίσκο.", "A folder or a whole drive.")], see: [PICK, L("Μια λίστα, από το μεγαλύτερο.", "A list, largest first.")],
    know: [READS, L("Τα Windows δεν σημειώνουν πάντα πότε ανοίγεις ένα αρχείο. Δες το πριν αποφασίσεις.", "Windows doesn't always record when you open a file. Look at it before you decide.")],
    task: "old_files", fields: [{ id: "folder", type: "folder" }, { id: "years", type: "number", label: L("Πόσα χρόνια;", "How many years?"), min: 1, max: 30, value: 2 }, { id: "mb", type: "number", label: L("Από πόσα MB και πάνω;", "From how many MB up?"), min: 0, max: 100000, value: 10 }], go: L("Ψάξε", "Search") },
  "long-paths": { cat: FILES, icon: "folders", name: L("Πολύ μεγάλα ονόματα", "Names that are too long"), desc: L("Αρχεία που δεν ανοίγουν ή δεν αντιγράφονται", "Files that won't open or copy"),
    need: [L("Τον φάκελο που δεν αντιγράφεται.", "The folder that won't copy.")], see: [PICK, L("Ποιες διαδρομές είναι πολύ μεγάλες.", "Which paths are too long.")],
    know: [READS, L("Μετρά όλη η διαδρομή, με τους φακέλους. Το όριο των παλιών προγραμμάτων είναι 259 χαρακτήρες.", "The whole path counts, folders included. Old programs stop at 259 characters.")],
    task: "long_paths", fields: [{ id: "folder", type: "folder" }, { id: "length", type: "number", label: L("Από πόσους χαρακτήρες;", "From how many characters?"), min: 50, max: 400, value: 240 }], go: L("Ψάξε", "Search") },

  locked: { cat: FILES, icon: "key", name: L("Γιατί δεν σβήνεται αυτό", "Why this won't delete"), desc: L("Βρίσκει ποιο πρόγραμμα κρατά ένα αρχείο ή φάκελο", "Finds which program holds a file or folder"),
    need: [L("Το αρχείο ή τον φάκελο που δεν σβήνεται, δεν μετακινείται ή δεν αλλάζει όνομα.", "The file or folder that won't delete, move or be renamed.")],
    see: [L("Σέρνεις εδώ το αρχείο, ή διαλέγεις τον φάκελο που το έχει.", "You drag the file here, or pick the folder it is in."), L("Ποιο πρόγραμμα το κρατά και τι να κάνεις, ή αν φταίει κάτι άλλο.", "Which program holds it and what to do, or whether something else is to blame.")],
    know: [READS, L("Δεν κλείνει προγράμματα και δεν ξεκλειδώνει με το ζόρι. Έτσι δεν χάνεται δουλειά που δεν αποθήκευσες.", "It doesn't close programs or force anything open. That way no unsaved work is lost."), L("Μερικά προγράμματα που τρέχουν ως διαχειριστής μπορεί να μη φαίνονται.", "Some programs that run as administrator may not show.")],
    task: "locked", fields: [{ id: "folder", type: "folder", item: true }], go: L("Βρες τι το κρατά", "Find what is holding it") },
  compare: { cat: FILES, icon: "twins", name: L("Σύγκριση δύο φακέλων", "Compare two folders"), desc: L("Τι λείπει και τι άλλαξε", "What is missing and what changed"),
    need: [L("Δύο φακέλους, π.χ. τον αρχικό και το αντίγραφό του.", "Two folders, for example the original and its copy.")],
    see: [L("Τρεις λίστες: μόνο στον πρώτο, μόνο στον δεύτερο, και όσα διαφέρουν.", "Three lists: only in the first, only in the second, and those that differ.")],
    know: [READS, L("Κρυφά αρχεία και άδειοι φάκελοι δεν μετρούν.", "Hidden files and empty folders don't count."), L("Αρχεία που είναι μόνο στο cloud δεν τα κατεβάζει.", "It doesn't download files that are only in the cloud.")],
    task: "compare", fields: [{ id: "a", type: "folder", label: L("Πρώτος φάκελος", "First folder") }, { id: "b", type: "folder", label: L("Δεύτερος φάκελος", "Second folder") }, { id: "exact", type: "check", label: L("Διάβασε και το περιεχόμενο όλων (πιο αργό, πιο σίγουρο)", "Read the contents of all of them too (slower, more certain)"), value: false }], go: L("Σύγκρινέ τους", "Compare them") },
  list: { cat: FILES, icon: "list", name: L("Λίστα αρχείων ενός φακέλου", "List a folder's files"), desc: L("Για Excel ή για εκτύπωση", "For Excel or for printing"),
    need: [L("Έναν φάκελο, π.χ. έναν εξωτερικό δίσκο με ταινίες.", "A folder, for example an external drive with films.")],
    see: [L("Όνομα, είδος, μέγεθος και ημερομηνία για κάθε αρχείο.", "Name, type, size and date of every file."), L("Κουμπιά για αποθήκευση και εκτύπωση.", "Buttons to save and print.")], know: [READS, L("Τα κρυφά αρχεία δεν μπαίνουν στη λίστα.", "Hidden files aren't listed.")],
    task: "listing", fields: [{ id: "folder", type: "folder" }, deep], go: L("Φτιάξε τη λίστα", "Make the list") },

  "before-format": { cat: PC, icon: "refresh", name: L("Πριν το format", "Before you reinstall"), desc: L("Κρατά προγράμματα, Wi-Fi και οδηγούς σε έναν φάκελο", "Keeps programs, Wi-Fi and drivers in one folder"),
    need: [L("Ένα στικάκι ή εξωτερικό δίσκο, όχι τον δίσκο των Windows.", "A USB stick or external drive, not the Windows drive."), L("Για τους οδηγούς: 1 έως 5 GB και την άδεια διαχειριστή.", "For the drivers: 1 to 5 GB and administrator permission.")],
    see: [L("Έναν νέο φάκελο με λίστα προγραμμάτων, δίκτυα Wi-Fi και οδηγίες για μετά.", "A new folder with a list of programs, Wi-Fi networks and instructions for afterwards."), L("Μια λίστα με όσα πρέπει να ελέγξεις εσύ.", "A list of what you need to check yourself.")],
    know: [L("Μόνο αντιγράφει. Δεν κάνει format και δεν σβήνει τίποτα.", "It only copies. It doesn't reinstall or delete anything."), L("Τα αρχεία σου δεν τα αντιγράφει. Γι' αυτά υπάρχει το «Αντίγραφο ασφαλείας».", "It doesn't copy your files. Use “Backup” for those.")],
    task: "before_format", fields: [{ id: "folder", type: "folder", ask: L("Πού να μπουν;", "Where should they go?") }, { id: "drivers", type: "check", label: L("Και τους οδηγούς. Θα ζητηθεί άδεια διαχειριστή.", "The drivers too. Administrator permission will be asked."), value: true },
      { id: "keys", type: "check", label: L("Και τους κωδικούς Wi-Fi. Όποιος ανοίξει τον φάκελο θα τους διαβάζει.", "The Wi-Fi passwords too. Anyone who opens the folder can read them."), value: false },
      { id: "winget", type: "check", label: L("Και αρχείο που ξαναβάζει προγράμματα μόνο του. Ρωτά τη Microsoft, θέλει internet.", "Also a file that reinstalls programs by itself. It asks Microsoft and needs internet."), value: false }], go: L("Μάζεψέ τα", "Collect them"), fixed: true },
  "no-write": { cat: PC, icon: "usb", name: L("Γιατί το στικάκι δεν δέχεται αρχεία", "Why the USB stick won't take files"), desc: L("Κλειδωμένο, γεμάτο ή χαλασμένο;", "Locked, full or broken?"),
    need: [L("Το στικάκι, η κάρτα ή ο δίσκος USB να είναι συνδεδεμένα.", "The USB stick, card or drive plugged in.")],
    see: [L("Τι φταίει και τι να κάνεις.", "What is wrong and what to do.")],
    know: [L("Γράφει ένα μικρό δοκιμαστικό αρχείο, που σβήνεται αμέσως. Τα δικά σου δεν αγγίζονται.", "It writes a small test file, which is removed at once. Your own files aren't touched."), L("Αν το στικάκι δεν φαίνεται καν στη λίστα, τα Windows δεν μπορούν να το διαβάσουν. Μην κάνεις format αν θέλεις τα αρχεία του.", "If the stick isn't even listed, Windows can't read it. Don't format it if you want its files.")],
    task: "no_write", fields: [{ id: "drive", type: "drive", stick: true }], go: L("Βρες τι φταίει", "Find what is wrong") },
  together: { cat: QUICKLY, icon: "play", name: L("Άνοιξέ τα όλα μαζί", "Open them all together"), desc: L("Προγράμματα, αρχεία και σελίδες με ένα κλικ", "Programs, files and pages in one click"),
    need: [L("Όσα ανοίγεις κάθε φορά που κάθεσαι στον υπολογιστή.", "What you open each time you sit at the computer.")],
    see: [L("Φτιάχνεις μια ομάδα, π.χ. «Δουλειά», και της βάζεις προγράμματα, αρχεία, φακέλους και σελίδες.", "You make a group, for example “Work”, and add programs, files, folders and pages."), L("Μετά ανοίγουν όλα με ένα κουμπί.", "Then they all open with one button.")],
    know: [L("Ανοίγουν μόνο όταν πατήσεις το κουμπί, ποτέ μόνα τους.", "They open only when you press the button, never by themselves."), L("Οι ομάδες μένουν στον υπολογιστή σου.", "The groups stay on your computer.")], page: () => togetherPage() },
  "disk-speed": { cat: PC, icon: "gauge", name: L("Ταχύτητα δίσκου", "Drive speed"), desc: L("Πόσο γρήγορα γράφει και διαβάζει", "How fast it writes and reads"),
    need: [L("2 GB ελεύθερα στον δίσκο.", "2 GB free on the drive."), L("Λιγότερο από μισό λεπτό.", "Less than half a minute.")], see: [L("Διαλέγεις δίσκο και βλέπεις τους αριθμούς με μια απλή εξήγηση.", "You pick a drive and see the numbers with a simple explanation.")],
    know: [L("Γράφει ένα δοκιμαστικό αρχείο έως 1 GB, που τα Windows σβήνουν μόλις τελειώσει.", "It writes a test file of up to 1 GB, which Windows deletes as soon as it ends."), L("Τα δικά σου αρχεία δεν αγγίζονται.", "Your own files aren't touched.")],
    task: "disk_speed", fields: [{ id: "drive", type: "drive" }], go: L("Μέτρησε", "Measure") },
  eject: { cat: PC, icon: "usb", name: L("Γιατί δεν βγαίνει το στικάκι", "Why the USB stick won't eject"), desc: L("Βρίσκει ποιο πρόγραμμα το κρατά", "Finds which program is holding it"),
    need: [L("Το στικάκι, η κάρτα ή ο δίσκος USB να είναι συνδεδεμένα.", "The USB stick, card or drive plugged in.")],
    see: [L("Ποια προγράμματα έχουν ανοιχτό κάτι από μέσα του, ποιο αρχείο και τι να κάνεις.", "Which programs have something open on it, which file, and what to do."), L("Αν τα Windows αρνήθηκαν να το βγάλουν, ποιο πρόγραμμα σημείωσαν.", "If Windows refused to remove it, which program it recorded.")],
    know: [READS, L("Δεν κλείνει προγράμματα και δεν βγάζει το στικάκι. Αυτά τα κάνεις εσύ.", "It doesn't close programs or remove the stick. You do that."), L("Μπορεί να μη βρει πάντα τον λόγο, π.χ. αν το κρατά κάτι δικό των Windows.", "It may not always find the reason, for example when Windows itself holds it.")],
    task: "holding", fields: [{ id: "drive", type: "drive", stick: true }], go: L("Βρες ποιος το κρατά", "Find what holds it") },
  "real-size": { cat: PC, icon: "shield", name: L("Ψεύτικο στικάκι;", "Fake USB stick?"), desc: L("Ελέγχει αν χωρά όσα γράφει η συσκευασία", "Checks that it holds what the package says"),
    need: [L("Ένα άδειο στικάκι, κάρτα ή δίσκο USB.", "An empty USB stick, card or drive."), L("Ώρα: ένα αργό στικάκι 64 GB θέλει πάνω από μία ώρα.", "Time: a slow 64 GB stick needs over an hour.")],
    see: [L("Το γεμίζει με δοκιμαστικά αρχεία, τα διαβάζει πίσω και τα σβήνει.", "It fills it with test files, reads them back and removes them.")],
    know: [L("Αν έχει μέσα αρχεία, δεν ξεκινά. Σε ψεύτικο στικάκι θα χαλούσαν.", "If it has files on it, it won't start. On a fake stick they would be ruined."), L("Μη βγάλεις το στικάκι όσο τρέχει.", "Don't unplug it while it runs."), L("Μόνο συσκευές USB και κάρτες. Ο δίσκος των Windows δεν φαίνεται καν στη λίστα.", "USB devices and cards only. The Windows drive isn't even listed.")],
    task: "real_size", fields: [{ id: "drive", type: "drive", stick: true }, { id: "sure", type: "check", label: L("Ναι, είναι άδειο και μπορεί να γεμίσει με δοκιμαστικά αρχεία", "Yes, it is empty and may be filled with test files"), value: false, must: true }], go: L("Ξεκίνα τον έλεγχο", "Start the check") },
  programs: { cat: PC, icon: "list", name: L("Λίστα προγραμμάτων", "List of programs"), desc: L("Για να θυμάσαι τι είχες, πριν από format", "To remember what you had, before a reinstall"),
    need: [NOTHING], see: [L("Όλα τα προγράμματα, με έκδοση και εταιρεία.", "Every program, with version and company."), L("Κουμπί για αποθήκευση σε αρχείο που ανοίγει στο Excel.", "A button to save a file that opens in Excel.")], know: [READS, L("Δεν περιέχει κωδικούς και άδειες.", "It has no passwords or licence keys.")],
    task: "programs", fields: [], go: L("Φτιάξε τη λίστα", "Make the list") },
  updates: { cat: PC, icon: "refresh", name: L("Ποια θέλουν ενημέρωση", "Which programs need updating"), desc: L("Δείχνει νεότερες εκδόσεις, δεν βάζει τίποτα", "Shows newer versions, installs nothing"),
    need: [ONLINE], see: [L("Κάθε πρόγραμμα με την έκδοση που έχεις και αυτή που υπάρχει.", "Each program with your version and the available one."), L("Την εντολή της Microsoft για να το ενημερώσεις εσύ, έτοιμη για αντιγραφή.", "Microsoft's command to update it yourself, ready to copy.")],
    know: [L("Ρωτά τον κατάλογο της Microsoft με το δικό της εργαλείο, το winget.", "It asks Microsoft's catalogue with Microsoft's own tool, winget."), L("Εδώ δεν εγκαθίσταται τίποτα.", "Nothing is installed here.")],
    task: "updates", fields: [], go: L("Έλεγξε", "Check") },
  drivers: { cat: PC, icon: "shield", name: L("Αντίγραφο οδηγών", "Back up the drivers"), desc: L("Για να μη μείνεις χωρίς δίκτυο μετά από format", "So you aren't left without network after a reinstall"),
    need: [L("Έναν εξωτερικό δίσκο ή στικάκι, με 1 έως 5 GB ελεύθερα.", "An external drive or stick, with 1 to 5 GB free."), L("Την άδεια διαχειριστή των Windows.", "Windows administrator permission.")],
    see: [L("Τα Windows ρωτούν αν το επιτρέπεις. Πάτα Ναι.", "Windows asks for permission. Press Yes."), L("Φτιάχνεται νέος φάκελος με όλους τους οδηγούς.", "A new folder is made with all the drivers.")],
    know: [L("Μόνο αντιγράφει, με το εργαλείο pnputil της Microsoft.", "It only copies, using Microsoft's pnputil tool."), L("Μόλις ξεκινήσει δεν σταματά στη μέση. Θέλει λίγα λεπτά.", "Once started it can't be stopped halfway. It takes a few minutes.")],
    task: "drivers", fields: [{ id: "folder", type: "folder", ask: L("Πού να μπει το αντίγραφο;", "Where should the copy go?") }], go: L("Αντίγραψέ τους", "Copy them"), fixed: true },
  heat: { cat: PC, icon: "sun", name: L("Θερμοκρασίες", "Temperatures"), desc: L("Κάρτα γραφικών, δίσκοι και μητρική", "Graphics card, drives and motherboard"),
    need: [NOTHING], see: [L("Ό,τι λένε τα ίδια τα εξαρτήματα, και αν είναι πολύ.", "What the parts themselves report, and whether it's too much.")],
    know: [READS, L("Ο επεξεργαστής λείπει: για τους πυρήνες του χρειάζεται ειδικός οδηγός, που δεν βάζω.", "The processor is missing: its cores need a special driver, which I don't install."), L("Σε μερικούς υπολογιστές δεν απαντά κανένα εξάρτημα.", "On some computers no part answers.")],
    task: "heat", fields: [], go: L("Μέτρησε", "Measure") },
  keys: { cat: PC, icon: "keyboard", name: L("Δοκιμή πληκτρολογίου, ήχου, κάμερας", "Test keyboard, sound, camera"), desc: L("Πριν από μια κλήση ή μια αγορά", "Before a call or a purchase"),
    need: [L("Για κάμερα και μικρόφωνο, την άδεια που ζητά ο browser.", "For camera and microphone, the permission the browser asks for.")],
    see: [L("Πατάς πλήκτρα και ανάβουν. Ακούς αριστερό και δεξί ηχείο. Βλέπεις την κάμερα και πόσο δυνατά σε ακούει το μικρόφωνο.", "You press keys and they light up. You hear the left and right speaker. You see the camera and how loud the microphone hears you.")],
    know: [L("Εικόνα και ήχος δεν αποθηκεύονται και δεν φεύγουν από τον υπολογιστή.", "Picture and sound aren't saved and don't leave the computer."), L("Κάμερα και μικρόφωνο κλείνουν μόλις φύγεις από τη σελίδα.", "Camera and microphone stop as soon as you leave the page.")], page: () => keysPage() },
  mouse: { cat: PC, icon: "mouse", name: L("Δοκιμή ποντικιού και χειριστηρίου", "Test mouse and game controller"), desc: L("Διπλά κλικ που δεν έκανες, μοχλός που ξεφεύγει", "Double clicks you didn't make, a stick that drifts"),
    need: [L("Για το χειριστήριο: σύνδεσέ το με καλώδιο ή Bluetooth και πάτα ένα κουμπί του.", "For the controller: connect it by cable or Bluetooth and press one of its buttons.")],
    see: [L("Ποια κουμπιά πιάνουν, αν γυρίζει η ροδέλα και αν ένα κλικ μετρά για δύο.", "Which buttons work, whether the wheel turns and whether one click counts as two."), L("Κάθε κουμπί και μοχλό του χειριστηρίου, και πόσο ξεφεύγει ο μοχλός όταν δεν τον αγγίζεις.", "Every button and stick of the controller, and how far a stick drifts when you don't touch it.")],
    know: [L("Κάνε αργά, μονά κλικ. Αν κάνεις γρήγορα διπλά, θα τα μετρήσει για ύποπτα.", "Click slowly, once at a time. Fast double clicks will be counted as suspicious."), L("Τίποτα δεν αποθηκεύεται.", "Nothing is saved.")], page: () => mousePage() },
  pixels: { cat: PC, icon: "grid", name: L("Καμένα pixel", "Dead pixels"), desc: L("Γεμίζει την οθόνη με ένα χρώμα", "Fills the screen with one colour"),
    need: [L("Ένα μαλακό πανί για να καθαρίσεις πρώτα την οθόνη.", "A soft cloth to clean the screen first.")], see: [L("Ολόκληρη οθόνη σε μαύρο, άσπρο, κόκκινο, πράσινο, μπλε. Ψάξε κουκκίδες που δεν αλλάζουν.", "Full screen in black, white, red, green, blue. Look for dots that don't change.")],
    know: [L("Κλικ ή κενό για το επόμενο χρώμα, Esc για έξοδο.", "Click or space for the next colour, Esc to leave."), L("Με δύο οθόνες, σύρε πρώτα τον browser σε αυτή που ελέγχεις.", "With two screens, drag the browser to the one you are checking.")], page: () => pixelsPage() },

  speed: { cat: NET, icon: "gauge", name: L("Ταχύτητα internet", "Internet speed"), desc: L("Με ιστορικό, για να δείξεις στον πάροχο", "With history, to show your provider"),
    need: [ONLINE, L("Μισό λεπτό, χωρίς άλλες λήψεις.", "Half a minute, with no other downloads.")], see: [L("Κατέβασμα, ανέβασμα και καθυστέρηση.", "Download, upload and delay."), L("Όλες τις μετρήσεις που έκανες, για να δεις αν αλλάζει.", "Every measurement you made, to see if it changes.")],
    know: [L("Μετρά με τους διακομιστές της Cloudflare, που βλέπουν τη διεύθυνση IP σου όπως κάθε site.", "It measures against Cloudflare's servers, which see your IP address like any site."), L("Κατεβάζει και ανεβάζει έως μερικά GB σε πολύ γρήγορη σύνδεση. Πρόσεξέ το σε κινητό δίκτυο.", "On a very fast line it moves up to a few GB. Mind this on mobile data."), L("Το ιστορικό μένει στον υπολογιστή σου.", "The history stays on your computer.")],
    task: "speed", fields: [], go: L("Μέτρησε", "Measure"), log: true },
  outages: { cat: NET, icon: "bell", name: L("Πότε κόβεται το internet", "When the internet drops"), desc: L("Σημειώνει κάθε διακοπή και πόσο κράτησε", "Records every drop and how long it lasted"),
    need: [L("Τον υπολογιστή ανοιχτό όσο παρακολουθείς.", "The computer on while you watch."), L("Όρεξη να το αφήσεις μέρες, αν θες να το δείξεις στον πάροχο.", "A few days, if you want to show your provider.")],
    see: [L("Ώρα, διάρκεια και αν έφταιγε ο πάροχος ή το δίκτυο του σπιτιού.", "Time, length and whether the provider or your home network was at fault.")],
    know: [L("Κάθε 5 δευτερόλεπτα δοκιμάζει αν απαντά η Cloudflare, η Google ή η Quad9. Δεν στέλνει τίποτα δικό σου.", "Every 5 seconds it checks that Cloudflare, Google or Quad9 answers. It sends nothing of yours."), L("Συνεχίζει κι αν κλείσεις τη σελίδα. Σταματά με την Έξοδο ή το κλείσιμο του υπολογιστή.", "It goes on if you close the page. It stops with Exit or when the computer shuts down.")], page: () => outagesPage() },
  sites: { cat: NET, icon: "globe", name: L("Είναι πάνω τα site μου;", "Are my sites up?"), desc: L("Και πότε λήγει το πιστοποιητικό τους", "And when their certificate expires"),
    need: [L("Τις διευθύνσεις τους.", "Their addresses."), ONLINE], see: [L("Ποια απαντούν, σε πόση ώρα και πόσες ημέρες ισχύει το πιστοποιητικό.", "Which answer, how fast and how many days the certificate has left.")],
    know: [L("Η λίστα μένει στον υπολογιστή σου για την επόμενη φορά.", "The list stays on your computer for next time."), L("Ελέγχει μόνο όταν το πατήσεις.", "It checks only when you press the button.")],
    task: "sites", fields: [{ id: "sites", type: "area", store: "sites", label: L("Ένα site σε κάθε γραμμή", "One site per line"), ph: "ferelis.gr" }], go: L("Έλεγξε", "Check") },
  dns: { cat: NET, icon: "gauge", name: L("Ποιος DNS είναι πιο γρήγορος", "Which DNS is fastest"), desc: L("Συγκρίνει τον δικό σου με πέντε γνωστούς", "Compares yours with five known ones"),
    need: [ONLINE], see: [L("Τον χρόνο του καθενός, από τον πιο γρήγορο.", "Each one's time, fastest first.")], know: [L("Δεν αλλάζει ρυθμίσεις.", "It doesn't change any setting."), L("Ρωτά για 10 γνωστά sites, όχι για όσα ανοίγεις εσύ.", "It asks about 10 well-known sites, not the ones you open.")],
    task: "dns", fields: [], go: L("Σύγκρινε", "Compare") },
  follow: { cat: NET, icon: "link", name: L("Πού πάει αυτό το link;", "Where does this link go?"), desc: L("Για μικρά links και ύποπτα μηνύματα", "For short links and suspicious messages"),
    need: [L("Το link, αντιγραμμένο χωρίς να το πατήσεις: δεξί κλικ, Αντιγραφή διεύθυνσης.", "The link, copied without opening it: right-click, Copy link address.")],
    see: [L("Κάθε στάση μέχρι την τελική σελίδα.", "Every stop until the final page.")], know: [L("Η σελίδα δεν ανοίγει στον browser σου.", "The page doesn't open in your browser."), L("Το site βλέπει ότι κάποιος άνοιξε το link και τη διεύθυνση IP σου.", "The site sees that someone opened the link, and your IP address."), L("Μην το κάνεις σε link που κάνει κάτι με ένα κλικ, π.χ. επιβεβαίωση ή διαγραφή.", "Don't use it on links that do something in one click, like confirm or unsubscribe.")],
    task: "follow", fields: [{ id: "url", type: "text", label: L("Το link", "The link"), ph: "https://", max: 2000 }], go: L("Δείξε μου", "Show me") },
  "dead-links": { cat: NET, icon: "link", name: L("Σπασμένα links σε σελίδα", "Broken links on a page"), desc: L("Ελέγχει κάθε link και εικόνα της", "Checks every link and image on it"),
    need: [L("Τη διεύθυνση της σελίδας.", "The page's address.")], see: [L("Όσα δεν ανοίγουν πια, και όσα δεν άφησαν να ελεγχθούν.", "Those that no longer open, and those that refused the check.")],
    know: [L("Ελέγχει μία σελίδα τη φορά, έως 400 διευθύνσεις.", "One page at a time, up to 400 addresses."), L("Μερικά site διώχνουν τα προγράμματα. Αυτά τα γράφει χωριστά, για να τα δεις εσύ.", "Some sites turn programs away. Those are listed apart, for you to look at.")],
    task: "dead_links", fields: [{ id: "url", type: "text", label: L("Η σελίδα", "The page"), ph: "ferelis.gr", max: 2000 }], go: L("Έλεγξε", "Check") },
  wake: { cat: NET, icon: "power", name: L("Άνοιξε άλλον υπολογιστή", "Wake another computer"), desc: L("Από μακριά, μέσα στο σπίτι", "From a distance, inside the home"),
    need: [L("Ο άλλος υπολογιστής να είναι με καλώδιο στο ίδιο δίκτυο.", "The other computer on cable in the same network."), L("Να έχει ανοιχτό το Wake on LAN στο BIOS και στην κάρτα δικτύου.", "Wake on LAN turned on in its BIOS and network card.")],
    see: [L("Τις συσκευές που βλέπει τώρα το δίκτυό σου. Όποια θέλεις, την κρατάς με όνομα.", "The devices your network sees now. Keep the ones you want, with a name.")],
    know: [L("Στέλνει ένα μικρό σήμα. Δεν μπορεί να ξέρει αν ο υπολογιστής άνοιξε.", "It sends a small signal. It can't know whether the computer woke up."), L("Για να φανεί στη λίστα, να είναι ανοιχτός την πρώτη φορά.", "To appear in the list it must be on the first time.")], page: () => wakePage() },
  phone: { cat: NET, icon: "phone", name: L("Από το κινητό στον υπολογιστή", "From phone to computer"), desc: L("Φωτογραφίες και αρχεία με το Wi-Fi, χωρίς καλώδιο", "Photos and files over Wi-Fi, no cable"),
    need: [L("Κινητό και υπολογιστή στο ίδιο Wi-Fi ή router.", "Phone and computer on the same Wi-Fi or router."), L("Τον φάκελο όπου θα μπουν.", "The folder to put them in.")],
    see: [L("Έναν κωδικό QR. Τον σκανάρεις με την κάμερα του κινητού και διαλέγεις αρχεία.", "A QR code. Scan it with the phone's camera and pick files."), L("Την πρώτη φορά τα Windows ίσως ρωτήσουν για το τείχος προστασίας. Επίτρεψέ το μόνο σε ιδιωτικό δίκτυο.", "The first time, Windows may ask about the firewall. Allow it on private networks only.")],
    know: [L("Τα αρχεία δεν περνούν από το internet.", "The files don't go through the internet."), L("Ανοίγει μόνο όσο βλέπεις αυτή τη σελίδα, μόνο για παραλαβή και με τυχαίο κωδικό.", "It is open only while you are on this page, only for receiving and with a random code."), L("Μην το κάνεις σε Wi-Fi ξενοδοχείου ή καφέ: η μεταφορά δεν είναι κρυπτογραφημένη.", "Don't use it on hotel or café Wi-Fi: the transfer isn't encrypted."), L("Αν υπάρχει ήδη αρχείο με το ίδιο όνομα, το νέο παίρνει αριθμό.", "If a file with the same name exists, the new one gets a number.")], page: () => phonePage() },
  wifi: { cat: NET, icon: "wifi", name: L("Καλύτερο κανάλι Wi-Fi", "Best Wi-Fi channel"), desc: L("Ποιο ενοχλούν λιγότερο οι γείτονες", "Which one the neighbours disturb least"),
    need: [L("Υπολογιστή με Wi-Fi ανοιχτό.", "A computer with Wi-Fi turned on.")], see: [L("Τα δίκτυα γύρω σου, το κανάλι τους και ποιο είναι πιο ήσυχο.", "The networks around you, their channel and which is quietest.")],
    know: [READS, L("Τα Windows 11 ζητούν άδεια τοποθεσίας για αυτό. Αν λείπει, θα σου πω πού είναι.", "Windows 11 wants location permission for this. If it's missing, I'll tell you where it is.")], task: "wifi", fields: [], go: L("Άκου", "Listen") },
  "wifi-qr": { cat: NET, icon: "qr", name: L("Wi-Fi με QR", "Wi-Fi by QR"), desc: L("Οι καλεσμένοι μπαίνουν χωρίς να γράφουν κωδικό", "Guests join without typing the password"),
    need: [L("Το όνομα και τον κωδικό του Wi-Fi σου.", "Your Wi-Fi name and password.")], see: [L("Έναν κωδικό QR, για εκτύπωση ή αποθήκευση.", "A QR code, to print or save.")],
    know: [L("Φτιάχνεται μέσα στον υπολογιστή. Ο κωδικός δεν στέλνεται και δεν αποθηκεύεται πουθενά.", "It's made on your computer. The password isn't sent or saved anywhere."), L("Όποιος φωτογραφίσει το QR, έχει τον κωδικό. Καλύτερα δώσε το δίκτυο καλεσμένων.", "Whoever photographs the QR has the password. Better use the guest network.")], page: () => wifiQrPage() },
  powertools: { cat: QUICKLY, icon: "gear", name: "Powertools", desc: L("Κρυφές σελίδες και εργαλεία διαχειριστή των Windows", "Hidden Windows pages and admin tools"),
    need: [NOTHING], see: [L("90 εργαλεία που έχουν ήδη τα Windows, με απλή εξήγηση.", "90 tools Windows already has, simply explained."), L("Για το καθένα: άνοιγμα, συντόμευση στην επιφάνεια και η εντολή του για αντιγραφή.", "For each: open it, put a shortcut on the desktop, or copy its command.")],
    know: [L("Το Veagle Core μόνο τα ανοίγει. Ό,τι αλλάξεις εκεί, το αλλάζεις στα Windows.", "Veagle Core only opens them. Whatever you change there, you change in Windows."), L("Όσα γράφουν «Διαχειριστής» μπορεί να ζητήσουν άδεια. Αν δεν ξέρεις τι κάνει μια ρύθμιση, άφησέ την.", "Those marked “Administrator” may ask for permission. If you don't know what a setting does, leave it."), L("Τις εντολές τις γράφεις και στο παράθυρο Windows + R.", "You can also type the commands in the Windows + R box.")], page: () => powerPage() }
};

/* ---------- Κοινά κομμάτια ---------- */
const copyText = async (text, where) => {
  try { await navigator.clipboard.writeText(text); } catch { throw new Error(L("Δεν έγινε αντιγραφή. Διάλεξέ το με το ποντίκι και πάτα Ctrl+C.", "Couldn't copy. Select it with the mouse and press Ctrl+C.")); }
  if (where) { const old = where.textContent; where.textContent = L("Αντιγράφηκε", "Copied"); setTimeout(() => { where.textContent = old; }, 1500); }
};
const copyBtn = (text, label, what) => { const b = btn(label || L("Αντιγραφή", "Copy"), () => copyText(typeof text === "function" ? text() : text, b), "small"); if (what) b.setAttribute("aria-label", `${b.textContent}: ${what}`); return b; };
function saveFile(name, parts, type) {
  const a = h("a", { download: name, href: URL.createObjectURL(new Blob(parts, { type })) });
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000);
}
function saveTable(name, table) {
  const sep = (1.1).toLocaleString().includes(",") ? ";" : ",";
  const cell = c => { c = String(c); if (/^[=+\-@\t]/.test(c) && isNaN(c)) c = "'" + c; return `"${c.replace(/"/g, '""')}"`; };  // για να μην τρέξει κάτι σαν τύπος στο Excel
  saveFile(`${name.replace(/[<>:"/\\|?*]/g, " ")} ${new Date().toISOString().slice(0, 10)}.csv`, ["\ufeff" + [table.heads, ...table.rows].map(r => r.map(cell).join(sep)).join("\r\n")], "text/csv");
}
function printTable(name, table) {  // ολόκληρη η λίστα, όχι μόνο όσα φαίνονται
  const sheet = h("section", { class: "paper" }, h("h1", {}, name), h("table", {}, h("thead", {}, h("tr", {}, table.heads.map(c => h("th", {}, c)))), h("tbody", {}, table.rows.map(r => h("tr", {}, r.map(c => h("td", {}, c)))))));
  document.body.append(sheet); document.body.classList.add("printing");
  addEventListener("afterprint", () => { sheet.remove(); document.body.classList.remove("printing"); }, { once: true });
  print();
}
function tableBox(x, table) {
  const extra = table.paths || table.links || table.copy, top = table.bar ? Math.max(...table.rows.map(r => Number(r[1]))) : 0;
  return h("section", {}, table.title && h("h2", {}, table.title), h("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": table.title || x.name }, h("table", {},
    h("thead", {}, h("tr", {}, table.heads.map(c => h("th", { scope: "col" }, c)), extra && h("th", { scope: "col" }, h("span", { class: "hide" }, L("Ενέργεια", "Action"))))),
    h("tbody", {}, table.rows.slice(0, table.show || undefined).map((r, i) => h("tr", {}, r.map((c, n) => h("td", { class: table.warn && table.warn.includes(i) && n === Math.min(1, r.length - 1) && "bad" }, c, table.bar && n === 1 && h("progress", { max: top, value: Number(c), "aria-hidden": "true" }))),
      extra && h("td", {}, h("div", { class: "row" }, table.paths && table.paths[i] && btn(t("Δείξε"), () => api("task_show", { path: table.paths[i] }), "small"),
        table.links && table.links[i] && h("a", { class: "btn small", href: table.links[i], target: "_blank", rel: "noopener noreferrer" }, L("Άνοιξε", "Open")), table.copy && table.copy[i] && copyBtn(table.copy[i], L("Αντιγραφή εντολής", "Copy command"), r[0])))))))),
    table.rows.length > 4 && h("div", { class: "row" }, btn(L("Αποθήκευση για Excel", "Save for Excel"), () => saveTable(table.title ? `${x.name} ${table.title}` : x.name, table), "small"), table.print && table.rows.length <= 5000 && btn(L("Εκτύπωση", "Print"), async () => printTable(x.name, table), "small")));
}
const homeRow = (...more) => h("div", { class: "row ends" }, h("a", { class: "btn", href: "#home" }, t("Αρχική")), h("div", { class: "row" }, more));
function qrPicture(matrix) {
  const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), path = document.createElementNS(ns, "path"), n = matrix.length + 8;
  svg.setAttribute("viewBox", `0 0 ${n} ${n}`); svg.setAttribute("class", "qr"); svg.setAttribute("role", "img"); svg.setAttribute("aria-label", L("Κωδικός QR", "QR code"));
  path.setAttribute("d", matrix.flatMap((r, y) => r.map((v, x) => v ? `M${x + 4} ${y + 4}h1v1h-1z` : "")).join("")); svg.append(path);
  return svg;
}

/* ---------- Γενική σελίδα εργασίας ---------- */
const kept = {};
async function extraPage(x) {
  if (x.page) return x.page();
  const me = ++view, v = kept[x.id] = kept[x.id] || Object.fromEntries(x.fields.map(f => [f.id, f.value]));
  let drives = null, log = null;
  const driver = x.fields.find(f => f.type === "drive"), stored = x.fields.find(f => f.store);
  if (driver) drives = (await api("drives")).drives.filter(d => !driver.stick || d.stick);
  if (stored && v[stored.id] === undefined) v[stored.id] = (await api("store", { name: stored.store })).items.join("\n");
  if (x.log) log = (await api("speed_log")).tables;
  if (me !== view) return;
  const field = f => {
    if (f.type === "folder") {
      const name = h("strong", {}, v[f.id] ? (f.item && v.name ? `${v[f.id]}\\${v.name}` : v[f.id]) : L("Δεν διάλεξες ακόμα", "Not chosen yet"));
      const set = (p, file) => { v[f.id] = p; if (f.item) v.name = file || ""; name.textContent = file ? `${p}\\${file}` : p; };
      return h("section", {}, f.label && h("h2", {}, f.label), h("div", { class: "box" }, icon("folder"), h("div", {}, name), btn(t("Διάλεξε φάκελο"), async () => { const r = await api("pick", { title: f.ask || t("Διάλεξε φάκελο"), from: v[f.id] }); if (r.folder) set(r.folder); }, v[f.id] ? "" : "red")),
        f.item ? dropZone(L("Ή σύρε εδώ το ίδιο το αρχείο ή τον φάκελο.", "Or drag the file or folder itself here."), async r => { if (r.files.length > 1) throw new Error(L("Σύρε ένα αρχείο τη φορά.", "Drag one file at a time.")); set(r.files.length ? r.folders[0] : oneFolder(r), r.files[0]); }) : dropZone(t("Ή σύρε εδώ έναν φάκελο."), async r => set(oneFolder(r))));
    }
    if (f.type === "drive") return drives.length ? h("fieldset", {}, h("legend", {}, L("Ποιον δίσκο;", "Which drive?")), drives.map(d => h("label", { class: "opt" }, h("input", { type: "radio", name: "drive", checked: v[f.id] === d.path, onchange: () => { v[f.id] = d.path; } }),
      h("span", {}, h("strong", {}, `${d.path.slice(0, 2)} ${d.name}`), h("span", {}, L(`${bytes(d.total)}, ελεύθερα ${bytes(d.free)}`, `${bytes(d.total)}, ${bytes(d.free)} free`)))))) : h("p", { class: "warn" }, L("Δεν βλέπω στικάκι ή κάρτα. Σύνδεσέ το και άνοιξε ξανά αυτή τη σελίδα.", "I see no stick or card. Plug it in and open this page again."));
    if (f.type === "check") return h("label", { class: f.must ? "warn" : "opt" }, h("input", { type: "checkbox", checked: v[f.id], onchange: e => { v[f.id] = e.target.checked; } }), h("span", {}, h("strong", {}, f.label)));
    if (f.type === "area") return h("label", { class: "num" }, f.label, h("textarea", { rows: "6", spellcheck: "false", placeholder: f.ph, value: v[f.id] || "", oninput: e => { v[f.id] = e.target.value; } }));
    return h("label", { class: "num" }, f.type === "number" ? t`${f.label} (από ${f.min} έως ${f.max})` : f.label, h("input", { type: f.type, min: f.min, max: f.max && f.type === "number" ? String(f.max) : null, maxlength: f.type === "text" ? String(f.max) : null, autocomplete: "off", spellcheck: "false", placeholder: f.ph, value: v[f.id] ?? "", oninput: e => { v[f.id] = e.target.value; } }));
  };
  const start = async () => {
    if (x.fields.some(f => f.type === "folder" && !v[f.id])) throw new Error(t("Διάλεξε πρώτα φάκελο"));
    if (x.fields.some(f => f.must && !v[f.id])) throw new Error(L("Διάβασε και τσέκαρε πρώτα το κουτάκι", "Read and tick the box first"));
    await api("task_start", { id: x.task, args: v });
    taskWait(x).catch(e => alertBox(e.message));
  };
  const form = h("form", { class: "form", onsubmit: e => { e.preventDefault(); const go = form.querySelector(".btn.go"); if (go) go.click(); } }, x.fields.map(field), homeRow(drives && !drives.length ? null : h("button", { class: "btn red go", type: "button", onclick: act(start) }, x.go)), h("button", { class: "hide", type: "submit", tabindex: "-1", "aria-hidden": "true" }));
  show(true, x.name, h("div", { class: "top" }, extraHead(x)), form, log && log.map(table => tableBox(x, table)), log && log.length ? h("div", { class: "row" }, btn(L("Σβήσε το ιστορικό", "Clear the history"), async () => { if (confirm(L("Να σβηστούν όλες οι μετρήσεις;", "Delete all measurements?"))) { await api("speed_log", { clear: true }); await extraPage(x); } }, "small")) : null);
}
const extraHead = x => heading(x.name, x.desc + ".");
async function taskWait(x) {
  const me = ++view, bar = h("progress", { "aria-label": t("Πρόοδος") }), text = h("strong");
  show(true, x.name, heading(x.name, x.fixed ? L("Μη βγάλεις τον δίσκο και μην κλείσεις τον υπολογιστή.", "Don't unplug the drive or turn off the computer.") : L("Αν φύγεις από τη σελίδα, σταματά.", "If you leave the page, it stops.")), h("div", {}, h("div", { class: "count" }, text), bar),
    x.fixed ? null : h("div", { class: "row" }, btn(t("Ακύρωση"), async () => { await api("task_cancel"); await extraPage(x); })));
  for (;;) {
    const s = await api("task");
    if (me !== view) { if (!s.finished && s.kind === x.task) await api("task_cancel"); return; }
    if (s.finished) {
      if (s.cancelled) return extraPage(x);
      if (s.error) { await extraPage(x); return alertBox(s.error); }
      return taskDone(x, s.result);
    }
    text.textContent = s.text || L("Ξεκινάω…", "Starting…");
    if (s.total) { bar.max = s.total; bar.value = s.done; } else bar.removeAttribute("value");
    await pause(350);
  }
}
function taskDone(x, r) {
  view++;
  show(!(r.map || r.tables.some(b => b.heads.length > 3)), x.name, heading(x.name), facts(r.facts), r.notes.map(n => h("p", { class: "lead" }, n)), r.map && r.map.length ? mapBox(r.map) : null, r.tables.map(table => table.rows.length ? tableBox(x, table) : null),
    homeRow(btn(L("Ξανά", "Again"), () => extraPage(x), "red")));
}

/* ---------- Χάρτης ---------- */
function mapBox(points) {
  const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), land = document.createElementNS(ns, "path"), dots = document.createElementNS(ns, "g");
  const label = h("p", { class: "lead", role: "status" }, L("Άγγιξε μια κουκκίδα για να δεις τον τόπο.", "Point at a dot to see the place.")), most = Math.max(...points.map(p => p[2]));
  const Y = lat => -lat * 1.25;  // ώστε στα δικά μας πλάτη να μη φαίνεται πατημένος
  let box;
  const draw = () => {
    svg.setAttribute("viewBox", box.join(" "));
    dots.replaceChildren(...points.map(([lat, lon, n, name]) => {
      const c = document.createElementNS(ns, "circle"), title = document.createElementNS(ns, "title"), text = `${name}: ${n}`;
      c.setAttribute("cx", lon); c.setAttribute("cy", Y(lat)); c.setAttribute("r", box[2] * (0.005 + 0.011 * Math.sqrt(n / most))); title.textContent = text; c.append(title);
      for (const on of ["pointerenter", "click"]) c.addEventListener(on, () => { label.textContent = text; });
      return c;
    }));
  };
  const fit = () => {
    const xs = points.map(p => p[1]), ys = points.map(p => Y(p[0])), w = Math.max(2, (Math.max(...xs) - Math.min(...xs)) * 1.3, (Math.max(...ys) - Math.min(...ys)) * 1.3 * 1.8);
    box = [(Math.max(...xs) + Math.min(...xs)) / 2 - w / 2, (Math.max(...ys) + Math.min(...ys)) / 2 - w / 3.6, w, w / 1.8];
  };
  const zoom = (k, cx = 0.5, cy = 0.5) => { const w = Math.min(360, Math.max(0.3, box[2] * k)), hh = w / 1.8; box = [box[0] + (box[2] - w) * cx, box[1] + (box[3] - hh) * cy, w, hh]; draw(); };
  svg.setAttribute("class", "map"); svg.setAttribute("role", "img"); svg.setAttribute("aria-label", L("Χάρτης με τους τόπους. Οι ίδιοι τόποι είναι και στη λίστα από κάτω.", "Map of the places. The same places are in the list below."));
  svg.append(land, dots); fit(); draw();
  let drag = null;
  svg.addEventListener("pointerdown", e => { drag = [e.clientX, e.clientY, ...box]; if (e.target === svg || e.target === land) svg.setPointerCapture(e.pointerId); });
  svg.addEventListener("pointermove", e => { if (!drag || !e.buttons) return; const k = box[2] / svg.clientWidth; box = [drag[2] - (e.clientX - drag[0]) * k, drag[3] - (e.clientY - drag[1]) * k, box[2], box[3]]; svg.setAttribute("viewBox", box.join(" ")); });
  svg.addEventListener("pointerup", () => { drag = null; });
  fetch("map/outline.json").then(r => r.json()).then(all => {
    land.setAttribute("d", all.filter(o => o.layer === "world" || o.layer === "gr").map(o => "M" + o.pts.split(";").map(p => { const [lon, lat] = p.split(","); return lon + " " + Y(Number(lat)); }).join("L")).join(""));
  }).catch(() => { label.textContent = L("Ο χάρτης δεν φορτώθηκε. Δες τη λίστα από κάτω.", "The map didn't load. See the list below."); });
  return h("section", {}, svg, label, h("div", { class: "row" }, btn(L("Πιο κοντά", "Closer"), () => zoom(0.6), "small"), btn(L("Πιο μακριά", "Farther"), () => zoom(1.6), "small"), btn(L("Όλοι οι τόποι", "All places"), () => { fit(); draw(); }, "small")),
    h("p", { class: "path" }, L("Ονόματα τόπων: GeoNames, άδεια CC BY 4.0.", "Place names: GeoNames, CC BY 4.0 licence.")));
}

/* ---------- Διακοπές internet ---------- */
async function outagesPage() {
  const x = EXTRAS.outages, me = ++view, head = h("strong"), sub = h("span", { class: "path" }), row = h("div", { class: "row" }), body = h("div", { class: "form" });
  let shown = "";
  const set = data => async () => draw(await api("outages", data));
  const draw = s => {
    const key = JSON.stringify(s); if (key === shown || me !== view) return; shown = key;
    head.textContent = !s.on ? L("Δεν παρακολουθώ τώρα", "Not watching now") : s.down ? L("Αυτή τη στιγμή δεν υπάρχει internet", "No internet right now") : L("Παρακολουθώ. Το internet δουλεύει.", "Watching. The internet works.");
    sub.textContent = s.on ? L("Μπορείς να κλείσεις τη σελίδα. Το εικονίδιο μένει δίπλα στο ρολόι.", "You can close the page. The icon stays next to the clock.") : L("Ό,τι σημείωσα ως τώρα είναι από κάτω.", "What I recorded so far is below.");
    row.replaceChildren(btn(s.on ? L("Σταμάτα", "Stop") : t("Ξεκίνα"), set({ on: !s.on }), "red"));
    const at = body.querySelector(".scroll"), top = at ? at.scrollTop : 0;
    body.replaceChildren(facts(s.facts), ...s.tables.map(table => tableBox(x, table)), ...(s.tables.length && !s.on ? [h("div", { class: "row" }, btn(L("Σβήσε το ιστορικό", "Clear the history"), async () => { if (confirm(L("Να σβηστούν όλες οι διακοπές που σημείωσα;", "Delete every recorded drop?"))) await set({ clear: true })(); }, "small"))] : []));
    if (top) body.querySelector(".scroll").scrollTop = top;
  };
  const first = await api("outages"); if (me !== view) return;
  draw(first);
  show(false, x.name, extraHead(x), h("div", { class: "box" }, icon("bell"), h("div", { role: "status" }, head, sub), row), body, homeRow());
  while (me === view && !closed) { await pause(3000); if (me === view && !closed) draw(await api("outages")); }
}

/* ---------- Άνοιγμα άλλου υπολογιστή ---------- */
async function wakePage() {
  const x = EXTRAS.wake, me = ++view, { devices } = await api("devices"); if (me !== view) return;
  const name = h("input", { type: "text", maxlength: "60", autocomplete: "off" }), mac = h("input", { type: "text", maxlength: "17", autocomplete: "off", placeholder: "3C-7C-3F-12-AB-90" }), mine = devices.filter(d => d.name).map(d => ({ name: d.name, mac: d.mac })), status = h("p", { class: "lead", role: "status" });
  const save = async list => { await api("store", { name: "devices", items: list }); await wakePage(); };
  show(true, x.name, extraHead(x),
    h("section", {}, h("h2", {}, L("Οι υπολογιστές μου", "My computers")), mine.length ? devices.filter(d => d.name).map(d => h("div", { class: "box" }, icon("power"), h("div", {}, h("strong", {}, d.name), h("span", { class: "path" }, d.mac + (d.ip ? L(", φαίνεται στο δίκτυο", ", seen on the network") : ""))),
      h("div", { class: "row" }, btn(L("Άνοιξέ τον", "Wake it"), async () => { await api("wake", { mac: d.mac }); status.textContent = L(`Έστειλα το σήμα στο «${d.name}». Θέλει έως ένα λεπτό για να ανοίξει.`, `Signal sent to “${d.name}”. It may take up to a minute to start.`); }, "red"), btn(t("Βγάλε"), () => save(mine.filter(m => m.mac !== d.mac)))))) : h("p", { class: "lead" }, L("Δεν έχεις κρατήσει κανέναν ακόμα.", "You haven't kept any yet.")), status),
    h("section", {}, h("h2", {}, L("Πρόσθεσε έναν", "Add one")), h("label", { class: "num" }, L("Όνομα, όπως θέλεις", "Name, as you like"), name), h("label", { class: "num" }, L("Διεύθυνση MAC", "MAC address"), mac),
      h("div", { class: "row" }, btn(t("Αποθήκευση"), () => save([...mine.filter(m => m.mac !== mac.value.trim().toUpperCase()), { name: name.value, mac: mac.value }]), "red"))),
    h("section", {}, h("h2", {}, L("Τι βλέπει τώρα το δίκτυο", "What the network sees now")), h("p", { class: "lead" }, L("Πάτα μία για να μπει η διεύθυνσή της πιο πάνω. Για να βρεις ποια είναι, δες τη διεύθυνση IP στον άλλον υπολογιστή.", "Press one to copy its address above. To tell which is which, check the IP address on the other computer.")),
      h("div", { class: "row" }, devices.filter(d => !d.name).map(d => btn(`${d.ip} · ${d.mac}`, async () => { mac.value = d.mac; name.focus(); }, "small")))), homeRow());
}

/* ---------- Κινητό ---------- */
async function phonePage() {
  const x = EXTRAS.phone, me = ++view, code = h("div", { class: "form" }), list = h("div"), button = h("div", { class: "row" });
  let url = null, count = -1;
  const start = async folder => draw(await api("phone", { folder }));
  const draw = s => {
    if (me !== view) return;
    if (s.url !== url || count < 0) {
      url = s.url;
      code.replaceChildren(...(s.on ? [h("div", { class: "box" }, qrPicture(s.qr), h("div", {}, h("strong", {}, L("Σκάναρε με την κάμερα του κινητού", "Scan with the phone's camera")), h("span", { class: "path" }, L("Ή γράψε στον browser του: ", "Or type in its browser: ") + s.url), h("span", { class: "path" }, L("Μπαίνουν στον φάκελο: ", "They go into: ") + s.folder),
        h("span", { class: "path" }, L("Δεν ανοίγει; Έλεγξε ότι το κινητό είναι στο ίδιο Wi-Fi, όχι σε δεδομένα ή δίκτυο καλεσμένων, και ότι τα Windows επιτρέπουν το Veagle Core σε ιδιωτικό δίκτυο.", "Doesn't open? Check the phone is on the same Wi-Fi, not on mobile data or a guest network, and that Windows allows Veagle Core on private networks.")))), ]
        : [h("div", { class: "box" }, icon("folder"), h("div", {}, h("strong", {}, count < 0 ? L("Πού να μπουν τα αρχεία;", "Where should the files go?") : L("Έκλεισε", "Closed"))), btn(t("Διάλεξε φάκελο"), async () => { const r = await api("pick", { title: L("Πού να μπουν τα αρχεία;", "Where should the files go?") }); if (r.folder) await start(r.folder); }, "red")), dropZone(t("Ή σύρε εδώ έναν φάκελο."), r => start(oneFolder(r)))]));
      button.replaceChildren(...(s.on ? [btn(L("Κλείσ' το", "Close it"), async () => draw(await api("phone", { stop: true })), "red")] : []));
    }
    if (s.files.length !== count) { count = s.files.length; list.replaceChildren(...(count ? [h("h2", {}, L(`Έφτασαν ${count}`, `${count} arrived`)), h("ul", { class: "files" }, [...s.files].reverse().map(f => h("li", {}, h("span", {}, f.name), h("span", { class: "path" }, bytes(f.size)))))] : [])); }
  };
  const first = await api("phone"); if (me !== view) return;
  draw(first);
  show(true, x.name, extraHead(x), code, h("div", { role: "status" }, list), homeRow(button));
  while (me === view && !closed) { await pause(1200); if (me === view && !closed) draw(await api("phone")); }
  if (!closed) await api("phone", { stop: true });
}

/* ---------- Wi-Fi με QR ---------- */
function wifiQrPage() {
  const x = EXTRAS["wifi-qr"], v = { kind: "WPA" }; view++;
  const out = h("div", { class: "form" }), name = h("input", { type: "text", maxlength: "32", autocomplete: "off", spellcheck: "false" }), pass = h("input", { type: "text", maxlength: "63", autocomplete: "off", spellcheck: "false" }), hidden = h("input", { type: "checkbox" });
  const safe = s => s.replace(/([\\;,:"])/g, "\\$1");
  const make = async () => {
    if (!name.value || v.kind === "WPA" && pass.value.length < 8) throw new Error(L("Γράψε το όνομα και τον κωδικό, τουλάχιστον 8 χαρακτήρες", "Type the name and the password, at least 8 characters"));
    const r = await api("qr", { text: `WIFI:T:${v.kind};S:${safe(name.value)};${v.kind === "WPA" ? `P:${safe(pass.value)};` : ""}${hidden.checked ? "H:true;" : ""};` }), svg = qrPicture(r.qr), shown = name.value;
    out.replaceChildren(h("div", { class: "card-print" }, svg, h("strong", {}, shown), h("span", {}, L("Σκάναρε για να μπεις στο Wi-Fi", "Scan to join the Wi-Fi"))), h("div", { class: "row" }, btn(L("Εκτύπωση", "Print"), async () => print()), btn(L("Αποθήκευση ως εικόνα", "Save as picture"), async () => {
      const n = r.qr.length + 8, k = Math.ceil(1000 / n), canvas = h("canvas", { width: n * k, height: n * k }), g = canvas.getContext("2d");
      g.fillStyle = "#fff"; g.fillRect(0, 0, n * k, n * k); g.fillStyle = "#000"; r.qr.forEach((row, y) => row.forEach((on, i) => { if (on) g.fillRect((i + 4) * k, (y + 4) * k, k, k); }));
      saveFile(`Wi-Fi ${shown.replace(/[<>:"/\\|?*]/g, " ")}.png`, [await new Promise(done => canvas.toBlob(done))], "image/png");
    })));
  };
  show(true, x.name, extraHead(x), h("label", { class: "num" }, L("Όνομα δικτύου, ακριβώς όπως φαίνεται", "Network name, exactly as it appears"), name), h("label", { class: "num" }, L("Κωδικός", "Password"), pass),
    h("label", { class: "opt" }, h("input", { type: "checkbox", onchange: e => { v.kind = e.target.checked ? "nopass" : "WPA"; pass.disabled = e.target.checked; } }), h("span", {}, h("strong", {}, L("Δεν έχει κωδικό", "It has no password")))),
    h("label", { class: "opt" }, hidden, h("span", {}, h("strong", {}, L("Είναι κρυφό δίκτυο", "It is a hidden network")))), homeRow(btn(L("Φτιάξε το QR", "Make the QR"), make, "red")), out);
}

/* ---------- Powertools ---------- */
async function powerPage() {
  const x = EXTRAS.powertools, me = ++view, { groups } = await api("power"); if (me !== view) return;
  const box = h("div", { class: "form" }), status = h("p", { class: "lead", role: "status" });
  const draw = q => {
    const word = fold(q.trim()), hit = groups.map(g => ({ ...g, items: g.items.filter(i => fold([g.name, i.name, i.help, i.cmd].join(" ")).includes(word)) })).filter(g => g.items.length);
    box.replaceChildren(...(hit.length ? hit.map(g => h("section", {}, h("h2", {}, g.name), h("ul", { class: "power" }, g.items.map(i => h("li", {}, h("div", {}, h("strong", {}, i.name), i.admin && h("span", { class: "badge" }, L("Διαχειριστής", "Administrator")), h("span", { class: "path" }, i.help), h("code", {}, i.cmd)),
      i.here ? h("div", { class: "row" }, named(btn(L("Άνοιξέ το", "Open it"), () => api("power_open", { cmd: i.cmd }), "small"), i.name), named(btn(L("Συντόμευση", "Shortcut"), async () => { const r = await api("power_shortcut", { cmd: i.cmd }); status.textContent = L(`Μπήκε στην επιφάνεια εργασίας: «${r.name}»`, `Added to your desktop: “${r.name}”`); }, "small"), i.name), copyBtn(i.cmd, null, i.name)) : h("span", { class: "path" }, L("Δεν υπάρχει σε αυτή την έκδοση των Windows", "Not in this edition of Windows"))))))) : [h("p", { class: "lead" }, t("Δεν βρέθηκε εργαλείο με αυτή τη λέξη."))]));
  };
  draw("");
  show(false, x.name, h("div", { class: "top" }, extraHead(x), h("input", { type: "search", "aria-label": t("Αναζήτηση εργαλείου"), placeholder: L("Ψάξε, π.χ. δίκτυο ή services", "Search, e.g. network or services"), oninput: e => draw(e.target.value) })), h("div", { class: "sticky" }, status), box,
    h("details", {}, h("summary", {}, L("Πώς βάζω την εντολή σε δική μου συντόμευση", "How to put the command in my own shortcut")), h("ol", { class: "todo" }, h("li", {}, L("Δεξί κλικ στην επιφάνεια εργασίας, Δημιουργία, Συντόμευση.", "Right-click the desktop, New, Shortcut.")), h("li", {}, L("Κάνε επικόλληση την εντολή και πάτα Επόμενο.", "Paste the command and press Next.")), h("li", {}, L("Γράψε ένα όνομα και πάτα Τέλος.", "Type a name and press Finish.")))), homeRow());
}
const named = (el, what) => { el.setAttribute("aria-label", `${el.textContent}: ${what}`); return el; };

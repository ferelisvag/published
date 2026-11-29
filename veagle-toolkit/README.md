# Veagle — τοπική σουίτα εργαλείων δικτύου

Μια σουίτα εργαλείων δικτύου/συστήματος σε στυλ NirSoft, που τρέχει **τοπικά** ως web
εφαρμογή. Backend σε **PowerShell 7**, frontend σε απλό HTML/JS. Χωρίς εγκατάσταση,
χωρίς εξωτερικά εκτελέσιμα — άρα δεν το μπλοκάρει το antivirus.

## Εκτέλεση

Εύκολος τρόπος: διπλό κλικ στο `VEAGLE.bat` (ή `VEAGLE-Admin.bat`). Οδηγίες στο `ODHGIES.txt`.

```powershell
pwsh -File Veagle/veagle.ps1
```

Ανοίγει στον browser μια διεύθυνση της μορφής `http://127.0.0.1:8642/<τυχαίος κωδικός>/`.
Ο κωδικός αλλάζει σε κάθε εκκίνηση: μη τον μοιράζεσαι. Αιτήματα χωρίς αυτόν, με ξένο
`Host` ή `Origin`, απορρίπτονται, ώστε άλλες ιστοσελίδες να μη μπορούν να καλέσουν τα εργαλεία.

Ο server δένει **μόνο** στο 127.0.0.1 (loopback),
δεν είναι προσβάσιμος από το δίκτυο. Χρησιμοποιεί `TcpListener`, οπότε **δεν χρειάζεται
Administrator** για να ξεκινήσει.

Παράμετροι: `-Port <n>` (προεπιλογή 8642), `-NoBrowser` (να μην ανοίξει browser).

## Ασφάλεια και ιδιωτικότητα

- Κωδικοί, κλειδιά και `user:pass@` που αναγνωρίζονται εμφανίζονται ως `***`, στην οθόνη και σε όλες τις εξαγωγές. Η αναγνώριση γίνεται με κανόνες, άρα κάτι ασυνήθιστο μπορεί να ξεφύγει.
- Πριν από κάθε εξαγωγή βγαίνει προειδοποίηση, με προαιρετική ανώνυμη εξαγωγή.
- Για χρήση ως διαχειριστής υπάρχει η προαιρετική εγκατάσταση `VEAGLE-Install.bat` (στο `Program Files`).

Μερικά εργαλεία θέλουν δικαιώματα διαχειριστή — τότε τρέξε:

```powershell
Start-Process pwsh -Verb RunAs -ArgumentList '-File','Veagle/veagle.ps1'
```

## Εργαλεία (v1)

| Veagle | Αντί για | Admin |
|---|---|---|
| **veaglePorts** | CurrPorts — θύρες TCP/UDP + διεργασία, kill / close | kill/close: ναι |
| **veaglePing** | PingInfoView — πολλαπλό ping | — |
| **veagleResolver** | FastResolver — ονόματα↔IP, MAC τοπικών | — |
| **veagleDNS** | DNSDataView — A/AAAA/MX/NS/TXT/SOA… | — |
| **veagleRoute** | NetRouteView — πίνακας δρομολόγησης | — |
| **VeagleInfoNet** | AdapterWatch — κάρτες, IP, DNS, στατιστικά | — |
| **veagleLatency** | NetworkLatencyView — latency ανά σύνδεση | — |
| **veagleWifi** | WifiInfoView — Wi-Fi δίκτυα γύρω | — |
| **veagleLAN** | Wireless Network Watcher — συσκευές /24 | — |
| **veagleShares** | NetResView — κοινόχρηστοι πόροι | απομακρυσμένα: ναι |
| **veagleWhois** | WhoisThisDomain / IPNetInfo — RDAP | — |
| **veagleProcess** | CurrProcess — διεργασίες + path/cmdline/μνήμη, kill | kill: ναι |
| **veagleServices** | ServiWin — υπηρεσίες Windows | — |
| **veagleStartup** | WhatInStartup — αυτόματη εκκίνηση | — |
| **veagleTasks** | TaskSchedulerView — προγραμματισμένες εργασίες | — |
| **veagleDrivers** | DriverView — φορτωμένοι οδηγοί | — |
| **veagleUSB** | USBDeview — παρούσες USB συσκευές | — |
| **veagleInstalled** | UninstallView — εγκατεστημένα προγράμματα | — |
| **veagleEvents** | FullEventLogView — Event Log (Security: admin) | Security: ναι |
| **veagleDrives** | DriveLetterView — τόμοι, χώρος, υγεία | — |
| **veagleSystem** | σύνοψη συστήματος & σουίτας | — |
| **VeagleSniff** | SmartSniff / NetworkTrafficView — sniffer (συνομιλίες, στατιστικά, DNS, HTTP) | **ναι** |
| **veagleWifiHistory** | WifiHistoryView — ιστορικό συνδέσεων Wi-Fi | — |
| **veagleBattery** | BatteryInfoView — φθορά μπαταρίας | — |
| **veagleMonitors** | MonitorInfoView — οθόνες | — |
| **veagleSecurity** | SecuritySoftView / WinDefLogView — προστασία | ίσως |
| **veagleAddons** | BrowserAddonsView — επεκτάσεις browser | — |
| **veagleBlueScreen** | BlueScreenView — μπλε οθόνες | — |
| **veagleCrashes** | AppCrashView — κρασαρίσματα | — |
| **veagleOnTimes** | TurnedOnTimesView — άνοιγμα/κλείσιμο | — |
| **veagleUpdates** | WinUpdatesView — ιστορικό ενημερώσεων | — |
| **veagleBoot** | BootPerformanceView — καθυστέρηση εκκίνησης | **ναι** |
| **veagleDiskHealth** | DiskSmartView — υγεία δίσκων | θερμοκρασία/φθορά: ναι |
| **veagleFolders** | FoldersReport — μέγεθος φακέλων | — |
| **veagleHash** | HashMyFiles — SHA256/SHA1/MD5 | — |
| **veagleNetDoctor** | διάγνωση σύνδεσης: κάρτα, router, ίντερνετ, DNS | — |
| **veagleTrace** | tracert — διαδρομή και καθυστέρηση | — |
| **veagleHosts** | HostsFileView — αρχείο hosts και proxy | — |
| **veagleServiceCheck** | υπηρεσίες με πλήρη δικαιώματα από φάκελο χρήστη, διαδρομές χωρίς εισαγωγικά | — |
| **veagleListening** | θύρες που ακούν εκτός localhost, με εξήγηση | — |
| **veagleVPN** | VPN εγκατεστημένα και αν είναι συνδεδεμένα | — |
| **veaglePortCheck** | έλεγχος θυρών σε συσκευή του τοπικού δικτύου | — |
| **veagleDeviceProblems** | συσκευές με σφάλμα και εξήγηση | — |
| **veagleRAM** | MemoryView — μνήμη και υποδοχές | — |
| **veaglePrinters** | εκτυπωτές και εργασίες σε αναμονή | — |
| **veagleAccounts** | UserProfilesView — λογαριασμοί, διαχειριστές | — |
| **veagleLicense** | κατάσταση ενεργοποίησης (χωρίς κλειδιά) | — |
| **veagleRestore** | σημεία επαναφοράς | **ναι** |
| **veagleBigFiles** | τα 100 μεγαλύτερα αρχεία | — |
| **veagleDuplicates** | SearchMyFiles — διπλά αρχεία (μόνο εμφάνιση) | — |
| **veagleRecent** | SearchMyFiles — νέα/αλλαγμένα αρχεία | — |

Η αρχική οθόνη ρωτά «Τι πρόβλημα έχεις;» και προτείνει εργαλεία με σειρά. Τα αποτελέσματα μαζεύονται σε
«Αναφορά για τεχνικό» (ένα αρχείο HTML, μόνο στη μνήμη μέχρι να αποθηκευτεί).

Κάθε εργαλείο έχει ταξινόμηση με κλικ στην κεφαλίδα, φίλτρο, και εξαγωγή **CSV/JSON**.

## Αρχιτεκτονική

```
Veagle/
  veagle.ps1        # HTTP server (TcpListener) + API endpoints ανά εργαλείο
  lib/Native.cs     # P/Invoke: close TCP, WLAN BSS scan, SMB shares, raw-socket sniffer
  web/
    index.html      # κέλυφος
    safe.js         # απόκρυψη μυστικών, ανώνυμη εξαγωγή, εξηγήσεις συμβάντων
    app.js          # TOOLS[] — μία δήλωση ανά εργαλείο, το κέλυφος τα ζωγραφίζει
    style.css
  data/oui.txt      # (προαιρετικό) MAC prefix <TAB> vendor, για veagleLAN
```

### Προσθήκη νέου εργαλείου
1. Γράψε μια `Tool-Xxx` στο `veagle.ps1` που επιστρέφει `Ok $rows`.
2. Βάλε το route στο `Route-Api`.
3. Πρόσθεσε ένα αντικείμενο στο `TOOLS` μέσα στο `app.js` (id, name, columns, endpoint).

Τα native κομμάτια (Wi-Fi/shares/sniffer) μεταγλωττίζονται στην εκκίνηση με `Add-Type`·
αν αποτύχουν, η υπόλοιπη σουίτα δουλεύει κανονικά.

## Σημειώσεις

- **VeagleSniff** χρησιμοποιεί raw sockets (`SIO_RCVALL`). Χρειάζεται Administrator και
  πιάνει μόνο IPv4. Το HTTP φαίνεται μόνο όταν η κίνηση δεν είναι κρυπτογραφημένη (http://).
- Εξωτερικά καλέσματα: **veagleWhois** (RDAP, `rdap.org`, το domain/IP που πληκτρολογείς) και
  **veagleNetDoctor** (ping σε 1.1.1.1 / 8.8.8.8, σελίδα δοκιμής msftconnecttest.com).
- Ο server εξυπηρετεί ένα αίτημα τη φορά· μια αργή σάρωση (veagleLAN) μπλοκάρει στιγμιαία
  τα υπόλοιπα. Για v1 είναι αποδεκτό (ένας χρήστης, localhost).

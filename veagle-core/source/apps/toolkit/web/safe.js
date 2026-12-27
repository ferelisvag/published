"use strict";
/* Απόκρυψη μυστικών, ανώνυμη εξαγωγή, εξηγήσεις συμβάντων και σύνοψη αναφοράς.
   Καθαρές συναρτήσεις: δεν στέλνουν και δεν αποθηκεύουν τίποτα. */

/* ------------------------------------------------------- μυστικά → *** */
const SECRET_WORD = "(?:secret|password|passwd|passphrase|pwd|token|api[-_.]?key|access[-_.]?key)";
const SECRET_NAME = `(?!publickeytoken)[\\w.-]*?${SECRET_WORD}[\\w.-]*`;
const SECRET_VALUE = `(\\\\?"[^"\\r\\n]*"|'[^'\\r\\n]*'|[^\\s;&,"']+)`;
const SECRET_RULES = [
  // όνομα=τιμή, όνομα: τιμή, "όνομα":"τιμή"
  [new RegExp(`(?<![\\w.-])(${SECRET_NAME}["']?\\s*[=:]\\s*)${SECRET_VALUE}`, "gi"), "$1***"],
  // --όνομα τιμή  και  /όνομα τιμή
  [new RegExp(`((?:^|\\s|")(?:--?|/)${SECRET_NAME}"?\\s+)(?![-/])${SECRET_VALUE}`, "gi"), "$1***"],
  // user:pass@ μέσα σε διεύθυνση
  [/\b([a-z][a-z0-9+.-]*:\/\/)[^\s\/"'@]+:[^\s\/"']*@/gi, "$1***@"],
  // user:pass@διακομιστής χωρίς http://
  [/(^|[\s="'])(?!(?:mailto|sip|sips|xmpp|tel):)[\w.%-]+:[^\s:@\/\\"']+@(?=[\w-]+(?:\.[\w-]+)+|\[|localhost)/gi, "$1***@"],
  // --user όνομα:κωδικός (π.χ. turnserver)
  [/((?:^|\s)(?:--user(?:name)?(?:=|\s+)|-u\s+)"?[^\s:"'=]+):(?![\\\/])[^\s"']+/gi, "$1:***"],
  [/\b(Bearer\s+|Authorization:\s*Basic\s+)[A-Za-z0-9._~+\/=-]{8,}/g, "$1***"]
];
function maskSecrets(text, code) {
  let t = String(text);
  if (code) t = t.split(code).join("***");   // ο κωδικός της διεύθυνσης του ίδιου του Veagle
  for (const [re, to] of SECRET_RULES) t = t.replace(re, to);
  return t;
}
function maskDeep(v, code) {
  if (typeof v === "string") return maskSecrets(v, code);
  if (Array.isArray(v)) return v.map(x => maskDeep(x, code));
  if (v && typeof v === "object") return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, maskDeep(x, code)]));
  return v;
}

/* ------------------------------------------------------- ανώνυμη εξαγωγή */
const PLAIN_NAMES = /^(administrator|admin|guest|defaultaccount|wdagutilityaccount|public|default|default user|all users|system|localsystem|user|users|owner|local service|network service|workgroup|nt authority|nt service|window manager|font driver host)$/i;
const SYSTEM_ACCOUNT = /^$|^(localsystem|(nt authority|nt service)\\.*|system|local service|network service|\.\\localsystem)$/i;
function makeAnonymizer(known = {}) {
  const names = new Map();   // πραγματικό όνομα → ψευδώνυμο
  const pools = {};
  const alias = (kind, value) => {
    const p = pools[kind] || (pools[kind] = new Map());
    const k = String(value).toLowerCase();
    if (!p.has(k)) p.set(k, `<${kind}-${p.size + 1}>`);
    return p.get(k);
  };
  const learn = (kind, value) => {
    const v = String(value ?? "").trim();
    if (v.length < 2 || PLAIN_NAMES.test(v) || v.startsWith("<")) return;
    if (!names.has(v.toLowerCase())) names.set(v.toLowerCase(), { real: v, to: alias(kind, v) });
  };
  const learnAccount = v => {
    if (SYSTEM_ACCOUNT.test(String(v ?? ""))) return;
    const parts = String(v).split("\\");
    if (parts.length > 1) learn("υπολογιστής", parts[0] === "." ? "" : parts[0]);
    learn("χρήστης", parts[parts.length - 1].split("@")[0]);
  };
  learn("υπολογιστής", known.host);
  if (known.user) learnAccount(known.user);

  const USER_PATH = /([\\\/](?:Users|home)[\\\/])([^\\\/"';,<>|:*?\r\n]+)/gi;
  function scan(row, toolId) {
    for (const [k, v] of Object.entries(row)) {
      if (typeof v !== "string") continue;
      for (const m of v.matchAll(USER_PATH)) learn("χρήστης", m[2]);
      if (/^(user|username|account|runas)$/i.test(k)) learnAccount(v);
      if (/^fullname$/i.test(k)) learn("όνομα", v);
      if (toolId === "accounts" && k === "Name") learn("χρήστης", v);
      if (toolId === "printers" && k === "Driver" && String(row.Kind).startsWith("↳")) learnAccount(v);
      if (/ssid$/i.test(k) && !/^bssid$/i.test(k)) learn("δίκτυο", v);
      if (toolId === "lan" && /^host$/i.test(k)) learn("συσκευή", v.split(".")[0]);
    }
  }
  const escapeRe = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  function text(value) {
    let t = String(value);
    // MAC, email, SID, τοπικές διευθύνσεις
    t = t.replace(/(?<![0-9A-Fa-f:-])(?:[0-9A-Fa-f]{2}([:-]))(?:[0-9A-Fa-f]{2}\1){4}[0-9A-Fa-f]{2}(?![0-9A-Fa-f:-])/g, m => alias("MAC", m.replace(/-/g, ":")));
    t = t.replace(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g, m => alias("email", m));
    t = t.replace(/\bS-1-5-21(?:-\d+){3,4}\b/g, m => alias("SID", m));
    t = t.replace(/(?<![\d.])(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01])|169\.254|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.\d{1,3}\.\d{1,3}(?![\d]|\.\d)/g, m => alias("IP-τοπική", m));
    t = t.replace(/(?<![0-9A-Fa-f:])(?:fe80|f[cd][0-9a-f]{2}|[23][0-9a-f]{3}):(?=[0-9a-f]*:)[0-9a-f:]+(?:%\w+)?/gi, m => alias("IPv6", m));
    t = t.replace(USER_PATH, (m, head, name) => PLAIN_NAMES.test(name) ? m : head + (names.get(name.trim().toLowerCase())?.to ?? alias("χρήστης", name)));
    // τα μεγαλύτερα ονόματα πρώτα
    for (const { real, to } of [...names.values()].sort((a, b) => b.real.length - a.real.length)) {
      if (real.length < 3) continue;
      t = t.replace(new RegExp(`(?<![\\p{L}\\p{N}])${escapeRe(real)}(?![\\p{L}\\p{N}])`, "giu"), () => to);
    }
    return t;
  }
  function row(r, toolId) {
    // οι διευθύνσεις και τα ονόματα των δικών σου VPN δείχνουν συχνά τον εργοδότη ή το σπίτι
    if (toolId === "vpn" && r.Kind === "Σύνδεση των Windows")
      r = { ...r, Name: r.Name && alias("σύνδεση-VPN", r.Name), Detail: r.Detail && alias("διακομιστής-VPN", r.Detail) };
    return Object.fromEntries(Object.entries(r).map(([k, v]) => {
      if (typeof v !== "string" || !v) return [k, v];
      if (/serial/i.test(k)) return [k, "<σειριακός>"];
      const hit = names.get(v.trim().toLowerCase());
      if (hit && /^(user|username|account|fullname|name|ssid|host|driver|k|v)$/i.test(k)) return [k, hit.to];
      return [k, text(v)];
    }));
  }
  return { scan, row, text };
}

/* ------------------------------------------------------- εξηγήσεις συμβάντων */
// [πρόγραμμα που γράφει το συμβάν, αριθμοί, σοβαρότητα, εξήγηση, (προαιρετικά) λέξεις του μηνύματος]
const EVENT_RULES = [
  [/Kernel-Power/i, [41], "Σοβαρό", "Ο υπολογιστής έσβησε ή έκανε επανεκκίνηση χωρίς να κλείσει κανονικά (διακοπή ρεύματος, κόλλημα ή μπλε οθόνη)."],
  [/^EventLog$/i, [6008], "Πρόσεξε", "Το προηγούμενο κλείσιμο του υπολογιστή ήταν απρόσμενο."],
  [/^EventLog$/i, [6005, 6006, 6009, 6011, 6013], "Ενημερωτικό", "Κανονική καταγραφή στο άνοιγμα, στο κλείσιμο ή στη διάρκεια λειτουργίας."],
  [/WER-SystemErrorReporting|^BugCheck$/i, [1001], "Σοβαρό", "Ο υπολογιστής έβγαλε μπλε οθόνη."],
  [/^disk$/i, [7], "Σοβαρό", "Ο δίσκος έχει χαλασμένο σημείο. Πάρε αντίγραφο των αρχείων σου και ρώτα τεχνικό."],
  [/^disk$/i, [11, 15], "Πρόσεξε", "Πρόβλημα επικοινωνίας με δίσκο. Αν είναι εξωτερικός, έλεγξε το καλώδιο. Αν επαναλαμβάνεται, ρώτα τεχνικό."],
  [/^disk$/i, [51, 153, 157], "Πρόσεξε", "Ένας δίσκος άργησε, χρειάστηκε δεύτερη προσπάθεια ή αφαιρέθηκε απότομα. Αν επαναλαμβάνεται, πάρε αντίγραφο και ρώτα τεχνικό."],
  [/Ntfs/i, [55], "Σοβαρό", "Βρέθηκε φθορά στο σύστημα αρχείων ενός δίσκου. Πάρε αντίγραφο και ρώτα τεχνικό."],
  [/Ntfs/i, [98], "Ενημερωτικό", "Τα Windows έλεγξαν έναν τόμο. Αν το μήνυμα λέει «healthy», είναι καλά."],
  [/WHEA-Logger/i, [1, 18, 20], "Σοβαρό", "Το υλικό ανέφερε σφάλμα που δεν διορθώθηκε. Ρώτα τεχνικό."],
  [/WHEA-Logger/i, [17, 19, 47], "Πρόσεξε", "Το υλικό ανέφερε σφάλμα που διορθώθηκε μόνο του. Αν είναι πολλά, ρώτα τεχνικό."],
  [/^Display$/i, [4101], "Πρόσεξε", "Ο οδηγός της κάρτας γραφικών σταμάτησε και ξαναξεκίνησε. Αν επαναλαμβάνεται, ενημέρωσε τον οδηγό."],
  [/Service Control Manager/i, [7000, 7001, 7009, 7011, 7022, 7023, 7024, 7026], "Πρόσεξε", "Μια υπηρεσία ή οδηγός δεν ξεκίνησε ή άργησε να απαντήσει. Αν όλα δουλεύουν, συνήθως δεν πειράζει."],
  [/Service Control Manager/i, [7031, 7034], "Πρόσεξε", "Μια υπηρεσία έκλεισε απρόσμενα."],
  [/Service Control Manager/i, [7040], "Ενημερωτικό", "Άλλαξε ο τρόπος εκκίνησης μιας υπηρεσίας."],
  [/Service Control Manager/i, [7045], "Πρόσεξε", "Εγκαταστάθηκε νέα υπηρεσία. Φυσιολογικό αν εγκατέστησες κάποιο πρόγραμμα, αλλιώς ρώτα τεχνικό."],
  [/^e2f|^e1[a-z]*express/i, [27], "Μικρό", "Η σύνδεση δικτύου μιας κάρτας Intel διακόπηκε. Λίγες φορές είναι φυσιολογικό (π.χ. βγήκε το καλώδιο). Αν γίνεται συχνά, έλεγξε το καλώδιο και τη θύρα."],
  [/^Tcpip$/i, [4227, 4231], "Μικρό", "Κάποια στιγμή τα Windows δυσκολεύτηκαν να ανοίξουν νέα σύνδεση δικτύου, συνήθως γιατί ήταν ανοιχτές πάρα πολλές. Αν επαναλαμβάνεται και κόβεται το ίντερνετ, κάνε επανεκκίνηση ή ρώτα τεχνικό."],
  [/Hyper-V-Hypervisor/i, [167], "Μικρό", "Ενημέρωση του συστήματος εικονικών μηχανών (Hyper-V) για τις ρυθμίσεις προστασίας του επεξεργαστή. Αν όλα δουλεύουν, συνήθως δεν χρειάζεται κάτι."],
  [/DistributedCOM/i, [10016], "Ακίνδυνο", "Πολύ συχνό μήνυμα αδειών των Windows. Συνήθως αγνοείται."],
  [/DistributedCOM/i, [10010], "Μικρό", "Ένα εσωτερικό κομμάτι προγράμματος άργησε να απαντήσει."],
  [/DNS-Client|DNS Client/i, [1014], "Μικρό", "Ένα όνομα ιστοσελίδας δεν βρέθηκε εγκαίρως. Αν συμβαίνει συχνά, έλεγξε το ίντερνετ."],
  [/^User32$/i, [1074], "Ενημερωτικό", "Κάποιο πρόγραμμα ή χρήστης ζήτησε κλείσιμο ή επανεκκίνηση."],
  [/Kernel-General/i, [1, 12, 13, 16], "Ενημερωτικό", "Κανονική καταγραφή των Windows (ώρα, άνοιγμα, κλείσιμο, ρυθμίσεις)."],
  [/Time-Service/i, [37, 35, 36, 134, 158], "Ενημερωτικό", "Σχετικό με τον συγχρονισμό της ώρας."],
  [/WindowsUpdateClient/i, [20], "Πρόσεξε", "Μια ενημέρωση των Windows απέτυχε. Δες το veagleUpdates."],
  [/WindowsUpdateClient/i, [19, 43, 44], "Ενημερωτικό", "Κανονική εργασία του Windows Update."],
  [/BitLocker-Driver/i, [24641], "Πρόσεξε", "Στην εκκίνηση καταγράφηκε σφάλμα όταν το BitLocker (κρυπτογράφηση δίσκου) ζήτησε το κλειδί. Συχνά όλα δουλεύουν κανονικά. Βεβαιώσου ότι ξέρεις πού είναι το κλειδί ανάκτησης. Αν σου το ζητά ή δεν ανοίγει ένας δίσκος, ρώτα τεχνικό."],
  [/BitLocker/i, null, null, "Μήνυμα του BitLocker (κρυπτογράφηση δίσκου). Βεβαιώσου ότι ξέρεις πού είναι το κλειδί ανάκτησης."],
  [/Firewall/i, [2042], "Ακίνδυνο", "Γνωστό μήνυμα «Config Read Failed» σε νεότερα Windows 11. Η Microsoft έχει πει ότι μπορεί να αγνοηθεί.", /config read failed|more data is available/i],
  [/Firewall/i, [2004, 2005, 2006, 2052, 2097, 2099], "Ενημερωτικό", "Προστέθηκε, άλλαξε ή αφαιρέθηκε κανόνας του τείχους προστασίας, συνήθως από εγκατάσταση προγράμματος."],
  [/Application Error/i, [1000], "Πρόσεξε", "Ένα πρόγραμμα έκλεισε απότομα."],
  [/Application Hang/i, [1002], "Πρόσεξε", "Ένα πρόγραμμα κόλλησε."],
  [/\.NET Runtime/i, [1026], "Πρόσεξε", "Ένα πρόγραμμα έκλεισε από σφάλμα."],
  [/Windows Error Reporting/i, [1001], "Ενημερωτικό", "Αναφορά σφάλματος προς τη Microsoft. Συνήθως συνοδεύει άλλο μήνυμα."],
  [/MsiInstaller/i, [1033, 1034, 1035, 11707, 11724], "Ενημερωτικό", "Εγκατάσταση, αλλαγή ή αφαίρεση προγράμματος."],
  [/Security-SPP/i, [900, 902, 903, 1003, 1033, 16384, 16394], "Ενημερωτικό", "Κανονική εργασία της υπηρεσίας αδειών των Windows."],
  [/Security-SPP/i, [8198], "Πρόσεξε", "Απέτυχε έλεγχος ενεργοποίησης. Δες το veagleLicense."],
  [/Security-Auditing/i, [4624, 4672, 4634, 4647, 4648], "Ενημερωτικό", "Κανονική καταγραφή σύνδεσης ή αποσύνδεσης λογαριασμού."],
  [/Security-Auditing/i, [4625], "Πρόσεξε", "Αποτυχημένη προσπάθεια σύνδεσης (λάθος κωδικός). Αν είναι πολλές και δεν ήσουν εσύ, ρώτα τεχνικό."],
  [/Security-Auditing/i, [4720, 4728, 4732], "Πρόσεξε", "Δημιουργήθηκε λογαριασμός ή πήρε περισσότερα δικαιώματα. Αν δεν το έκανες εσύ, ρώτα τεχνικό."],
  [/Eventlog/i, [1102, 104], "Πρόσεξε", "Κάποιος καθάρισε ένα αρχείο συμβάντων."]
];
const LEVEL_FALLBACK = { 1: "Σοβαρό", 2: "Πρόσεξε", 3: "Μικρό" };
function explainEvent(e) {
  const rule = EVENT_RULES.find(([p, ids, , , words]) => p.test(e.Provider || "") && (!ids || ids.includes(+e.Id)) && (!words || words.test(e.Message || "")));
  const byLevel = LEVEL_FALLBACK[e.LevelNum] || "Ενημερωτικό";
  if (rule) return { Severity: rule[2] || byLevel, Explanation: rule[3] };
  return { Severity: byLevel, Explanation: "Δεν υπάρχει έτοιμη εξήγηση. Η σοβαρότητα βγαίνει από το πώς το χαρακτήρισαν τα Windows." };
}

/* ------------------------------------------------------- σύνοψη αναφοράς */
// Για κάθε ενότητα: ["warn" | "ok" | "info", κείμενο]
function judge(id, rows) {
  const n = f => rows.filter(f).length;
  const list = (f, k) => [...new Set(rows.filter(f).map(r => r[k]).filter(Boolean))].slice(0, 4).join(", ");
  const check = (count, bad, good) => count ? [["warn", bad]] : [["ok", good]];
  switch (id) {
    case "netdoctor": { const v = rows.find(r => r.Step === "ΣΥΜΠΕΡΑΣΜΑ"); return v ? [[v.Result === "Εντάξει" ? "ok" : "warn", v.Detail]] : [["info", "Χωρίς συμπέρασμα στις γραμμές της αναφοράς."]]; }
    case "security": {
      const out = [];
      const av = rows.filter(r => r.Category === "Antivirus" && r.State !== "Άγνωστο");
      if (av.length) out.push(av.some(r => r.State === "Ενεργό") ? ["ok", `Ενεργό antivirus: ${list(r => r.Category === "Antivirus" && r.State === "Ενεργό", "Name")}.`] : ["warn", "Κανένα antivirus δεν φαίνεται ενεργό."]);
      const off = r => r.Category === "Τείχος προστασίας Windows" && r.State === "Ανενεργό";
      if (n(off)) out.push(["warn", `Τείχος προστασίας των Windows κλειστό (${list(off, "Name")}). Είναι εντάξει μόνο αν έχεις τείχος άλλης εταιρείας.`]);
      const found = n(r => r.State === "Εντοπίστηκε");
      if (found) out.push(["warn", `Ο Defender έχει καταγράψει ${found} εντοπισμούς. Δες ημερομηνίες και αρχεία.`]);
      return out.length ? out : [["info", "Δες τις γραμμές της ενότητας."]];
    }
    case "deviceproblems": return check(rows.length, `${rows.length} συσκευές με πρόβλημα: ${list(() => true, "Name")}.`, "Καμία συσκευή με πρόβλημα.");
    case "bluescreen": return check(rows.length, `${rows.length} μπλε οθόνες ή απότομα σβησίματα.`, "Καμία μπλε οθόνη στο διάστημα που ελέγχθηκε.");
    case "crashes": return check(rows.length, `${rows.length} κλεισίματα ή κολλήματα προγραμμάτων: ${list(() => true, "App")}.`, "Κανένα πρόγραμμα δεν κράσαρε στο διάστημα.");
    case "updates": { const c = n(r => r.Result === "Απέτυχε"); return check(c, `${c} ενημερώσεις απέτυχαν (μπορεί κάποιες να μπήκαν αργότερα).`, "Καμία αποτυχημένη ενημέρωση στη λίστα."); }
    case "drives": { const f = r => r.Drive && r.UsedPct >= 90; return check(n(f), `Σχεδόν γεμάτοι δίσκοι: ${list(f, "Drive")}.`, "Υπάρχει αρκετός χώρος στους δίσκους."); }
    case "diskhealth": { const f = r => (r.Health && r.Health !== "Healthy") || r.WearPct >= 80 || r.ReadErrors > 0; return check(n(f), `Δίσκοι που θέλουν έλεγχο: ${list(f, "Name")}. Πάρε αντίγραφο ασφαλείας.`, "Οι δίσκοι δηλώνουν ότι είναι καλά."); }
    case "battery": { const f = r => r.WearPct >= 30; return check(n(f), "Η μπαταρία έχει σημαντική φθορά (30% ή περισσότερο).", rows.length ? "Η φθορά της μπαταρίας είναι μέσα στα συνηθισμένα." : "Δεν υπάρχει μπαταρία."); }
    case "license": { const f = r => r.State !== "Ενεργοποιημένο"; return check(n(f), `Δεν φαίνεται ενεργοποιημένο: ${list(f, "Product")}.`, "Οι άδειες φαίνονται ενεργοποιημένες."); }
    case "printers": { const f = r => (r.Kind === "Εκτυπωτής" && /Εκτός|Σταμάτησε/.test(r.State) && r.Default === "Ναι") || r.Jobs > 0; return check(n(f), `Εκτυπωτές με εκκρεμότητα: ${list(f, "Name")}.`, "Καμία εργασία σε αναμονή και ο προεπιλεγμένος εκτυπωτής δεν φαίνεται εκτός."); }
    case "accounts": { const f = r => r.Enabled === "Ναι" && r.PasswordRequired === "Όχι"; return check(n(f), `Ενεργοί λογαριασμοί που δεν απαιτούν κωδικό: ${list(f, "Name")}.`, "Όλοι οι ενεργοί λογαριασμοί απαιτούν κωδικό."); }
    case "hosts": { const f = r => (r.Kind === "Proxy" && r.Value !== "Κλειστό") || /^Στέλνει/.test(r.Note); return check(n(f), "Υπάρχει proxy ή εγγραφή που στέλνει κάποιο όνομα αλλού. Εντάξει μόνο αν το έβαλες εσύ ή η δουλειά σου.", "Δεν βρέθηκε proxy ή ύποπτη ανακατεύθυνση."); }
    case "events": {
      const s = n(r => r.Severity === "Σοβαρό"), w = n(r => r.Severity === "Πρόσεξε");
      return s || w ? [["warn", `Συμβάντα: ${s} σοβαρά, ${w} για προσοχή. Δες τη στήλη «Τι σημαίνει».`]] : [["ok", "Κανένα σοβαρό συμβάν στις γραμμές της αναφοράς."]];
    }
    case "servicecheck": { const f = r => r.Result === "Προσοχή"; return check(n(f), `Υπηρεσίες που θέλουν έλεγχο: ${list(f, "Name")}.`, "Δεν βρέθηκε υπηρεσία με τα δύο προβλήματα που ελέγχονται."); }
    case "listening": { const f = r => r.Level === "Πρόσεξε"; return check(n(f), `Θύρες που θέλουν προσοχή: ${[...new Set(rows.filter(f).map(r => r.Port))].slice(0, 8).join(", ")}. Εντάξει αν χρησιμοποιείς εσύ αυτή τη λειτουργία.`, "Δεν βρέθηκε ανοιχτή θύρα απομακρυσμένης πρόσβασης ή βάσης δεδομένων."); }
    case "vpn": return rows.map(r => ["info", r.State ? `VPN «${r.Name}»: ${r.State.toLowerCase()}.` : r.Name + "."]);
    default: return [["info", `${rows.length} γραμμές. Δεν αξιολογούνται αυτόματα.`]];
  }
}

if (typeof module !== "undefined") module.exports = { maskSecrets, maskDeep, makeAnonymizer, explainEvent, judge };

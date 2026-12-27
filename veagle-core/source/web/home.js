"use strict";
/* Αρχική, κατηγορίες, αναζήτηση και οδηγίες στο πλάι. Τα κείμενα ανά δύο: L("ελληνικά", "english").
   Κάθε εργαλείο μπαίνει μία φορά στο CATALOG, με τη διεύθυνσή του χωρίς το #. Τα 4 πρώτα κάθε κατηγορίας είναι τα συνηθισμένα.
   Δίπλα: τι κάνει στα αρχεία (KINDS), άλλες λέξεις για την αναζήτηση και, όπου χρειάζεται, εικονίδιο. */
const KINDS = {
  read: L("Μόνο διαβάζει", "Only reads"), copy: L("Φτιάχνει νέα αρχεία", "Makes new files"), change: L("Αλλάζει αρχεία", "Changes files"),
  test: L("Δοκιμή", "Test"), net: L("Ρωτά το internet", "Asks the internet"), lan: L("Στο δίκτυό σου", "On your network"), page: L("Μένει στη σελίδα", "Stays on the page"),
  keep: L("Κρατά λίστα", "Keeps a list"), set: L("Ρύθμιση", "Setting"), many: L("Πολλά εργαλεία", "Many tools"), web: L("Στο internet", "On the internet")
};
const CATALOG = [
  { id: "photos", icon: "photo", name: L("Φωτογραφίες", "Photos"), desc: L("JPG, μέγεθος, ονόματα", "JPG, size, names"), items: [
    ["tool/nef_to_jpg", "copy", L("iphone κινητο μετατροπη δεν ανοιγει μηχανη", "iphone phone convert open camera")], ["tool/resize_images", "copy", L("μικραινω μικρυνω μικροτερη μικρες φωτο συμπιεση βαριες", "smaller shrink compress heavy")],
    ["tool/sort_by_date", "change", L("οργανωση χρονια ταξινομηση", "organise year")], ["tool/rename_by_date", "change", L("ονοματα φωτο", "names")],
    ["tool/clean_photos", "copy", "gps exif privacy"], ["tool/convert_images", "copy", L("αλλαγη μορφη ιστοσελιδα", "change format website")], ["tool/social_sizes", "copy", L("ιστορια τετραγωνη εξωφυλλο", "story square cover crop")],
    ["tool/id_photo", "copy", L("διαβατηριο εκτυπωση", "passport print")], ["tool/raw_pairs", "change", "nef"], ["x/cameras", "read", "iso"], ["x/photo-map", "read", L("gps ταξιδι που", "gps trip where")]] },
  { id: "documents", icon: "file", name: L("PDF και έγγραφα", "PDF and documents"), desc: L("Ένωση, χωρισμός, αναζήτηση", "Merge, split, search"), items: [
    ["tool/merge_pdf", "copy", L("ενωνω μαζι", "join combine")], ["tool/split_pdf", "copy", L("κοβω σελιδες", "cut pages")], ["tool/photos_to_pdf", "copy", L("σκαναρισμενα scan χαρτια", "scan paper")], ["x/search-text", "read", L("βρισκω χαμενο εγγραφο", "find lost document")],
    ["tool/clean_docs", "copy", L("ιδιωτικοτητα συντακτης", "privacy author metadata")], ["tool/contact_sheet", "copy", L("εκτυπωση πολλες", "print index")]] },
  { id: "files", icon: "folders", name: L("Αρχεία και φάκελοι", "Files and folders"), desc: L("Χώρος, διπλά, αντίγραφα", "Space, duplicates, backup"), items: [
    ["space", "read", L("γεμισε γεματος δισκος χωρος", "full disk space storage")], ["tool/duplicates", "change", L("ιδια χωρος", "same space")], ["backup", "copy", "backup format"], ["tool/sort_by_type", "change", L("οργανωση ληψεις downloads", "organise downloads")],
    ["tool/old_downloads", "change", L("downloads χωρος", "space")], ["tool/rename_bulk", "change", L("ονοματα πολλα", "names many")], ["x/old-files", "read", L("χωρος ξεχασμενα", "space forgotten")], ["tool/wrong_ext", "change", L("δεν ανοιγει χαλασμενο", "broken open")],
    ["tool/fix_shortcuts", "change", L("επιφανεια εργασιας", "desktop icons")], ["x/long-paths", "read", L("διαδρομη δεν αντιγραφεται", "path copy fails")], ["x/locked", "read", L("δεν διαγραφεται δεν σβηνει χρησιμοποιειται κλειδωμενο", "delete in use locked stuck")], ["x/compare", "read", L("διαφορες λειπει αντιγραφο", "differences missing backup")], ["x/list", "read", L("εκτυπωση καταλογος excel", "print catalogue excel")]] },
  { id: "computer", icon: "gauge", name: L("Έλεγχος υπολογιστή", "Computer check"), desc: L("Υγεία, ταχύτητα, προγράμματα", "Health, speed, programs"), items: [
    ["pc", "read", L("αργει αργος κολλαει υπολογιστης pc check", "slow stuck pc check"), "shield"], ["app/eye", "read", L("αργει αργος κολλαει υπολογιστης eye", "slow stuck eye"), "gauge"], ["app/toolkit", "many", L("κολλαει χαλασε προβλημα toolkit", "stuck broken problem toolkit"), "gear"], ["x/heat", "read", L("ζεστη καιει ανεμιστηρας", "hot fan")],
    ["x/before-format", "copy", L("φορματ νεος υπολογιστης wifi κωδικοι εγκατασταση", "reinstall new computer wifi passwords")], ["x/no-write", "test", L("usb προστασια εγγραφης κλειδωμενο φλασακι", "usb write protected locked flash")], ["x/programs", "read", L("format εγκατεστημενα", "format installed")], ["x/drivers", "copy", "format drivers"], ["x/updates", "net", L("update ενημερωση", "update")], ["x/disk-speed", "test", "ssd benchmark"], ["x/real-size", "test", "usb flash"], ["x/eject", "read", L("ασφαλης καταργηση αφαιρεση usb φλασακι εξωτερικος δισκος χρησιμοποιειται", "safely remove usb flash external drive in use")],
    ["x/keys", "test", L("μικροφωνο ηχεια", "microphone speakers")], ["x/mouse", "test", L("διπλο κλικ ροδελα gamepad joystick παιχνιδια", "double click wheel gamepad joystick games drift")], ["x/pixels", "test", L("οθονη", "screen monitor")]] },
  { id: "internet", icon: "wifi", name: L("Internet και δίκτυο", "Internet and network"), desc: L("Ταχύτητα, διακοπές, κινητό", "Speed, outages, phone"), items: [
    ["x/speed", "net", L("ιντερνετ αργο κολλαει speedtest παροχος", "slow internet speedtest provider")], ["x/outages", "net", L("ιντερνετ κολλαει πεφτει διακοπη", "internet down disconnects")], ["x/phone", "lan", L("iphone android μεταφορα καλωδιο στελνω", "iphone android transfer cable send")], ["x/wifi-qr", "page", L("κωδικος ιντερνετ", "password guests")],
    ["x/wifi", "read", L("ιντερνετ αργο σημα", "slow signal router")], ["x/dns", "net", L("ιντερνετ αργο", "slow internet")], ["x/follow", "net", L("απατη υποπτο", "scam suspicious")], ["x/sites", "net", L("ιστοσελιδα πεσμενο", "website down")], ["x/dead-links", "net", L("ιστοσελιδα", "website")], ["x/wake", "lan", "wake on lan"]] },
  { id: "texts", icon: "text", name: L("Κείμενα και υπολογισμοί", "Text and calculations"), desc: L("Κωδικοί, μονάδες, ημέρες", "Passwords, units, days"), items: [
    ["x/password", "page", "password"], ["x/greeklish", "page", L("μεταφραση λατινικα", "latin translate")], ["x/units", "page", L("μετρα κιλα ιντσες", "metres kilos inches")], ["x/reminders", "keep", L("υπενθυμιση αυτοκινητο ληξη", "reminder car expiry")],
    ["x/timer", "page", L("χρονομετρο pomodoro", "pomodoro")], ["x/diff", "page", L("συγκριση", "compare")], ["x/capitals", "page", L("τονοι", "accents uppercase")], ["x/power", "page", L("δεη λογαριασμος", "bill electricity")], ["x/fuel", "page", L("αυτοκινητο βενζινη διοδια", "car petrol tolls")], ["x/days", "page", L("αργιες πασχα ημερομηνια", "holidays easter date")]] },
  { id: "windows", icon: "gear", name: L("Ρυθμίσεις Windows", "Windows settings"), desc: L("Powertools, χρονόμετρο", "Powertools, timer"), items: [
    ["x/powertools", "set", L("διαχειριστης admin δικτυο ηχος συντομευση", "admin network sound shortcut")], ["quick/timer", "set", L("shutdown σβηνει υπνος", "shutdown turn off")], ["quick/awake", "set", L("υπνος σβηνει οθονη", "sleep screen")], ["quick/windows", "set", L("εκτυπωτης ηχος εκκινηση", "printer sound startup")], ["x/together", "set", L("προγραμματα μαζι ανοιγω δουλεια ομαδα", "launch programs together work group")], ["agent", "set", L("ειδοποιηση", "notification")]] },
  { id: "apps", icon: "globe", name: L("Εφαρμογές Veagle", "Veagle apps"), desc: L("Σημειώσεις, κάμερες, χάρτες", "Notes, cameras, maps"), items: [
    ["app/notes", "web", "notes", "text"], ["app/bookmarks", "web", "bookmarks", "link"], ["app/argos", "web", "argos", "photo"], ["app/timeline", "web", "timeline google", "pin"],
    ["app/brokeometer", "web", L("χρηματα εσοδα εξοδα", "money budget"), "list"], ["app/invest", "web", L("τοκος χρηματα", "interest money"), "gauge"], ["app/handbook", "web", L("συμβουλες εντολες", "tips commands"), "file"]] }
];
const FIRST = ["tool/nef_to_jpg", "tool/merge_pdf", "space", "pc", "x/speed"];  // όσο δεν έχει διαλέξει δικά του

/* ---------- Τα εργαλεία του καταλόγου ---------- */
let stars = [], recent = [], panelOpen = true, known = null;
// Το όνομα και το εικονίδιο τα δίνει το ίδιο το εργαλείο, ώστε να γράφονται σε ένα μέρος.
function items() {
  if (known) return known;
  const local = ([id, name, desc]) => ({ name, desc, id });
  const about = key => {
    const [kind, id] = key.split("/");
    if (kind === "x") return EXTRAS[id];
    if (kind === "tool" || key === "backup") { const tool = tools.find(x => x.id === (id || key)); return { name: tool.name, desc: tool.description, icon: tool.icon }; }
    if (kind === "app" || key === "pc") return [...LOCAL.map(local), ...APPS.map(a => local(a.slice(1)))].find(x => x.id === (id || "pc-check"));
    const [icon, name, desc] = QUICK.find(x => x[3] === "#" + key); return { icon, name, desc };
  };
  return known = new Map(CATALOG.flatMap(cat => cat.items.map(([key, kind, words, icon]) => { const x = about(key); return [key, { key, kind, words, cat, name: x.name, desc: x.desc, icon: icon || x.icon }]; })));
}
const listed = keys => keys.map(k => items().get(k)).filter(Boolean);
const saveList = (name, ids) => api("store", { name, items: ids.map(id => ({ id })) });
function remember(key) {
  if (!items().has(key) || recent[0] === key) return;
  recent = [key, ...recent.filter(k => k !== key)].slice(0, 8);
  saveList("recent", recent).catch(() => {});  // χωρίς αυτό χάνεται μόνο η σειρά στα πρόσφατα
}
// Κάθε λέξη μετρά χωριστά, ώστε το «κολλάει το ίντερνετ» να βρίσκει κάτι. Πιο ψηλά βγαίνει όποιο ταιριάζει σε περισσότερες λέξεις.
const SKIP = ["το", "τα", "οι", "να", "τι", "με", "σε", "δεν", "μια", "ενα", "απο", "στο", "στη", "στην", "για", "μου", "σου", "και", "τον", "την", "του", "τησ", "θελω", "πωσ", "to", "my", "is", "in", "the", "and", "for", "from", "how", "want", "with"];
function seek(q) {
  const words = fold(q).split(/[^\p{L}\d]+/u).filter(w => w.length > 1 && !SKIP.includes(w)).map(w => w.length > 5 ? w.slice(0, -2) : w);
  const score = x => { const name = " " + fold(x.name), rest = " " + fold(`${x.desc} ${x.words} ${x.cat.name}`); return words.reduce((n, w) => n + (name.includes(" " + w) ? 14 : rest.includes(" " + w) ? 12 : w.length > 3 && (name + rest).includes(w) ? 5 : 0), 0); };
  return [...items().values()].map(x => [x, score(x)]).filter(x => x[1]).sort((a, b) => b[1] - a[1]).slice(0, 8).map(x => x[0]);
}

/* ---------- Κομμάτια ---------- */
function star(x, after) {
  const on = stars.includes(x.key);
  return h("button", { class: "star", type: "button", "data-key": x.key, "aria-pressed": String(on), "aria-label": L(`Αγαπημένο: ${x.name}`, `Favourite: ${x.name}`), onclick: act(async () => {
    const list = stars.includes(x.key) ? stars.filter(k => k !== x.key) : [...stars, x.key];
    await saveList("stars", list); stars = list;
    for (const b of main.querySelectorAll(".star")) if (b.dataset.key === x.key) b.setAttribute("aria-pressed", String(stars.includes(x.key)));
    if (after) after();
  }) }, icon("star"));
}
const tile = after => x => h("div", { class: "tile hud c-" + x.cat.id }, h("a", { class: "into", href: "#" + x.key }, icon(x.icon), h("span", {}, x.name)), star(x, after));
const row = x => h("div", { class: "line c-" + x.cat.id }, h("a", { class: "into", href: "#" + x.key }, icon(x.icon), h("span", {}, h("strong", {}, x.name), h("small", {}, x.desc))), h("span", { class: "kind " + x.kind }, KINDS[x.kind]), star(x));
const part = (title, note, ...kids) => h("section", {}, h("div", { class: "titled" }, h("h2", {}, title), note), ...kids);
const count = cat => h("em", { "aria-label": L(`${cat.items.length} εργαλεία`, `${cat.items.length} tools`) }, String(cat.items.length));
const door = cat => h("a", { class: "cat hud c-" + cat.id, href: "#c/" + cat.id }, icon(cat.icon), h("span", {}, h("strong", {}, cat.name), h("small", {}, cat.desc)), count(cat));

/* ---------- Το λογότυπο στο κέντρο ---------- */
// Η κίνηση είναι στο style.css, κάτω από το .play. Με το requestAnimationFrame περιμένει μέχρι να φαίνεται η καρτέλα.
// Παίζει μία φορά όταν ανοίγει το Veagle Core και ξανά αν πατήσεις τον αετό.
let eagle = null;
function emblem() {
  if (eagle) { eagle.classList.remove("play"); return eagle; }
  eagle = h("button", { class: "rings", type: "button", "aria-label": L("Το λογότυπο Veagle. Πάτα για να ξαναπετάξει.", "The Veagle logo. Press to make it fly again."), onclick: () => { eagle.classList.remove("play"); void eagle.offsetWidth; eagle.classList.add("play"); } });
  eagle.append(globe);
  fetch("hud.svg").then(r => r.text()).then(text => requestAnimationFrame(() => { eagle.append(document.importNode(new DOMParser().parseFromString(text, "image/svg+xml").documentElement, true)); eagle.classList.add("play"); })).catch(() => {});  // χωρίς αυτό λείπει μόνο η εικόνα
  return eagle;
}

/* ---------- Αρχική και κατηγορίες ---------- */
function home() {
  const me = ++view, out = h("div", { class: "out" }), said = h("p", { class: "hide", role: "status" });
  const mine = () => {
    const last = recent.filter(k => !stars.includes(k)).slice(0, 4), note = text => h("p", {}, text);
    out.replaceChildren(...[
      stars.length ? part(L("Τα δικά σου", "Yours"), note(L("Με το αστεράκι διαλέγεις τι μένει εδώ.", "The star decides what stays here.")), h("div", { class: "tiles" }, listed(stars).map(tile(mine))))
        : part(L("Για αρχή", "To begin with"), note(L("Πάτα το αστεράκι σε όσα χρησιμοποιείς, για να μένουν εδώ.", "Press the star on those you use, so they stay here.")), h("div", { class: "tiles" }, listed(FIRST).map(tile(mine)))),
      last.length ? part(L("Πρόσφατα", "Recent"), btn(L("Καθάρισέ τα", "Clear them"), async () => { await saveList("recent", []); recent = []; mine(); }, "small"), h("div", { class: "tiles" }, listed(last).map(tile(mine)))) : null].filter(Boolean));
  };
  const find = h("input", { type: "search", "aria-label": t("Αναζήτηση εργαλείου"), autocomplete: "off", spellcheck: "false", placeholder: L("Π.χ. κολλάει το ίντερνετ", "E.g. internet is slow"),
    oninput: () => {
      const q = find.value.trim(), hit = q ? seek(q) : [];
      said.textContent = !q ? "" : hit.length ? L(`Ταιριάζουν ${hit.length}`, `${hit.length} match`) : L("Δεν βρέθηκε κάτι", "Nothing found");
      if (!q) return mine();
      out.replaceChildren(part(hit.length ? L("Αυτά ταιριάζουν", "These match") : L("Δεν βρέθηκε κάτι", "Nothing found"), h("p", {}, hit.length ? L("Με Enter ανοίγει το πρώτο.", "Enter opens the first one.") : L("Δοκίμασε μια άλλη λέξη ή διάλεξε κατηγορία.", "Try another word or pick a category.")), h("div", { class: "lines" }, hit.map(row))));
    },
    onkeydown: e => { const hit = e.key === "Enter" && find.value.trim() && seek(find.value); if (hit && hit.length) location.hash = "#" + hit[0].key; } });
  mine();
  show(false, t("Αρχική"), h("div", { class: "cockpit" }, h("nav", { class: "side", "aria-label": L("Κατηγορίες", "Categories") }, CATALOG.slice(0, 4).map(door)),
    h("div", { class: "core" }, emblem(), h("h1", {}, t("Τι θέλεις να κάνεις;")), h("div", { class: "find" }, icon("search"), find), said),
    h("nav", { class: "side", "aria-label": L("Κι άλλες κατηγορίες", "More categories") }, CATALOG.slice(4).map(door))), BUS, out);
  dueSoon().then(due => { if (due && me === view) out.before(due); }).catch(() => {});  // η αρχική δουλεύει και χωρίς αυτό
}
const back = (href, text) => h("a", { class: "crumb", href }, "← " + text);
function categoryPage(cat) {
  view++;
  const all = listed(cat.items.map(i => i[0]));
  show(false, cat.name, h("div", { class: "c-" + cat.id }, back("#home", t("Αρχική")), h("h1", { class: "lit" }, icon(cat.icon), cat.name), h("p", { class: "lead" }, cat.desc)), part(L("Τα πιο συνηθισμένα", "Most used"), null, h("div", { class: "lines" }, all.slice(0, 4).map(row))),
    all.length > 4 && part(L("Τα υπόλοιπα", "The rest"), null, h("div", { class: "lines" }, all.slice(4).map(row))));
}

/* ---------- Σελίδα εφαρμογής ---------- */
function appPage(id) {
  const g = GUIDES[id], x = items().get("app/" + id); view++;
  show(true, g.title, heading(g.title, g.lead), h("div", { class: "box" }, h("img", { src: `icons/${id}.png`, alt: "", class: "appicon" }), h("div", {}, h("strong", {}, g.app ? L("Ανοίγει σε νέα καρτέλα", "Opens in a new tab") : L("Η σελίδα του είναι στο internet", "Its page is on the internet")), h("span", { class: "path" }, x.desc)),
    g.app ? btn(t("Άνοιξέ το"), () => launch(g.app), "red") : h("a", { class: "btn red", href: g.link.startsWith("https:") ? g.link : SITE + g.link + "/", target: "_blank", rel: "noopener noreferrer" }, t("Άνοιξε τη σελίδα του"))));
}

/* ---------- Οδηγίες στο πλάι ---------- */
// Τι γράφει η σελίδα που είναι ανοιχτή. Στην αρχική, στις κατηγορίες και στο ιστορικό δεν υπάρχουν οδηγίες.
function guideNow() {
  if (closed) return null;
  const [kind, id] = location.hash.slice(1).split("/");
  if (kind === "x") return EXTRAS[id];
  if (kind === "tool" || kind === "run") return wizard && wizard.tool.guide;
  return GUIDES[kind === "app" ? id : kind];
}
function guidePanel(g) {
  const list = (title, rows) => [h("h3", {}, title), h("ul", {}, rows.map(r => h("li", {}, r)))];
  // Σε στενό παράθυρο οι οδηγίες μπαίνουν πάνω, γι' αυτό εκεί ξεκινούν κλειστές.
  return h("aside", { class: "panel hud", "aria-label": t("Οδηγίες") }, h("details", { open: panelOpen && innerWidth > 1000 }, h("summary", { onclick: e => {
    if (innerWidth <= 1000) return;
    panelOpen = !e.currentTarget.parentNode.open; saveList("panel", panelOpen ? [] : ["closed"]).catch(() => {});
  } }, L("Πριν ξεκινήσεις", "Before you start")), h("div", {}, list(t("Τι θα χρειαστείς"), g.need), list(t("Τι θα συναντήσεις"), g.see), list(t("Καλό να ξέρεις"), g.know))));
}

"use strict";
const $ = id => document.getElementById(id);
const main = $("main");
const SITE = "https://ferelisvag.github.io/published/";
const ICONS = {
  photo: ["M4 8h3l2-3h6l2 3h3v11H4z", "M15.5 13a3.5 3.5 0 1 1-7 0 3.500 3.500 0 0 1 7 0"],
  resize: ["M4 14v6h6M20 10V4h-6M4 20l7-7M20 4l-7 7"],
  rename: ["M4 5h16v15H4zM4 10h16M8 3v4M16 3v4"],
  folder: ["M3 6h6l2 2h10v11H3z"],
  folders: ["M3 5h5l2 2h8v3M3 5v11h3", "M6 10h5l2 2h8v8H6z"],
  pin: ["M12 21s7-6.200 7-11a7 7 0 0 0-14 0c0 4.800 7 11 7 11z", "M9.500 10a2.500 2.500 0 1 0 5 0a2.500 2.500 0 0 0-5 0"],
  merge: ["M4 4h6v7H4zM14 4h6v7h-6z", "M7 11v3h10v-3M12 14v6M9.500 17.500L12 20l2.500-2.500"],
  split: ["M6 3h8l4 4v5H6zM6 16v5h12v-5", "M3 14h3M9 14h3M15 14h3M21 14h0"],
  pdf: ["M6 3h8l4 4v14H6zM14 3v4h4", "M8.500 17l2.500-4 2 2.500 1-1.300 2 2.800z"],
  tidy: ["M4 6h10M4 12h7M4 18h10", "M17 5v14M14.500 16.500L17 19l2.500-2.500"],
  text: ["M5 6V4h14v2M12 4v16M9 20h6"],
  shield: ["M12 3l7 3v5.500c0 4.500-3 7.500-7 9.500-4-2-7-5-7-9.500V6z", "M9 12l2.200 2.200L15.200 10"],
  twins: ["M8 8h12v12H8z", "M16 8V4H4v12h4"],
  pie: ["M12 3a9 9 0 1 0 9 9h-9z", "M15 3.500a9 9 0 0 1 5.500 5.500H15z"],
  bell: ["M6 17v-6a6 6 0 0 1 12 0v6l2 1.500H4z", "M10 21h4M12 3v2"],
  file: ["M6 3h8l4 4v14H6z", "M14 3v4h4"],
  arrow: ["M9 5l7 7-7 7"],
  gear: ["M4 7h9M17 7h3M4 17h3M11 17h9", "M13 7a2 2 0 1 0 4 0a2 2 0 0 0-4 0M7 17a2 2 0 1 0 4 0a2 2 0 0 0-4 0"],
  clock: ["M4 12a8 8 0 1 0 16 0a8 8 0 0 0-16 0", "M12 7.500V12l3 2"],
  sun: ["M8 12a4 4 0 1 0 8 0a4 4 0 0 0-8 0", "M12 3v2M12 19v2M3 12h2M19 12h2M5.600 5.600l1.500 1.500M16.900 16.900l1.500 1.500M5.600 18.400l1.500-1.500M16.900 7.100l1.500-1.500"],
  grid: ["M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z"],
  crop: ["M7 3v14h14", "M3 7h14v14"],
  badge: ["M5 4h14v16H5z", "M9.500 10a2.500 2.500 0 1 0 5 0a2.500 2.500 0 0 0-5 0M8 17c.600-2 2-3 4-3s3.400 1 4 3"],
  link: ["M10 14a4 4 0 0 0 6 .500l3-3a4 4 0 0 0-5.700-5.700l-1.500 1.500", "M14 10a4 4 0 0 0-6-.500l-3 3a4 4 0 0 0 5.700 5.700l1.500-1.500"],
  search: ["M4 10.500a6.500 6.500 0 1 0 13 0a6.500 6.500 0 0 0-13 0", "M15.500 15.500L20 20"],
  gauge: ["M4 18a9 9 0 1 1 16 0", "M12 14l4-5M10.500 14.500a1.500 1.500 0 1 0 3 0a1.500 1.500 0 0 0-3 0"],
  list: ["M9 6h11M9 12h11M9 18h11", "M4 6h1M4 12h1M4 18h1"],
  refresh: ["M20 11a8 8 0 0 0-14.500-3.500L4 9M4 4v5h5", "M4 13a8 8 0 0 0 14.500 3.500L20 15M20 20v-5h-5"],
  mouse: ["M7 9a5 5 0 0 1 10 0v6a5 5 0 0 1-10 0z", "M12 4v6M7 10.500h10"],
  usb: ["M8 10h8v7a4 4 0 0 1-8 0z", "M9.500 10V4h5v6M11.200 6.500v1M12.800 6.500v1"],
  keyboard: ["M3 6h18v12H3z", "M7 10h0M11 10h0M15 10h0M18 10h0M7 14h10"],
  globe: ["M4 12a8 8 0 1 0 16 0a8 8 0 0 0-16 0", "M4 12h16M12 4c-5 5-5 11 0 16M12 4c5 5 5 11 0 16"],
  power: ["M12 4v8", "M7 7a7.500 7.500 0 1 0 10 0"],
  phone: ["M8 3h8v18H8z", "M11 18h2"],
  wifi: ["M3 10a13 13 0 0 1 18 0M6 13.500a8.500 8.500 0 0 1 12 0M9 17a4 4 0 0 1 6 0", "M12 20h0"],
  qr: ["M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4z", "M14 14h2v2M20 14v3M14 20h3M20 20h0"],
  pause: ["M8.500 6v12M15.500 6v12"],
  play: ["M8 5.500v13l10.500-6.500z"],
  star: ["M12 3.500l2.600 5.400 5.900 .800-4.300 4.100 1.050 5.900L12 16.900l-5.250 2.800 1.050-5.900L3.500 9.700l5.900-.800z"],
  key: ["M4 15a4 4 0 1 0 8 0a4 4 0 0 0-8 0", "M11 12l8-8M16 7l3 3"]
};
// Προγράμματα που είναι μέσα στο Veagle Core.
const LOCAL = [
  ["pc-check", t("Έλεγχος υγείας"), t("Πλήρης έλεγχος με βαθμό και συμβουλές"), "VEAGLE PC Check"],
  ["eye", t("Τι κάνει τώρα"), t("Επεξεργαστής, μνήμη, δίκτυο ζωντανά"), "Veagle PC Pulse"],
  ["toolkit", t("Κάτι δεν πάει καλά"), t("Εργαλεία για δίκτυο, δίσκους και σφάλματα"), "Veagle Toolkit"]
];
const QUICK = [
  ["pie", t("Τι πιάνει χώρο"), t("Βρίσκει τους μεγάλους φακέλους και αρχεία"), "#space"],
  ["gear", t("Ρυθμίσεις των Windows"), t("Εκκίνηση, χώρος, ήχος, εκτυπωτές με ένα κλικ"), "#quick/windows"],
  ["clock", t("Κλείσιμο με χρονόμετρο"), t("Ο υπολογιστής σβήνει μόνος του σε όση ώρα θέλεις"), "#quick/timer"],
  ["sun", t("Μην κοιμάσαι"), t("Η οθόνη μένει ανοιχτή όσο το χρειάζεσαι"), "#quick/awake"],
  ["bell", t("Βοηθός στην μπάρα"), t("Σε ειδοποιεί για χώρο, Λήψεις και αντίγραφο"), "#agent"]
];
// Εφαρμογές που ανοίγουν τη σελίδα τους στο internet.
const APPS = [
  [t("Οι άλλες εφαρμογές σου"), "notes", t("Σημειώσεις"), t("Κείμενο, εικόνες και Print Screen"), "Veagle Notes"],
  [t("Οι άλλες εφαρμογές σου"), "bookmarks", t("Σελιδοδείκτες"), t("Καθάρισμα από διπλά και νεκρά links"), "Veagle Bookmark Manager"],
  [t("Οι άλλες εφαρμογές σου"), "argos", t("Κάμερες"), t("Όλες οι κάμερες σε μία οθόνη"), "Veagle Argos"],
  [t("Οι άλλες εφαρμογές σου"), "timeline", t("Πού έχω πάει"), t("Τα ταξίδια σου σε χάρτη, από το Google Maps"), "Veagle Timeline"],
  [t("Οι άλλες εφαρμογές σου"), "brokeometer", t("Βγαίνω τον μήνα;"), t("Έσοδα, έξοδα και τι περισσεύει"), "Veagle BrokeOMeter"],
  [t("Οι άλλες εφαρμογές σου"), "invest", t("Υπολογιστής επένδυσης"), t("Πόσο μεγαλώνουν τα χρήματα με τον ανατοκισμό"), "Veagle Investment Calculator"],
  [t("Οι άλλες εφαρμογές σου"), "handbook", t("Τεχνικό εγχειρίδιο"), t("Συντομεύσεις, εντολές, καλώδια και θύρες"), "Veagle Tech Handbook"]
];
let tools = [], wizard = null, running = false, view = 0, closed = false, exe = null;

// Όλα τα κείμενα μπαίνουν ως κείμενο, ποτέ ως HTML: ένα όνομα αρχείου δεν μπορεί να «τρέξει» κώδικα.
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (["checked", "disabled", "value", "max", "open"].includes(k)) el[k] = v;
    else el.setAttribute(k, v);
  }
  el.append(...kids.flat().filter(k => k !== null && k !== undefined && k !== false));
  return el;
}
function icon(name) {
  const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24"); svg.setAttribute("aria-hidden", "true");
  for (const d of ICONS[name] || ICONS.folder) { const p = document.createElementNS(ns, "path"); p.setAttribute("d", d); svg.append(p); }
  return svg;
}
async function api(name, data) {
  let res;
  try {
    res = await fetch("api/" + name, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data || {}) });
  } catch (e) {
    throw new Error(t("Το Veagle Core έχει κλείσει. ") + reopen());
  }
  const out = await res.json().catch(() => ({ error: t("Κάτι δεν πήγε καλά. ") + reopen() }));
  if (!res.ok) throw new Error(out.error);
  return out;
}
// Μετά την Έξοδο το εικονίδιο δίπλα στο ρολόι φεύγει, εκτός αν ο βοηθός είναι ανοιχτός.
function reopen(helper) {
  const cut = exe ? exe.lastIndexOf("\\") : 0;
  return t("Για να το ξανανοίξεις, κάνε ") + (helper ? t("κλικ στο εικονίδιο του βοηθού, δίπλα στο ρολόι, ή ") : "") + (exe ? t`διπλό κλικ στο αρχείο ${exe.slice(cut + 1)}, στον φάκελο ${exe.slice(0, cut)}.` : t("διπλό κλικ στο αρχείο VeagleCore.exe."));
}
function alertBox(text) {
  $("alert").replaceChildren(...(text ? [h("div", {}, h("span", {}, text), h("button", { class: "btn small", type: "button", onclick: () => alertBox() }, t("Εντάξει")))] : []));
}
// Εκτελεί μια ενέργεια κουμπιού: το κλειδώνει όσο τρέχει και δείχνει το σφάλμα αν αποτύχει.
const act = fn => async ev => {
  const b = ev.currentTarget; alertBox(); b.disabled = true;
  try { await fn(); } catch (e) { alertBox(e.message); } finally { b.disabled = false; }
};
const btn = (text, fn, cls) => h("button", { class: "btn " + (cls || ""), type: "button", onclick: act(fn) }, text);
function show(narrow, title, ...kids) {
  const guide = guideNow(), parts = kids.flat().filter(Boolean), tool = guide && items().get(location.hash.slice(1));
  main.className = guide ? "guided" : narrow ? "narrow" : "";
  main.replaceChildren(...(guide ? [h("div", { class: "page" }, tool && h("p", { class: "where" }, back("#c/" + tool.cat.id, tool.cat.name), location.hash.startsWith("#tool/") && h("strong", {}, tool.name)), parts), guidePanel(guide)] : parts));
  document.title = title + " · Veagle Core";
  const head = main.querySelector("h1");
  if (head) { head.tabIndex = -1; head.focus({ preventScroll: true }); }
  scrollTo(0, 0);
}
const heading = (name, p) => h("div", {}, h("h1", {}, name), p && h("p", { class: "lead" }, p));

/* ---------- Drag & drop ---------- */
// Ο browser δίνει μόνο ονόματα. Το πού βρίσκονται το βρίσκει το Veagle Core από τα ανοιχτά παράθυρα των Windows.
function dropZone(text, use) {
  const zone = h("div", { class: "drop" }, text);
  zone.use = use;
  return zone;
}
const dropTarget = ev => {
  const zones = main.querySelectorAll(".drop"), part = ev.target.closest && ev.target.closest("section");
  return zones.length === 1 ? zones[0] : part && part.querySelector(".drop");
};
const holds = ev => ev.dataTransfer && [...ev.dataTransfer.types].includes("Files");
let dragTimer = null;
const dragEnd = () => { clearTimeout(dragTimer); document.body.classList.remove("dragging"); main.querySelectorAll(".over").forEach(x => x.classList.remove("over")); };
addEventListener("dragover", ev => {
  if (!holds(ev)) return;
  ev.preventDefault();  // αλλιώς ο browser φεύγει από τη σελίδα και ανοίγει το αρχείο
  const zone = running || closed ? null : dropTarget(ev);
  ev.dataTransfer.dropEffect = zone ? "copy" : "none";
  dragEnd(); document.body.classList.add("dragging"); if (zone) zone.classList.add("over");
  dragTimer = setTimeout(dragEnd, 300);
});
addEventListener("drop", async ev => {
  if (!holds(ev)) return;
  ev.preventDefault(); dragEnd();
  const zone = running || closed ? null : dropTarget(ev);
  if (!zone) return;
  const items = [...ev.dataTransfer.items].filter(i => i.kind === "file").map(i => i.webkitGetAsEntry()).filter(Boolean).map(e => ({ name: e.name, dir: e.isDirectory }));
  alertBox(t("Ψάχνω πού βρίσκεται…"));
  try { const r = await api("drop", { items }); alertBox(); if (zone.isConnected) await zone.use(r); } catch (e) { alertBox(e.message); }
});
const oneFolder = r => { if (r.files.length) throw new Error(t("Αυτό είναι αρχείο. Σύρε έναν φάκελο.")); if (r.folders.length !== 1) throw new Error(t("Σύρε έναν φάκελο τη φορά.")); return r.folders[0]; };
const facts = rows => h("dl", {}, rows.map(([a, b]) => h("div", {}, h("dt", {}, a), h("dd", {}, b))));
const listBox = (title, items, open) => items.length ? h("details", { open }, h("summary", {}, `${title} (${items.length})`),
  h("ul", {}, items.map(i => h("li", {}, h("b", {}, i.name), ": " + i.why)))) : null;

const fold = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/ς/g, "σ");

/* ---------- Ο υπολογιστής μου ---------- */
async function launch(app) {
  alertBox(t("Ανοίγει σε νέα καρτέλα. Την πρώτη φορά θέλει μερικά δευτερόλεπτα."));
  const r = await api("launch", { app });
  alertBox();
  if (r.missing) return missingPwsh();
  if (location.hash === "#pc") await pcPage();
}
function missingPwsh() {
  view++;
  show(true, t("Λείπει το PowerShell 7"), heading(t("Χρειάζεται κάτι ακόμα, μία φορά"), t("Το Veagle Toolkit δουλεύει με το PowerShell 7, ένα δωρεάν πρόγραμμα της Microsoft που δεν υπάρχει σε αυτόν τον υπολογιστή.")),
    h("ol", { class: "todo" }, h("li", {}, t("Πάτα το κόκκινο κουμπί. Ανοίγει η σελίδα της Microsoft στο GitHub.")),
      h("li", {}, t("Στο τμήμα Assets κατέβασε το αρχείο που τελειώνει σε win-x64.msi.")), h("li", {}, t("Άνοιξέ το και πάτα Next μέχρι το τέλος.")), h("li", {}, t("Γύρνα εδώ και πάτα «Το έβαλα»."))),
    h("div", { class: "row" }, h("a", { class: "btn red", href: "https://github.com/PowerShell/PowerShell/releases/latest", target: "_blank", rel: "noopener noreferrer" }, t("Κατέβασε το PowerShell 7")),
      btn(t("Το έβαλα"), () => launch("toolkit")), h("a", { class: "btn", href: "#home" }, t("Αρχική"))));
}
async function pcPage() {
  const me = ++view, bars = {};
  const meter = (key, label) => { const value = h("strong", {}, "…"), bar = h("progress", { max: 100, value: 0, "aria-label": label }); bars[key] = { value, bar };
    return h("div", { class: "meter" }, h("div", { class: "count" }, h("span", {}, label), value), bar); };
  const health = h("div"), programs = LOCAL.slice(1).map(([id, name, desc, app]) => {
    const row = h("div", { class: "row" });
    return { id, row, box: h("div", { class: "box" }, h("img", { src: `icons/${id}.png`, alt: "", class: "appicon" }), h("div", {}, h("strong", {}, name), h("span", { class: "path" }, `${desc} · ${app}`)), row) };
  });
  let shown = "";
  const draw = s => {
    const key = JSON.stringify(s); if (key === shown) return; shown = key;
    const busy = s.state === "asking" || s.state === "running";
    health.replaceChildren(h("div", { class: "box" }, h("img", { src: "icons/pc-check.png", alt: "", class: "appicon" }),
      h("div", {}, h("strong", {}, t("Έλεγχος υγείας")), h("span", { class: "path" }, s.state === "asking" ? t("Τα Windows ζητούν άδεια. Πάτα Ναι για να ξεκινήσει.") : busy ? t("Τρέχει τώρα σε δικό του παράθυρο. Η αναφορά θα ανοίξει μόνη της.") : s.message || t("Διαβάζει μόνο, δεν αλλάζει τίποτα. Τα Windows θα ζητήσουν άδεια: πάτα Ναι.")),
        s.last && h("span", { class: "path" }, t("Τελευταία αναφορά: ") + s.last)),
      busy ? null : h("div", { class: "row" }, btn(t("Γρήγορος, 1 λεπτό"), async () => { await api("check", { quick: true }); await tick(); }, "red"),
        btn(t("Πλήρης, 3 έως 5 λεπτά"), async () => { await api("check", { quick: false }); await tick(); }), s.last && btn(t("Δες την αναφορά"), () => api("report")))));
    for (const p of programs) p.row.replaceChildren(btn(t("Άνοιγμα"), () => launch(p.id)), ...(s.open.includes(p.id) ? [btn(t("Κλείσιμο"), async () => { await api("close", { app: p.id }); await tick(); })] : []));
  };
  const tick = async () => { const s = await api("pc"); if (me === view) draw(s); };
  const first = await api("pc");
  if (me !== view) return;
  draw(first);
  show(false, t("Ο υπολογιστής μου"), heading(t("Ο υπολογιστής μου"), t("Δες πώς είναι τώρα ή κάνε έναν έλεγχο.")),
    h("div", { class: "meters" }, meter("cpu", t("Επεξεργαστής")), meter("ram", t("Μνήμη")), meter("disk", t("Δίσκος"))),
    health, programs.map(p => p.box), h("p", { class: "lead" }, t("Τα δύο τελευταία μένουν ανοιχτά μέχρι να πατήσεις Έξοδος, εδώ ή στο εικονίδιο δίπλα στο ρολόι. Όσα εργαλεία του Toolkit γράφουν admin δουλεύουν μόνο από το ξεχωριστό VEAGLE-Admin.")));
  for (;;) {
    try {
      const m = await api("meters");
      if (me !== view) return;
      for (const k of ["cpu", "ram", "disk"]) { bars[k].bar.value = m[k]; bars[k].value.textContent = m[k] + "%" + (k === "disk" ? t`, ελεύθερα ${m.free} GB` : ""); }
      await tick();
    } catch (e) { if (me === view && !closed) alertBox(e.message); return; }
    await new Promise(r => setTimeout(r, 2500));
    if (me !== view) return;
  }
}

/* ---------- Γρήγορες κινήσεις ---------- */
async function quickPage(part) {
  const me = ++view, first = await api("quick");
  if (me !== view) return;
  const timer = h("section", {}), awake = h("section", {}), pages = h("section", {}, h("h2", {}, t("Ρυθμίσεις των Windows")), h("p", { class: "lead" }, t("Ανοίγει το σωστό παράθυρο των Windows. Εκεί αποφασίζεις εσύ αν θα αλλάξεις κάτι.")),
    h("div", { class: "grid" }, first.windows.map(x => h("button", { class: "card", type: "button", onclick: act(() => api("windows", { id: x.id })) }, h("span", {}, h("strong", {}, x.name), h("span", {}, x.help))))));
  const minutes = h("input", { type: "number", min: 1, max: "720", value: 60 });
  const tick = async () => { const s = await api("quick"); if (me === view) draw(s); };
  const start = n => async () => { await api("shutdown", { minutes: n() }); await tick(); };
  let mode = "", held = false;
  const left = h("strong");
  const draw = s => {
    held = s.left !== null;
    if (s.left !== null) left.textContent = s.left ? t`Κλείνει σε ${Math.floor(s.left / 3600) ? Math.floor(s.left / 3600) + t(" ώρες και ") : ""}${Math.floor(s.left % 3600 / 60)} λεπτά και ${s.left % 60} δευτερόλεπτα` : t("Περιμένω να τελειώσει η εργασία που τρέχει");
    const now = [s.left !== null, s.awake, s.message].join(); if (now === mode) return; mode = now;
    timer.replaceChildren(h("h2", {}, t("Κλείσιμο με χρονόμετρο")), s.left !== null
      ? h("div", { class: "box" }, icon("clock"), h("div", {}, left, h("span", { class: "path" }, t("Αποθήκευσε ό,τι έχεις ανοιχτό. Συνεχίζει κι αν κλείσεις αυτή τη σελίδα. Ακυρώνεται με την Έξοδο."))), h("div", { class: "row" }, btn(t("Ακύρωση"), async () => { await api("shutdown", { cancel: true }); await tick(); }, "red")))
      : h("div", { class: "box" }, icon("clock"), h("div", {}, h("strong", {}, t("Σε πόση ώρα να κλείσει;")), h("span", { class: "path" }, s.message || t("Αν κάποιο πρόγραμμα έχει κάτι που δεν αποθηκεύτηκε, τα Windows θα ρωτήσουν πρώτα."))),
        h("div", { class: "row" }, btn(t("30 λεπτά"), start(() => 30)), btn(t("1 ώρα"), start(() => 60)), btn(t("2 ώρες"), start(() => 120))),
        h("div", { class: "row" }, h("label", { class: "num" }, t("Δικά μου λεπτά"), minutes), btn(t("Ξεκίνα"), start(() => Number(minutes.value))))));
    awake.replaceChildren(h("h2", {}, t("Μην κοιμάσαι")), h("div", { class: "box" }, icon("sun"), h("div", {}, h("strong", {}, s.awake ? t("Η οθόνη μένει ανοιχτή") : t("Κράτα την οθόνη ανοιχτή")),
      h("span", { class: "path" }, s.awake ? t("Συνεχίζει κι αν κλείσεις αυτή τη σελίδα. Σταματά με την Έξοδο.") : t("Για ταινία, παρουσίαση ή μεγάλη λήψη. Δεν αλλάζει τις ρυθμίσεις σου."))),
      h("div", { class: "row" }, btn(s.awake ? t("Σταμάτα το") : t("Ξεκίνα"), async () => { await api("awake", { on: !s.awake }); await tick(); }, s.awake ? "red" : ""))));
  };
  draw(first);
  show(false, t("Γρήγορες κινήσεις"), heading(t("Γρήγορες κινήσεις"), t("Όσα ψάχνεις συχνά στα Windows, με ένα κλικ.")), ({ windows: [pages, timer, awake], awake: [awake, timer, pages] })[part] || [timer, awake, pages]);
  while (me === view && !closed) {
    await new Promise(r => setTimeout(r, 1000));
    if (me !== view || !held) continue;
    try { await tick(); } catch (e) { if (me === view && !closed) alertBox(e.message); return; }
  }
}

/* ---------- Οδηγός ---------- */
const STEPS = [t("Φάκελος"), t("Ρυθμίσεις"), t("Προεπισκόπηση"), t("Εκτέλεση"), t("Τέλος")];
const steps = n => h("ol", { class: "steps", "aria-label": t("Βήματα") }, STEPS.map((s, i) =>
  h("li", { class: i + 1 < n ? "past" : i + 1 === n ? "now" : "", "aria-current": i + 1 === n && "step" }, `${i + 1}. ${s}`)));

async function stepFolder() {
  const w = wizard, me = ++view;
  let count = null;
  if (w.folder) {
    const r = await api("scan", { tool: w.tool.id, folder: w.folder });
    count = r.count;
    if (r.names && String(r.names) !== String(w.names)) {  // νέος φάκελος: όλα επιλεγμένα ή το πρώτο
      w.names = r.names; w.order = [...r.names];
      for (const s of w.tool.settings) if (s.type === "files") w.options[s.id] = s.multi ? [...r.names] : r.names.slice(0, 1);
    }
  }
  if (me !== view) return;
  // Αν έσυρε αρχεία αντί για φάκελο, είναι ήδη τσεκαρισμένα εκεί που διαλέγεις αρχεία.
  const list = w.tool.settings.find(s => s.type === "files"), hit = list && w.dropped && w.names ? w.names.filter(n => w.dropped.includes(n)) : [];
  if (hit.length) w.options[list.id] = list.multi ? hit : hit.slice(0, 1);
  const note = !w.dropped || !count ? null : !list ? t("Έσυρες αρχεία. Η δουλειά γίνεται σε όλο τον φάκελό τους: στην προεπισκόπηση θα δεις ποια πιάνει.") : hit.length ? t("Όσα έσυρες είναι ήδη διαλεγμένα στο επόμενο βήμα.") : null;
  w.dropped = null;
  const pick = async () => {
    const r = await api("pick", { title: w.tool.ask, from: w.folder });
    if (r.folder && wizard === w) { w.folder = r.folder; await stepFolder(); }
  };
  show(true, w.tool.name, steps(1), heading(w.tool.ask, t("Θα ανοίξει το γνωστό παράθυρο των Windows. Αν δεν το βλέπεις, κοίταξε πίσω από τον browser.")),
    w.folder && h("div", { class: "box" }, icon("folder"), h("div", {}, h("strong", {}, w.folder.split(/[\\/]/).filter(Boolean).pop()), h("span", { class: "path" }, w.folder)), btn(t("Άλλαξε φάκελο"), pick)),
    w.folder && h("p", { class: "lead" }, count ? t`Βρέθηκαν ${count} ${w.tool.found} σε αυτόν τον φάκελο. Οι υποφάκελοι δεν μετράνε.` : t`Δεν βρέθηκαν ${w.tool.found} σε αυτόν τον φάκελο. Διάλεξε άλλον.`),
    note && h("p", { class: "warn" }, note),
    dropZone(w.folder ? t("Ή σύρε εδώ άλλον φάκελο.") : [icon("folders"), h("strong", {}, t("Σύρε εδώ τον φάκελο ή τα αρχεία")), h("p", {}, t("από ένα παράθυρο των Windows, ή διάλεξέ τον εσύ")), btn(t("Διάλεξε φάκελο"), pick, "red")], async r => {
      if (r.folders.length !== 1) throw new Error(t("Σύρε έναν φάκελο τη φορά."));
      if (wizard === w) { w.folder = r.folders[0]; w.dropped = r.files.length ? r.files : null; await stepFolder(); } }),
    h("div", { class: "row ends" }, h("a", { class: "btn", href: "#home" }, t("Πίσω στην αρχική")),
      count && btn(t("Συνέχεια"), stepSettings, "red")));
}
// Λίστα αρχείων: τσεκάρεις ποια μπαίνουν και τα βάζεις στη σειρά με τα βελάκια.
function fileList(w, s) {
  const picked = new Set(w.options[s.id]), box = h("fieldset", {});
  const save = () => { w.options[s.id] = w.order.filter(n => picked.has(n)); };
  const draw = focus => {
    const list = h("ul", { class: "files" }, w.order.map((name, i) => {
      const move = (to, sign, label) => h("button", { class: "btn small", type: "button", "aria-label": `${label}: ${name}`, disabled: to < 0 || to >= w.order.length,
        onclick: () => { w.order.splice(i, 1); w.order.splice(to, 0, name); save(); draw([to, sign]); } }, sign);
      return h("li", {}, h("label", {}, h("input", { type: s.multi ? "checkbox" : "radio", name: s.id, checked: picked.has(name),
        onchange: e => { if (!s.multi) picked.clear(); e.target.checked ? picked.add(name) : picked.delete(name); save(); } }), h("span", {}, name)),
        s.multi && [move(i - 1, "↑", t("Πιο πάνω")), move(i + 1, "↓", t("Πιο κάτω"))]);
    }));
    const old = box.querySelector("ul"), top = old ? old.scrollTop : 0;
    box.replaceChildren(h("legend", {}, s.label), ...(s.multi && w.order.length > 2 ? [h("div", { class: "row" },
      h("button", { class: "btn small", type: "button", onclick: () => { w.order.forEach(n => picked.add(n)); save(); draw(); } }, t("Διάλεξε όλα")),
      h("button", { class: "btn small", type: "button", onclick: () => { picked.clear(); save(); draw(); } }, t("Κανένα")))] : []), list);
    list.scrollTop = top;
    if (focus) {
      const row = list.children[focus[0]], b = [...row.querySelectorAll("button")];
      (b.find(x => x.textContent === focus[1] && !x.disabled) || b.find(x => !x.disabled)).focus();
    }
  };
  draw();
  return box;
}
async function stepSettings() {
  const w = wizard, form = h("div", {}); view++;
  form.style.cssText = "display:flex;flex-direction:column;gap:26px";
  const draw = () => form.replaceChildren(...w.tool.settings.filter(s => (!s.show || Object.entries(s.show).every(([k, v]) => w.options[k] === v)) && !(s.hide && Object.entries(s.hide).some(([k, v]) => w.options[k] === v))).map(s =>
    s.type === "files" ? fileList(w, s) :
    s.type === "text" ? h("label", { class: "num" }, s.label, h("input", { type: "text", maxlength: String(s.max), autocomplete: "off", spellcheck: "false", value: w.options[s.id], oninput: e => { w.options[s.id] = e.target.value; } })) :
    s.type === "choice" ? h("fieldset", {}, h("legend", {}, s.label), s.options.map(o => h("label", { class: "opt" },
      h("input", { type: "radio", name: s.id, value: o.value, checked: w.options[s.id] === o.value, onchange: () => { w.options[s.id] = o.value; if (w.tool.settings.some(x => x.show || x.hide)) { draw(); form.querySelector(`input[name="${s.id}"]:checked`).focus(); } } }),
      h("span", {}, h("strong", {}, o.label), h("span", {}, o.help)))))
      : h("label", { class: "num" }, t`${s.label} (από ${s.min} έως ${s.max})`, h("input", { type: "number", min: s.min, max: String(s.max), value: w.options[s.id], oninput: e => { w.options[s.id] = e.target.value; } }))));
  draw();
  show(true, w.tool.name, steps(2), heading(t("Πώς το θέλεις;"), t("Οι έτοιμες επιλογές είναι οι πιο ασφαλείς. Αν δεν είσαι σίγουρος, άφησέ τες έτσι.")), form,
    h("div", { class: "row ends" }, btn(t("Πίσω"), stepFolder), btn(t("Δες τι θα γίνει"), stepPreview, "red")));
}
async function stepPreview() {
  const w = wizard, me = ++view;
  const wait = setTimeout(() => me === view && alertBox(t("Διαβάζω τα αρχεία. Αν είναι πολλά, θέλει λίγη ώρα.")), 1500);
  let p;
  try { p = await api("preview", { tool: w.tool.id, folder: w.folder, options: w.options }); } finally { clearTimeout(wait); }
  if (me !== view) return;
  alertBox();
  showPreview(w, p, steps(3), stepSettings);
}
function showPreview(w, p, top, back) {
  const go = btn(p.run_label, async () => { await api("run", { plan: p.plan, confirmed: !p.confirm || check.checked }); watchJob(w); }, "red");
  const check = h("input", { type: "checkbox", onchange: () => { go.disabled = !check.checked; } });
  go.disabled = !!p.confirm;
  show(true, w.tool.name, top, p.count ? heading(t("Δες τι θα γίνει"), t("Δεν έχει αλλάξει τίποτα ακόμα.")) : p.empty ? heading(...p.empty) : heading(t("Δεν χρειάζεται να γίνει κάτι"), t("Όλα τα αρχεία του φακέλου προσπεράστηκαν. Δες παρακάτω γιατί.")),
    p.count ? facts(p.summary) : null, p.count ? p.warnings.map(t => h("p", { class: "warn" }, t)) : null,
    p.table && p.count ? h("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": t("Λίστα αρχείων") }, h("table", {}, h("thead", {}, h("tr", {}, p.table.heads.map(t => h("th", { scope: "col" }, t)))),
      h("tbody", {}, p.table.rows.map(r => h("tr", {}, r.cells.map((c, i) => h("td", { class: r.warn && i === r.cells.length - 1 && "bad" }, c))))))) : null,
    listBox(t("Θα προσπεραστούν"), p.skipped, !p.count),
    p.count && p.confirm ? h("label", { class: "warn" }, check, h("span", {}, h("strong", {}, p.confirm.title), h("br"), p.confirm.text)) : null,
    h("div", { class: "row ends" }, btn(t("Πίσω"), back), p.count ? go : h("a", { class: "btn", href: "#home" }, t("Αρχική"))));
}
async function watchJob(w) {
  const me = ++view; running = true;
  const tool = w ? w.tool : null;
  const bar = h("progress", { max: 1, value: 0, "aria-label": t("Πρόοδος") }), count = h("strong"), name = h("span"), info = h("p", { class: "lead" });
  const stop = h("button", { class: "btn", type: "button", onclick: async () => { stop.disabled = true; info.textContent = t("Σταματάω μόλις τελειώσει αυτό το αρχείο…"); try { await api("cancel"); } catch (e) { alertBox(e.message); } } }, t("Ακύρωση"));
  info.textContent = t("Αν πατήσεις Ακύρωση, ό,τι έγινε μένει και τα υπόλοιπα αρχεία δεν πειράζονται.");
  show(true, t("Σε εξέλιξη"), steps(4), heading(tool ? tool.verb : t("Η εργασία συνεχίζεται"), t("Μπορείς να συνεχίσεις τη δουλειά σου. Μην κλείσεις αυτή τη σελίδα.")),
    h("div", {}, h("div", { class: "count" }, count, name), bar), info, h("div", { class: "row" }, stop));
  for (;;) {
    let j;
    try { j = await api("job"); } catch (e) { running = false; alertBox(e.message); return; }
    if (me !== view) return;
    bar.max = j.total || 1; bar.value = j.index || 0; count.textContent = t`${j.index || 0} από ${j.total || 0}`; name.textContent = j.current || "";
    if (j.finished) { running = false; if (j.none) { location.hash = "#home"; return; } return stepDone(j); }
    await new Promise(r => setTimeout(r, 400));
  }
}
function stepDone(j) {
  const c = j.counts, bad = j.error || c.failed;
  const title = j.error ? t("Δεν ολοκληρώθηκε") : j.cancelled ? t("Σταμάτησε") : c.failed ? t("Τελείωσε, με μερικά λάθη") : t("Έτοιμο");
  const next = j.next && tools.find(t => t.id === j.next);
  show(true, title, steps(5), heading(title, j.error || (bad ? t("Όσα απέτυχαν έμειναν όπως ήταν. Δες παρακάτω ποια είναι.") : j.cancelled ? t("Ό,τι έγινε μένει. Τα υπόλοιπα αρχεία δεν πειράχτηκαν.") : t("Όλα πήγαν καλά."))),
    facts([[t("Έγιναν"), String(c.done)], [t("Προσπεράστηκαν"), String(c.skipped)], [t("Απέτυχαν"), String(c.failed)]]),
    j.notes.map(t => h("p", { class: "warn" }, t)), listBox(t("Απέτυχαν"), j.failed, true), listBox(t("Προσπεράστηκαν"), j.skipped),
    h("div", { class: "row" }, c.done ? btn(t("Άνοιξε τον φάκελο"), () => api("open", { folder: j.open }), "red") : null,
      j.undo ? btn(t("Αναίρεση"), async () => { const r = await api("undo", { id: j.history_id }); show(true, t("Αναιρέθηκε"), heading(t("Αναιρέθηκε"), r.result), h("div", { class: "row" }, h("a", { class: "btn red", href: "#home" }, t("Αρχική")))); }) : null,
      next && c.done ? btn(t("Βάλε ημερομηνία στα ονόματα"), () => { wizard = fresh(next, j.open); history.pushState(null, "", "#tool/" + next.id); return stepFolder(); }) : null,
      h("a", { class: "btn", href: "#home" }, t("Αρχική"))));
}
const fresh = (tool, folder) => ({ tool, folder: folder || null, options: Object.fromEntries(tool.settings.map(s => [s.id, s.default])) });

/* ---------- Αντίγραφο ασφαλείας ---------- */
const ago = iso => {
  if (!iso) return t("Δεν έχει γίνει ακόμα");
  const day = d => new Date(d.getFullYear(), d.getMonth(), d.getDate()), days = Math.round((day(new Date()) - day(new Date(iso))) / 864e5);
  return t("Τελευταία φορά: ") + (days <= 0 ? t("σήμερα") : days === 1 ? t("χθες") : t`πριν ${days} ημέρες`);
};
async function backupPage() {
  const me = ++view, { sets, known } = await api("backups");
  if (me !== view) return;
  if (!sets.length) return backupNew(known, { sources: [], dest: null });
  const tool = tools.find(t => t.id === "backup");
  const check = s => async () => {
    const mine = ++view;
    const wait = setTimeout(() => mine === view && alertBox(t("Συγκρίνω τα αρχεία. Αν είναι πολλά, θέλει λίγα λεπτά.")), 1500);
    let p;
    try { p = await api("backup_preview", { id: s.id }); } finally { clearTimeout(wait); }
    if (mine !== view) return;
    alertBox(); showPreview({ tool }, p, null, backupPage);
  };
  show(true, t("Αντίγραφο ασφαλείας"), heading(t("Αντίγραφο ασφαλείας"), t("Αντιγράφονται μόνο τα νέα και όσα άλλαξαν. Δεν σβήνεται ποτέ τίποτα.")),
    sets.map(s => h("section", {}, h("div", { class: "box" }, icon("shield"), h("div", {}, h("strong", {}, ago(s.last)), s.result && h("span", { class: "path" }, s.result),
      h("span", { class: "path" }, t("Από: ") + s.sources.join(", ")), h("span", { class: "path" }, t`Προς: ${s.dest}${s.disk ? ` (${s.disk})` : ""}`),
      !s.here && h("span", { class: "path" }, t("Ο προορισμός δεν είναι συνδεδεμένος τώρα.")))),
      h("div", { class: "row" }, btn(t("Ενημέρωσε το αντίγραφο"), check(s), "red"), btn(t("Άνοιξε το αντίγραφο"), () => api("backup_open", { id: s.id })),
        btn(t("Βγάλ' το από τη λίστα"), async () => { if (confirm(t("Να φύγει από τη λίστα; Τα αρχεία που αντιγράφηκαν μένουν εκεί που είναι."))) { await api("backup_remove", { id: s.id }); await backupPage(); } })))),
    h("div", { class: "row ends" }, h("a", { class: "btn", href: "#home" }, t("Αρχική")), btn(t("Νέο αντίγραφο"), () => backupNew(known, { sources: [], dest: null }, true))));
}
function backupNew(known, d, back) {
  view++;
  const again = () => backupNew(known, d, back);
  const add = path => { if (path && !d.sources.includes(path)) d.sources.push(path); again(); };
  show(true, t("Νέο αντίγραφο ασφαλείας"), heading(t("Νέο αντίγραφο ασφαλείας"), t("Αν χαλάσει ο υπολογιστής ή σβήσεις κάτι κατά λάθος, θα το έχεις και αλλού.")),
    h("section", {}, h("h2", {}, t("1. Τι θέλεις να φυλάξεις")),
      d.sources.length ? h("ul", { class: "files" }, d.sources.map(p => h("li", {}, h("label", {}, h("span", {}, p)), h("button", { class: "btn small wide", type: "button", "aria-label": t("Βγάλε: ") + p, onclick: () => { d.sources = d.sources.filter(x => x !== p); again(); } }, t("Βγάλε"))))) : h("p", { class: "lead" }, t("Πάτα ό,τι σε ενδιαφέρει. Μπορείς να βάλεις πολλά.")),
      h("div", { class: "row" }, known.map(k => btn("+ " + k.name, async () => add((await api("backup_known", { id: k.id })).folder), "small")),
        btn(t("+ Άλλος φάκελος"), async () => { const r = await api("pick", { title: t("Ποιον φάκελο να φυλάξω;") }); add(r.folder); }, "small")),
      dropZone(t("Ή σύρε εδώ όσους φακέλους θέλεις να φυλάξεις."), async r => { if (r.files.length) throw new Error(t("Σύρε φακέλους, όχι αρχεία.")); for (const p of r.folders) if (!d.sources.includes(p)) d.sources.push(p); again(); })),
    h("section", {}, h("h2", {}, t("2. Πού θα πάει το αντίγραφο")),
      h("p", { class: "lead" }, t("Το πιο ασφαλές είναι ένας εξωτερικός δίσκος ή ένας δίσκος δικτύου (NAS).")),
      h("div", { class: "box" }, icon("folder"), h("div", {}, h("strong", {}, d.dest || t("Δεν διάλεξες ακόμα"))), btn(d.dest ? t("Άλλαξέ το") : t("Διάλεξε δίσκο ή φάκελο"), async () => { const r = await api("pick", { title: t("Πού να πάει το αντίγραφο;"), from: d.dest }); if (r.folder) d.dest = r.folder; again(); })),
      dropZone(t("Ή σύρε εδώ τον φάκελο που θα δεχτεί το αντίγραφο."), async r => { d.dest = oneFolder(r); again(); })),
    h("div", { class: "row ends" }, back ? btn(t("Πίσω"), backupPage) : h("a", { class: "btn", href: "#home" }, t("Αρχική")),
      btn(t("Αποθήκευση"), async () => { await api("backup_save", d); await backupPage(); }, "red")));
}

/* ---------- Τι πιάνει χώρο ---------- */
const bytes = n => { let i = 0; while (n >= 1024 && i < 4) { n /= 1024; i++; } return n.toLocaleString(LOCALE, { maximumFractionDigits: !i || n >= 100 ? 0 : n < 10 ? 2 : 1 }) + " " + ["bytes", "KB", "MB", "GB", "TB"][i]; };
const many = n => n === 1 ? t("1 αρχείο") : n.toLocaleString(LOCALE) + t(" αρχεία");
async function spacePage(again) {
  const me = ++view, s = await api("space");
  if (me !== view) return;
  if (s.scan && !s.scan.finished) return spaceWait();
  if (s.scan && !again && !s.scan.cancelled && !s.scan.error) return spaceView();
  const start = path => async () => { await api("space_start", { path }); await spaceWait(); };
  show(true, t("Τι πιάνει χώρο"), heading(t("Τι πιάνει χώρο;"), t("Διάλεξε δίσκο ή φάκελο. Μόνο μετράω, δεν σβήνω και δεν αλλάζω τίποτα.")),
    s.scan && s.scan.error && h("p", { class: "warn" }, s.scan.error),
    s.drives.map(d => h("div", { class: "box" }, icon("pie"), h("div", {}, h("strong", {}, t("Δίσκος ") + d.path.slice(0, 2)), h("span", { class: "path" }, t`Ελεύθερα ${bytes(d.free)} από ${bytes(d.total)}`),
      h("progress", { max: 100, value: d.total ? 100 - 100 * d.free / d.total : 0, "aria-label": t("Πόσο γεμάτος είναι ο δίσκος ") + d.path.slice(0, 2) })), h("div", { class: "row" }, btn(t("Μέτρησέ τον"), start(d.path))))),
    dropZone(t("Ή σύρε εδώ έναν φάκελο."), r => start(oneFolder(r))()),
    h("div", { class: "row ends" }, h("a", { class: "btn", href: "#home" }, t("Αρχική")), btn(t("Διάλεξε φάκελο"), async () => { const r = await api("pick", { title: t("Ποιον φάκελο να μετρήσω;") }); if (r.folder) await start(r.folder)(); }, "red")));
}
async function spaceWait() {
  const me = ++view, count = h("strong"), name = h("span", { class: "path" });
  show(true, t("Μετράω"), heading(t("Μετράω…"), t("Ένας ολόκληρος δίσκος μπορεί να θέλει λίγα λεπτά.")), h("div", { class: "box" }, icon("pie"), h("div", { "aria-live": "off" }, count, name)),
    h("div", { class: "row" }, btn(t("Ακύρωση"), async () => { await api("space_cancel"); await spacePage(true); })));
  for (;;) {
    const { scan } = await api("space");
    if (me !== view) return;
    if (scan.finished) return scan.error || scan.cancelled ? spacePage(true) : spaceView();
    count.textContent = `${many(scan.files)}, ${bytes(scan.bytes)}`; name.textContent = scan.current;
    await new Promise(r => setTimeout(r, 500));
    if (me !== view) return;
  }
}
const percent = (n, all) => all ? (100 * n / all).toLocaleString(LOCALE, { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + "%" : "";
const day = s => s > 0 ? new Date(s * 1000).toLocaleDateString(LOCALE, { day: "2-digit", month: "2-digit", year: "numeric" }) : "";
async function spaceView() {
  const me = ++view, v = await api("space_top"), all = v.drive ? v.drive.total : v.bytes, body = h("tbody", {});
  if (me !== view) return;
  const reveal = path => api("space_show", { path });
  // Μία γραμμή του δέντρου. Το ποσοστό είναι πάντα μέσα στον φάκελο που την περιέχει.
  const line = (r, depth, whole) => {
    const tr = h("tr", { role: "row", "aria-level": String(depth + 1), tabindex: "-1", "aria-expanded": r.dir ? "false" : null, class: r.dir ? "" : r.path ? "file" : "free" },
      h("td", { role: "gridcell" }, h("div", { class: "name" }, r.dir ? h("button", { class: "open", type: "button", tabindex: "-1", "aria-label": t("Δες μέσα: ") + r.name, onclick: act(() => toggle(tr)) }, icon("arrow")) : h("span", { class: "leaf" }), icon(r.dir ? "folder" : r.path ? "file" : "pie"), h("span", {}, r.name))),
      h("td", { role: "gridcell", class: "bar" }, h("progress", { max: whole || 1, value: r.bytes, "aria-hidden": "true" })), h("td", { role: "gridcell", class: "n" }, percent(r.bytes, whole)), h("td", { role: "gridcell", class: "n" }, bytes(r.bytes)),
      h("td", { role: "gridcell", class: "n cnt" }, r.dir ? r.files.toLocaleString(LOCALE) : ""), h("td", { role: "gridcell", class: "n when" }, day(r.when)),
      h("td", { role: "gridcell" }, r.path && h("button", { class: "btn small", type: "button", tabindex: "-1", "aria-label": t("Δείξε στα Windows: ") + r.name, onclick: act(() => reveal(r.path)) }, t("Δείξε"))));
    tr.querySelector(".name").style.setProperty("--d", depth);
    tr.node = { ...r, depth };
    return tr;
  };
  const under = tr => { const out = []; for (let x = tr.nextElementSibling; x && x.node.depth > tr.node.depth; x = x.nextElementSibling) out.push(x); return out; };
  const load = async (tr, start, after) => {
    const n = tr.node, r = await api("space_rows", { path: n.path, start }), rows = r.rows.map(x => line(x, n.depth + 1, n.whole || n.bytes));
    if (n.extra && !start) for (const x of n.extra) { const at = rows.findIndex(y => y.node.bytes < x.bytes); rows.splice(at < 0 ? rows.length : at, 0, line(x, n.depth + 1, n.whole)); }
    if (r.left) {
      const more = h("tr", { role: "row", "aria-level": String(n.depth + 2), tabindex: "-1" }, h("td", { role: "gridcell", colspan: "7" }, h("div", { class: "name" }, h("span", { class: "leaf" }),
        h("button", { class: "btn small", type: "button", tabindex: "-1", onclick: act(async () => { const first = await load(tr, start + r.rows.length, more); more.remove(); focusRow(first); }) }, t`Δείξε κι άλλα (μένουν ${r.left.toLocaleString(LOCALE)})`))));
      more.querySelector(".name").style.setProperty("--d", n.depth + 1); more.node = { depth: n.depth + 1 }; rows.push(more);
    }
    if (!rows.length) { const none = h("tr", { role: "row", "aria-level": String(n.depth + 2), tabindex: "-1" }, h("td", { role: "gridcell", colspan: "7" }, h("div", { class: "name" }, h("span", { class: "leaf" }), h("span", {}, t("Άδειος φάκελος"))))); none.querySelector(".name").style.setProperty("--d", n.depth + 1); none.node = { depth: n.depth + 1 }; rows.push(none); }
    if (tr.parentNode && tr.getAttribute("aria-expanded") === "true") after.after(...rows);
    return rows[0];
  };
  const toggle = async tr => {
    if (tr.getAttribute("aria-expanded") === "true") { under(tr).forEach(x => x.remove()); tr.setAttribute("aria-expanded", "false"); return; }
    tr.setAttribute("aria-expanded", "true");
    try { await load(tr, 0, tr); } catch (e) { tr.setAttribute("aria-expanded", "false"); throw e; }
  };
  const focusRow = tr => { if (!tr) return; for (const x of body.querySelectorAll('tr[tabindex="0"]')) x.tabIndex = -1; tr.tabIndex = 0; tr.focus(); };
  body.addEventListener("click", ev => { const tr = ev.target.closest("tr"); if (tr && !ev.target.closest("button")) focusRow(tr); });
  body.addEventListener("dblclick", ev => { const tr = ev.target.closest("tr"); if (tr && tr.node.dir && !ev.target.closest("button")) toggle(tr).catch(e => alertBox(e.message)); });
  body.addEventListener("keydown", ev => {
    const tr = ev.target.closest("tr"), open = tr.getAttribute("aria-expanded");
    if (ev.target !== tr) return;
    let go = null;
    if (ev.key === "ArrowDown") go = () => focusRow(tr.nextElementSibling);
    else if (ev.key === "ArrowUp") go = () => focusRow(tr.previousElementSibling);
    else if (ev.key === "Home") go = () => focusRow(body.firstElementChild);
    else if (ev.key === "End") go = () => focusRow(body.lastElementChild);
    else if (ev.key === "ArrowRight") go = () => open === "false" ? toggle(tr) : open === "true" && focusRow(tr.nextElementSibling);
    else if (ev.key === "ArrowLeft") go = () => { if (open === "true") return toggle(tr); let x = tr.previousElementSibling; while (x && x.node.depth >= tr.node.depth) x = x.previousElementSibling; focusRow(x); };
    else if (ev.key === "Enter") go = () => tr.node.path ? reveal(tr.node.path) : tr.querySelector("button") && tr.querySelector("button").click();
    if (go) { ev.preventDefault(); Promise.resolve(go()).catch(e => alertBox(e.message)); }
  });
  const root = line({ path: v.root, name: v.root, dir: true, bytes: all, files: v.files, when: v.when }, 0, all);
  root.node.whole = all; root.tabIndex = 0;
  if (v.drive) root.node.extra = [{ name: t("Ελεύθερος χώρος"), bytes: v.drive.free }, { name: t("Δεν διαβάζονται"), bytes: v.drive.unknown }].filter(x => x.bytes > 0).sort((x, y) => y.bytes - x.bytes);
  body.append(root);
  await toggle(root);
  if (me !== view) return;
  show(false, t("Τι πιάνει χώρο"), heading(t("Τι πιάνει χώρο"), v.drive ? t`${v.root} Πιασμένα ${bytes(v.drive.total - v.drive.free)} από ${bytes(v.drive.total)}. Ελεύθερα ${bytes(v.drive.free)}.` : t`${v.root} Σύνολο ${bytes(v.bytes)}, ${many(v.files)}.`),
    h("p", { class: "lead" }, t("Πάτα το βελάκι για να δεις τι έχει μέσα ένας φάκελος. Με το πληκτρολόγιο: βελάκια για κίνηση, Enter για να ανοίξει στα Windows.")),
    h("div", { class: "scroll tall" }, h("table", { class: "tree", role: "treegrid", "aria-label": t("Φάκελοι και αρχεία, από το μεγαλύτερο") }, h("thead", {}, h("tr", { role: "row" },
      [[t("Όνομα"), ""], [t("Αναλογία"), "bar"], [t("Ποσοστό"), "n"], [t("Μέγεθος"), "n"], [t("Αρχεία"), "n cnt"], [t("Τελευταία αλλαγή"), "n when"]].map(([t, c]) => h("th", { scope: "col", role: "columnheader", class: c }, t)), h("th", { scope: "col", role: "columnheader", "aria-label": t("Στα Windows") }))), body)),
    v.big.length ? h("details", {}, h("summary", {}, t`Τα πιο μεγάλα αρχεία (${v.big.length})`), h("ul", {}, v.big.map(r => h("li", { class: "bigfile" }, h("span", {}, h("b", {}, r.name), h("span", { class: "path" }, `${bytes(r.bytes)}, ${r.path}`)),
      h("button", { class: "btn small", type: "button", "aria-label": t("Δείξε στα Windows: ") + r.name, onclick: act(() => reveal(r.path)) }, t("Δείξε")))))) : null,
    h("p", { class: "warn" }, t("Μη σβήνεις κάτι που δεν ξέρεις τι είναι, ειδικά μέσα στα Windows, Program Files και AppData. Για ασφαλές καθάρισμα πάτα «Καθάρισμα των Windows».")),
    v.denied || v.cloud ? h("p", { class: "lead" }, [v.denied && t`${v.denied.toLocaleString(LOCALE)} φάκελοι δεν διαβάζονται χωρίς άδεια διαχειριστή.`, v.cloud && t`${v.cloud.toLocaleString(LOCALE)} αρχεία είναι μόνο στο cloud και δεν πιάνουν χώρο εδώ.`].filter(Boolean).join(" ")) : null,
    h("div", { class: "row ends" }, h("a", { class: "btn", href: "#home" }, t("Αρχική")), h("div", { class: "row" }, btn(t("Καθάρισμα των Windows"), () => api("windows", { id: "storage" })), btn(t("Νέα μέτρηση"), () => spacePage(true)))));
}

/* ---------- Βοηθός στην μπάρα ---------- */
async function agentPage() {
  const me = ++view, s = await api("agent");
  if (me !== view) return;
  const want = { disk: s.disk, downloads: s.downloads, backup: s.backup, auto: s.auto };
  const save = on => async () => { await api("agent_set", { on, ...want }); await agentPage(); };
  const tickBox = (id, name, help) => h("label", { class: "opt" }, h("input", { type: "checkbox", checked: want[id], onchange: e => { want[id] = e.target.checked; } }), h("span", {}, h("strong", {}, name), h("span", {}, help)));
  const u = s.usage;
  show(true, t("Βοηθός στην μπάρα"), heading(t("Βοηθός στην μπάρα"), t("Ένα μικρό εικονίδιο δίπλα στο ρολόι, που μένει και όταν το Veagle Core είναι κλειστό. Μόνο ειδοποιεί: δεν σβήνει και δεν μετακινεί τίποτα.")),
    h("div", { class: "box" }, icon("bell"), h("div", {}, h("strong", {}, !s.on ? t("Ο βοηθός είναι κλειστός") : s.running ? t("Ο βοηθός είναι ανοιχτός") : t("Ο βοηθός έχει κλείσει από το εικονίδιο")),
      h("span", { class: "path" }, t("Αν δεν βλέπεις το εικονίδιο, πάτα το βελάκι ^ δίπλα στο ρολόι.")))),
    h("fieldset", {}, h("legend", {}, t("Για τι να σε ειδοποιεί")),
      tickBox("disk", t("Όταν γεμίζει ένας δίσκος"), t("Κάτω από 10% και κάτω από 100 GB ελεύθερα. Μία φορά την ημέρα το πολύ.")),
      tickBox("downloads", t("Όταν μαζεύονται αρχεία στις Λήψεις"), t("Από 20 αρχεία και πάνω. Ρωτά αν θέλεις να τις συμμαζέψεις.")),
      tickBox("backup", t("Όταν ξεχνάς το αντίγραφο ασφαλείας"), t("Αν περάσουν 14 ημέρες από την τελευταία ενημέρωση."))),
    h("fieldset", {}, h("legend", {}, t("Πότε να ανοίγει")), tickBox("auto", t("Μαζί με τα Windows"), t("Αν δεν το τσεκάρεις, μένει ανοιχτός μέχρι να κλείσεις τον υπολογιστή."))),
    s.on && h("section", {}, h("h2", {}, t("Πόσο καταναλώνει")), u ? facts([[t("Μνήμη τώρα"), t`${u.now} MB, το πολύ ${u.max} MB`],
      ...(u.percent === null ? [] : [[t("Επεξεργαστής"), t`${u.percent.toLocaleString(LOCALE)}% κατά μέσο όρο, ${u.cpu.toLocaleString(LOCALE)} δευτερόλεπτα σε ${u.hours.toLocaleString(LOCALE)} ώρες`]]),
      [t("Όριο από τα Windows"), t("5% επεξεργαστής και 150 MB μνήμη")]]) : h("p", { class: "lead" }, t("Η πρώτη μέτρηση γίνεται σε ένα λεπτό και μετά κάθε μισή ώρα."))),
    h("div", { class: "row ends" }, h("a", { class: "btn", href: "#home" }, t("Αρχική")), s.possible ? h("div", { class: "row" }, s.on && btn(t("Κλείσε τον βοηθό"), save(false)), btn(s.on ? t("Αποθήκευση") : t("Άνοιξε τον βοηθό"), save(true), "red")) : h("p", { class: "lead" }, t("Ο βοηθός λειτουργεί μόνο από το κανονικό πρόγραμμα."))));
}

/* ---------- Ιστορικό ---------- */
async function historyPage() {
  const me = ++view, { entries } = await api("history");
  if (me !== view) return;
  const when = s => new Date(s).toLocaleString(LOCALE, { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });
  show(false, t("Ιστορικό"), heading(t("Τι έχει γίνει"), t("Κάθε αλλαγή που έκανες από το Veagle Core. Το αρχείο μένει μόνο στον υπολογιστή σου.")),
    entries.length ? h("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": t("Ιστορικό"), style: null }, h("table", {}, h("thead", {}, h("tr", {}, [t("Πότε"), t("Τι έγινε"), t("Αποτέλεσμα"), t("Αναίρεση")].map(t => h("th", { scope: "col" }, t)))),
      h("tbody", {}, entries.map(e => h("tr", {}, h("td", {}, when(e.when)), h("td", {}, e.title, h("span", { class: "path" }, e.folder)), h("td", {}, e.result),
        h("td", {}, e.can_undo ? btn(t("Αναίρεση"), async () => { await api("undo", { id: e.id }); await historyPage(); }, "small") : "")))))) : h("p", { class: "lead" }, t("Δεν έχεις κάνει ακόμα κάποια αλλαγή.")),
    entries.length ? h("div", { class: "row" }, btn(t("Άνοιξε το αρχείο καταγραφής"), () => api("open", { what: "log" }))) : null);
}

/* ---------- Πλοήγηση ---------- */
async function route() {
  if (closed) return;
  const hash = location.hash || "#home";
  if (running) { if (hash !== "#run") history.replaceState(null, "", "#run"); return; }
  alertBox();
  for (const a of document.querySelectorAll("nav a")) a.getAttribute("href") === hash ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current");
  remember(hash.slice(1));
  try {
    const page = hash.slice(1), app = hash.startsWith("#app/") && hash.slice(5);
    if (app && GUIDES[app] && (GUIDES[app].app || GUIDES[app].link)) return appPage(app);
    const extra = hash.startsWith("#x/") && EXTRAS[hash.slice(3)];
    if (extra) return await extraPage(extra);
    const cat = page.startsWith("c/") && CATALOG.find(c => c.id === page.slice(2));
    if (cat) return categoryPage(cat);
    if (hash === "#guide") return guidePage();
    if (hash === "#history") return await historyPage();
    if (hash === "#pc") return await pcPage();
    if (page.split("/")[0] === "quick") return await quickPage(page.split("/")[1]);
    if (hash === "#agent") return await agentPage();
    if (hash === "#space") return await spacePage();
    if (hash === "#backup") return await backupPage();
    const tool = hash.startsWith("#tool/") && tools.find(t => !t.page && t.id === hash.slice(6));
    if (tool) { wizard = fresh(tool); return await stepFolder(); }
    home();
  } catch (e) { alertBox(e.message); }
}
$("lang").addEventListener("click", act(async () => {
  await api("language", { lang: ENGLISH ? "el" : "en" });
  location.reload();
}));
$("quit").addEventListener("click", act(async () => {
  ended((await api("quit")).helper);
}));
addEventListener("hashchange", route);
addEventListener("beforeunload", e => { if (running) e.preventDefault(); });
// Μία σύνδεση που μένει ανοιχτή όσο υπάρχει η σελίδα: έτσι το Veagle Core ξέρει σίγουρα πότε την έκλεισες.
let line = null;
function connect() {
  line = new EventSource("api/alive");
  let lost = null;
  line.onopen = () => { clearTimeout(lost); lost = null; };
  line.onerror = () => { if (!lost) lost = setTimeout(() => { if (!closed) ended(); }, 5000); };
}
function ended(helper) {
  closed = true; view++; running = false; line.close(); alertBox();
  show(true, t("Έκλεισε"), heading(t("Το Veagle Core έκλεισε"), t("Μπορείς να κλείσεις αυτή τη σελίδα. ") + reopen(helper)));
  for (const el of document.querySelectorAll("nav, #quit, #lang, .local")) el.remove();
}
$("copymail").onclick = async () => {
  try { await navigator.clipboard.writeText("info@ferelis.gr"); $("copied").textContent = t("Αντιγράφηκε"); }
  catch { $("copied").textContent = t("Δεν έγινε. Διάλεξε τη διεύθυνση με το ποντίκι και πάτα Ctrl+C."); }
};
addEventListener("pagehide", () => { if (line) line.close(); });
addEventListener("pageshow", e => { if (e.persisted && !closed) connect(); });
(async () => {
  try {
    connect();
    const s = await api("start");
    tools = s.tools; stars = s.stars; recent = s.recent; panelOpen = !s.panel.length; setStill(!!s.motion.length); exe = s.exe; $("footversion").textContent = t("Έκδοση ") + s.version;
    // Το email ανοίγει έτοιμο με την έκδοση. Στέλνεται μόνο αν το στείλει ο χρήστης.
    $("mail").href += "?subject=" + encodeURIComponent("Veagle Core " + s.version) + "&body=" + encodeURIComponent(t("Τι έκανα:") + "\r\n\r\n" + t("Τι είδα:") + "\r\n\r\n");
    if (s.busy) { history.replaceState(null, "", "#run"); watchJob(null); } else route();
  } catch (e) { alertBox(e.message); }
})();

"use strict";
// Μικρά εργαλεία που δουλεύουν όλα μέσα στη σελίδα. Κανένα κείμενο που γράφεις εδώ δεν στέλνεται πουθενά.
const HERE = L("Ό,τι γράψεις μένει σε αυτή τη σελίδα. Δεν αποθηκεύεται και δεν στέλνεται.", "What you type stays on this page. It isn't saved or sent.");
Object.assign(EXTRAS, {
  timer: { cat: QUICKLY, icon: "clock", name: L("Δουλειά και διάλειμμα", "Work and break timer"), desc: L("25 λεπτά δουλειά, 5 λεπτά ξεκούραση", "25 minutes of work, 5 minutes of rest"),
    need: [L("Να αφήσεις αυτή τη σελίδα ανοιχτή, έστω σε άλλη καρτέλα.", "To leave this page open, even in another tab.")], see: [L("Ένα μεγάλο ρολόι. Στο τέλος ακούγεται ήχος και βγαίνει μήνυμα δίπλα στο ρολόι των Windows.", "A big clock. At the end there is a sound and a message next to the Windows clock.")],
    know: [L("Αν φύγεις από τη σελίδα, σταματά.", "If you leave the page, it stops.")], page: () => timerPage() },
  reminders: { cat: QUICKLY, icon: "bell", name: L("Τι λήγει και πότε", "What expires and when"), desc: L("ΚΤΕΟ, ασφάλεια, ταυτότητα, εγγυήσεις", "Car inspection, insurance, ID, warranties"),
    need: [L("Τις ημερομηνίες από τα χαρτιά σου.", "The dates from your papers.")], see: [L("Μια λίστα με το πιο κοντινό πρώτο. Όταν μένουν 30 ημέρες, το βλέπεις και στην αρχική σελίδα.", "A list with the nearest first. When 30 days are left, you also see it on the home page.")],
    know: [L("Σου το θυμίζει μόνο όταν ανοίγεις το Veagle Core.", "It reminds you only when you open Veagle Core."), L("Η λίστα μένει σε αυτόν τον υπολογιστή.", "The list stays on this computer.")], page: () => remindersPage() },
  password: { cat: TEXTS, icon: "key", name: L("Νέος κωδικός", "New password"), desc: L("Δυνατός και τυχαίος, για κάθε site άλλος", "Strong and random, a different one for each site"),
    need: [L("Ένα μέρος να τον φυλάξεις, π.χ. τον διαχειριστή κωδικών του browser.", "A place to keep it, like your browser's password manager.")], see: [L("Έναν κωδικό έτοιμο για αντιγραφή, και πόσο δυνατός είναι.", "A password ready to copy, and how strong it is.")],
    know: [HERE, L("Το Veagle Core δεν τον θυμάται. Αν τον χάσεις, δεν μπορώ να τον βρω.", "Veagle Core doesn't remember it. If you lose it, I can't find it.")], page: () => passwordPage() },
  diff: { cat: TEXTS, icon: "twins", name: L("Διαφορές σε δύο κείμενα", "Compare two texts"), desc: L("Τι άλλαξε από το ένα στο άλλο", "What changed from one to the other"),
    need: [L("Τα δύο κείμενα, για αντιγραφή και επικόλληση.", "The two texts, to copy and paste.")], see: [L("Κάθε γραμμή που έφυγε, μπήκε ή άλλαξε.", "Every line that left, came in or changed.")], know: [HERE, L("Έως 3000 γραμμές που διαφέρουν.", "Up to 3000 differing lines.")], page: () => diffPage() },
  greeklish: { cat: TEXTS, icon: "text", name: L("Greeklish σε ελληνικά", "Greeklish to Greek"), desc: L("Και ελληνικά σε λατινικά", "And Greek to Latin letters"),
    need: [L("Το κείμενο.", "The text.")], see: [L("Το αποτέλεσμα ενώ γράφεις.", "The result while you type.")], know: [HERE, L("Δεν βάζει τόνους και μπορεί να μπερδέψει το ι με το η ή το ο με το ω. Διάβασέ το πριν το στείλεις.", "It adds no accents and may confuse similar vowels. Read it before you send it.")], page: () => greeklishPage() },
  capitals: { cat: TEXTS, icon: "text", name: L("Κεφαλαία και πεζά", "Capitals and lower case"), desc: L("Κεφαλαία χωρίς τόνους, όπως πρέπει", "Greek capitals without accents, as they should be"),
    need: [L("Το κείμενο.", "The text.")], see: [L("ΚΕΦΑΛΑΙΑ, πεζά, Πρώτο Γράμμα ή Κανονική πρόταση.", "CAPITALS, lower case, First Letters or Normal sentence.")], know: [HERE, L("Στα πεζά δεν μπορεί να βάλει τόνους που έλειπαν.", "In lower case it can't add accents that were missing.")], page: () => capitalsPage() },
  units: { cat: TEXTS, icon: "gauge", name: L("Μετατροπή μονάδων", "Unit converter"), desc: L("Μήκος, βάρος, στρέμματα, θερμοκρασία, MB", "Length, weight, area, temperature, MB"),
    need: [L("Έναν αριθμό.", "A number.")], see: [L("Τον ίδιο αριθμό σε όλες τις μονάδες μαζί.", "The same number in all units together.")], know: [L("Δεν κάνει νομίσματα, γιατί η ισοτιμία αλλάζει κάθε μέρα.", "It doesn't do currencies, because rates change daily.")], page: () => unitsPage() },
  power: { cat: TEXTS, icon: "power", name: L("Πόσο ρεύμα καίει", "What it costs to run"), desc: L("Κόστος για κάθε συσκευή", "Electricity cost of each device"),
    need: [L("Τα Watt της συσκευής, από το ταμπελάκι της.", "The device's watts, from its label."), L("Την τιμή της κιλοβατώρας, από τον λογαριασμό σου.", "The price per kilowatt-hour, from your bill.")], see: [L("Κόστος την ημέρα, τον μήνα και τον χρόνο.", "Cost per day, month and year.")],
    know: [L("Ψυγείο και κλιματιστικό δεν δουλεύουν συνέχεια στο μέγιστο. Το πραγματικό κόστος τους είναι μικρότερο.", "Fridges and air conditioners don't run at full power all the time. Their real cost is lower.")], page: () => powerCostPage() },
  fuel: { cat: TEXTS, icon: "pin", name: L("Κόστος ταξιδιού", "Trip cost"), desc: L("Βενζίνη, διόδια και πόσο ο καθένας", "Fuel, tolls and each person's share"),
    need: [L("Χιλιόμετρα, κατανάλωση και τιμή καυσίμου.", "Distance, consumption and fuel price.")], see: [L("Το σύνολο και το μερίδιο του καθενός.", "The total and each person's share.")], know: [L("Δεν ξέρει τις σημερινές τιμές. Τις γράφεις εσύ.", "It doesn't know today's prices. You type them.")], page: () => fuelPage() },
  days: { cat: TEXTS, icon: "rename", name: L("Πόσες ημέρες", "How many days"), desc: L("Ανάμεσα σε δύο ημερομηνίες, και εργάσιμες", "Between two dates, and working days"),
    need: [L("Δύο ημερομηνίες.", "Two dates.")], see: [L("Ημέρες, εβδομάδες, εργάσιμες και ποιες αργίες πέφτουν μέσα.", "Days, weeks, working days and which holidays fall inside.")],
    know: [L("Εργάσιμες: Δευτέρα έως Παρασκευή, χωρίς τις επίσημες αργίες της Ελλάδας. Τοπικές αργίες δεν μετράνε.", "Working days: Monday to Friday, without Greece's public holidays. Local holidays aren't counted."), L("Αν η Πρωτομαγιά μετατεθεί με απόφαση, εδώ δεν φαίνεται.", "If May Day is moved by decree, it won't show here.")], page: () => daysPage() }
});
for (const [id, x] of Object.entries(EXTRAS)) x.id = id;

const numberBox = (label, value, oninput, step) => h("label", { class: "num" }, label, h("input", { type: "number", min: 0, step: step || "any", value, oninput }));
const num = (n, digits) => n.toLocaleString(LOCALE, { maximumFractionDigits: digits === undefined ? 2 : digits });
const euro = n => n.toLocaleString(LOCALE, { style: "currency", currency: "EUR" });
const area = (label, oninput) => h("textarea", { rows: "8", "aria-label": label, placeholder: label, spellcheck: "false", oninput });

/* ---------- Κείμενα ---------- */
function passwordPage() {
  const x = EXTRAS.password, sets = { abc: "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ", num: "23456789", sym: "!@#$%&*+-=?_" }, on = { num: true, sym: true }; view++;
  let size = 20;
  const out = h("output", { class: "secret" }), power = h("p", { class: "lead", role: "status" }), long = h("strong", {}, "20");
  const pick = n => { const top = 2 ** 32 - 2 ** 32 % n, a = new Uint32Array(1); do crypto.getRandomValues(a); while (a[0] >= top); return a[0] % n; };  // ίδια πιθανότητα για κάθε χαρακτήρα
  const make = () => {
    const use = [sets.abc, on.num && sets.num, on.sym && sets.sym].filter(Boolean), all = use.join("");
    let word;
    do word = Array.from({ length: size }, () => all[pick(all.length)]).join(""); while (!use.every(s => [...word].some(c => s.includes(c))));
    out.textContent = word; long.textContent = size;
    const bits = size * Math.log2(all.length);
    power.textContent = bits >= 100 ? L("Πολύ δυνατός. Δεν βρίσκεται με δοκιμές.", "Very strong. It can't be guessed by trying.") : bits >= 75 ? L("Δυνατός.", "Strong.") : L("Μέτριος. Βάλε περισσότερους χαρακτήρες.", "Fair. Use more characters.");
  };
  const tick = (id, label) => h("label", { class: "opt" }, h("input", { type: "checkbox", checked: on[id], onchange: e => { on[id] = e.target.checked; make(); } }), h("span", {}, h("strong", {}, label)));
  make();
  show(true, x.name, extraHead(x), h("div", { class: "box" }, out, h("div", { class: "row" }, copyBtn(() => out.textContent), btn(L("Άλλον", "Another"), async () => make(), "small"))), power,
    h("label", { class: "num" }, h("span", {}, L("Χαρακτήρες: ", "Characters: "), long), h("input", { type: "range", min: 10, max: "40", value: 20, oninput: e => { size = Number(e.target.value); make(); } })),
    tick("num", L("Και αριθμοί", "Numbers too")), tick("sym", L("Και σύμβολα", "Symbols too")), h("p", { class: "lead" }, L("Δεν χρησιμοποιώ γράμματα που μπερδεύονται, όπως l, 1, O και 0.", "I don't use characters that look alike, such as l, 1, O and 0.")), homeRow());
}
function diffLines(a, b) {
  let start = 0, end = 0;
  while (start < a.length && start < b.length && a[start] === b[start]) start++;
  while (end < a.length - start && end < b.length - start && a[a.length - 1 - end] === b[b.length - 1 - end]) end++;
  const x = a.slice(start, a.length - end), y = b.slice(start, b.length - end), w = y.length + 1, out = [];
  if (x.length > 3000 || y.length > 3000) throw new Error(L("Διαφέρουν σε πάνω από 3000 γραμμές. Σύγκρινε μικρότερα κομμάτια.", "They differ in more than 3000 lines. Compare smaller pieces."));
  const grid = new Uint16Array((x.length + 1) * w);
  for (let i = x.length - 1; i >= 0; i--) for (let j = y.length - 1; j >= 0; j--) grid[i * w + j] = x[i] === y[j] ? grid[(i + 1) * w + j + 1] + 1 : Math.max(grid[(i + 1) * w + j], grid[i * w + j + 1]);
  a.slice(0, start).forEach(s => out.push([" ", s]));
  let i = 0, j = 0;
  while (i < x.length || j < y.length) {
    if (i < x.length && j < y.length && x[i] === y[j]) { out.push([" ", x[i]]); i++; j++; }
    else if (j >= y.length || i < x.length && grid[(i + 1) * w + j] >= grid[i * w + j + 1]) out.push(["-", x[i++]]);
    else out.push(["+", y[j++]]);
  }
  a.slice(a.length - end).forEach(s => end && out.push([" ", s]));
  return out;
}
function diffPage() {
  const x = EXTRAS.diff, one = area(L("Το παλιό κείμενο", "The old text")), two = area(L("Το νέο κείμενο", "The new text")), out = h("div", { class: "form", role: "status" }); view++;
  const go = async () => {
    const lines = s => s.value.replace(/\r/g, "").split("\n"), all = diffLines(lines(one), lines(two)), gone = all.filter(r => r[0] === "-").length, came = all.filter(r => r[0] === "+").length;
    if (!gone && !came) return out.replaceChildren(h("h2", {}, L("Είναι ίδια", "They are the same")));
    const near = all.map((r, i) => all.slice(Math.max(0, i - 2), i + 3).some(q => q[0] !== " ")), rows = [];
    all.forEach((r, i) => { if (near[i]) rows.push(h("li", { class: r[0] === "-" ? "gone" : r[0] === "+" ? "came" : "" }, h("span", { class: "hide" }, r[0] === "-" ? L("Έφυγε: ", "Removed: ") : r[0] === "+" ? L("Μπήκε: ", "Added: ") : ""), h("b", { "aria-hidden": "true" }, r[0]), h("span", {}, r[1] || " "))); else if (near[i - 1]) rows.push(h("li", { class: "gap" }, "…")); });
    out.replaceChildren(h("h2", {}, L(`Έφυγαν ${gone} γραμμές, μπήκαν ${came}`, `${gone} lines removed, ${came} added`)), h("ul", { class: "diff" }, rows));
  };
  show(false, x.name, extraHead(x), h("div", { class: "two" }, h("label", { class: "num" }, L("Παλιό", "Old"), one), h("label", { class: "num" }, L("Νέο", "New"), two)), homeRow(btn(L("Σύγκρινε", "Compare"), go, "red")), out);
}
const TO_GREEK = [["tsoy", "τσου"], ["ou", "ου"], ["oy", "ου"], ["th", "θ"], ["ch", "χ"], ["ps", "ψ"], ["ks", "ξ"], ["a", "α"], ["b", "β"], ["c", "κ"], ["d", "δ"], ["e", "ε"], ["f", "φ"], ["g", "γ"], ["h", "η"], ["i", "ι"], ["j", "ξ"], ["k", "κ"], ["l", "λ"], ["m", "μ"], ["n", "ν"], ["o", "ο"], ["p", "π"], ["q", "θ"], ["r", "ρ"], ["s", "σ"], ["t", "τ"], ["u", "υ"], ["v", "β"], ["w", "ω"], ["x", "χ"], ["y", "υ"], ["z", "ζ"]];
function toGreek(text, x) {
  const map = [...TO_GREEK.slice(0, -3), ["x", x], ...TO_GREEK.slice(-2)];
  text = text.replace(/(?<=[a-z])8|8(?=[a-z])/gi, "th").replace(/(?<=[a-z])3|3(?=[a-z])/gi, "ks");
  text = text.replace(/th(?=[sn]?(?![\p{L}\d]))/giu, m => m[0] + (m[1] === "H" ? "Η" : "η"));  // την, της, στην: εκεί το th είναι τη, όχι θ
  let out = "";
  for (let i = 0; i < text.length;) {
    const hit = map.find(([a]) => text.substr(i, a.length).toLowerCase() === a);
    if (!hit) { out += text[i++]; continue; }
    const from = text.substr(i, hit[0].length), upper = from[0] !== from[0].toLowerCase();
    out += !upper ? hit[1] : hit[1].length > 1 && from[1] !== from[1].toUpperCase() ? hit[1][0].toUpperCase() + hit[1].slice(1) : hit[1].toUpperCase();
    i += hit[0].length;
  }
  return out.replace(/σ(?![\p{L}])/gu, "ς");
}
function toLatin(text) {  // όπως στα διαβατήρια (ΕΛΟΤ 743)
  const map = { α: "a", β: "v", γ: "g", δ: "d", ε: "e", ζ: "z", η: "i", θ: "th", ι: "i", κ: "k", λ: "l", μ: "m", ν: "n", ξ: "x", ο: "o", π: "p", ρ: "r", σ: "s", ς: "s", τ: "t", υ: "y", φ: "f", χ: "ch", ψ: "ps", ω: "o" };
  const chars = [...text.normalize("NFC")].map(c => { const d = c.normalize("NFD"); return { c, base: d[0].toLowerCase(), accent: d.includes("\u0301"), split: d.includes("\u0308"), up: d[0] !== d[0].toLowerCase() }; });
  let out = "";
  for (let i = 0; i < chars.length; i++) {
    const a = chars[i], b = chars[i + 1], next = b && !b.split ? a.base + b.base : "", start = !i || !map[chars[i - 1].base];
    let piece = null, two = true;
    if (next === "ου") piece = "ou";
    else if (["αυ", "ευ", "ηυ"].includes(next) && !a.accent) { const after = chars[i + 2], soft = after && "αεηιουωβγδζλμνρ".includes(after.base); piece = map[a.base] + (soft ? "v" : "f"); }
    else if (next === "γγ") piece = "ng"; else if (next === "γξ") piece = "nx"; else if (next === "γχ") piece = "nch";
    else if (next === "μπ" && start) piece = "b";
    else { two = false; piece = map[a.base]; }
    if (piece === undefined || piece === null) { out += a.c; continue; }
    const loud = a.up && (two ? b.up : b ? b.up || !map[b.base] && i > 0 && chars[i - 1].up : i > 0 && chars[i - 1].up);
    out += !a.up ? piece : loud ? piece.toUpperCase() : piece[0].toUpperCase() + piece.slice(1);
    if (two) i++;
  }
  return out;
}
const choice = (label, options, value, pick) => h("fieldset", {}, h("legend", {}, label), h("div", { class: "row" }, options.map(([id, text]) => h("label", { class: "opt slim" }, h("input", { type: "radio", name: label, checked: id === value, onchange: () => pick(id) }), h("span", {}, text)))));
function greeklishPage() {
  const x = EXTRAS.greeklish, out = h("output", { class: "paper", "aria-live": "off" }), from = area(L("Γράψε ή κόλλησε εδώ", "Type or paste here"), () => draw()); view++;
  let way = "el", ex = "χ";
  const draw = () => { out.textContent = way === "el" ? toGreek(from.value, ex) : toLatin(from.value); };
  const which = choice(L("Το x γράφει", "The x stands for"), [["χ", L("χ, όπως xara", "χ, as in xara")], ["ξ", L("ξ, όπως taxidi", "ξ, as in taxidi")]], ex, v => { ex = v; draw(); });
  show(true, x.name, extraHead(x), choice(L("Τι θέλεις;", "What do you want?"), [["el", L("Σε ελληνικά", "To Greek")], ["en", L("Σε λατινικά, όπως στο διαβατήριο", "To Latin, as in passports")]], way, v => { way = v; which.hidden = v !== "el"; draw(); }), which, from, h("h2", {}, t("Αποτέλεσμα")), out, homeRow(copyBtn(() => out.textContent)));
}
const CASES = {
  up: s => s.toLocaleUpperCase("el"), down: s => s.toLocaleLowerCase("el"),
  title: s => s.toLocaleLowerCase("el").replace(/(?<![\p{L}\p{M}'’])\p{L}/gu, c => c.toUpperCase()),  // το πρώτο γράμμα κρατά τον τόνο του: Άννα
  sentence: s => s.toLocaleLowerCase("el").replace(/(^|[.!;?…]\s+|\n\s*)(\p{L})/gu, (_, a, c) => a + c.toUpperCase())
};
function capitalsPage() {
  const x = EXTRAS.capitals, box = area(L("Γράψε ή κόλλησε εδώ", "Type or paste here")); view++;
  const use = k => async () => { box.value = CASES[k](box.value); };
  show(true, x.name, extraHead(x), box, h("div", { class: "row" }, btn(L("ΚΕΦΑΛΑΙΑ", "CAPITALS"), use("up")), btn(L("πεζά", "lower case"), use("down")), btn(L("Πρώτο Γράμμα", "First Letters"), use("title")), btn(L("Κανονική πρόταση", "Normal sentence"), use("sentence"))), homeRow(copyBtn(() => box.value)));
}

/* ---------- Υπολογισμοί ---------- */
const UNITS = [
  [L("Μήκος", "Length"), { mm: 0.001, cm: 0.01, m: 1, km: 1000, [L("ίντσες", "inches")]: 0.0254, [L("πόδια", "feet")]: 0.3048, [L("γιάρδες", "yards")]: 0.9144, [L("μίλια", "miles")]: 1609.344, [L("ναυτικά μίλια", "nautical miles")]: 1852 }, "cm"],
  [L("Βάρος", "Weight"), { g: 0.001, kg: 1, [L("τόνοι", "tonnes")]: 1000, [L("ουγγιές", "ounces")]: 0.028349523125, [L("λίβρες", "pounds")]: 0.45359237 }, "kg"],
  [L("Επιφάνεια", "Area"), { "m²": 1, [L("στρέμματα", "stremma")]: 1000, [L("εκτάρια", "hectares")]: 10000, "km²": 1e6, [L("τετραγωνικά πόδια", "square feet")]: 0.09290304, [L("έικρ", "acres")]: 4046.8564224 }, "m²"],
  [L("Όγκος", "Volume"), { ml: 0.001, l: 1, "m³": 1000, [L("κουταλάκια (5 ml)", "teaspoons (5 ml)")]: 0.005, [L("κουταλιές (15 ml)", "tablespoons (15 ml)")]: 0.015, [L("φλιτζάνια ΗΠΑ", "US cups")]: 0.2365882365, [L("γαλόνια ΗΠΑ", "US gallons")]: 3.785411784 }, "l"],
  [L("Θερμοκρασία", "Temperature"), null, "°C"],
  [L("Ταχύτητα", "Speed"), { "km/h": 1 / 3.6, "m/s": 1, [L("μίλια/ώρα", "mph")]: 0.44704, [L("κόμβοι", "knots")]: 1852 / 3600 }, "km/h"],
  [L("Αρχεία", "File size"), { bytes: 1, KB: 1024, MB: 1024 ** 2, GB: 1024 ** 3, TB: 1024 ** 4, [L("GB στη συσκευασία δίσκου", "GB on a drive's package")]: 1e9, [L("TB στη συσκευασία δίσκου", "TB on a drive's package")]: 1e12 }, "GB"],
  [L("Ταχύτητα λήψης", "Download speed"), { "Mbps": 1e6, "Gbps": 1e9, "MB/s": 8e6, "KB/s": 8e3 }, "Mbps"]
];
const HEAT = { "°C": [v => v, v => v], "°F": [v => (v - 32) / 1.8, v => v * 1.8 + 32], "K": [v => v - 273.15, v => v + 273.15] };
function unitsPage() {
  const x = EXTRAS.units, out = h("div", { role: "status" }), units = h("select", { onchange: e => { from = e.target.value; draw(); } }); view++;
  let kind = 0, from = UNITS[0][2], value = 1;
  const names = () => Object.keys(UNITS[kind][1] || HEAT);
  const draw = () => {
    const map = UNITS[kind][1], turn = to => map ? value * map[from] / map[to] : HEAT[to][1](HEAT[from][0](value));
    const nice = n => Math.abs(n) >= 1e15 || n && Math.abs(n) < 1e-6 ? n.toExponential(4) : n.toLocaleString(LOCALE, { maximumSignificantDigits: Math.abs(n) >= 1e6 ? 15 : 7 });
    out.replaceChildren(Number.isFinite(value) ? facts(names().filter(u => u !== from).map(u => [u, nice(turn(u))])) : "");
  };
  const fill = () => { units.replaceChildren(...names().map(u => h("option", { value: u }, u))); units.value = from; draw(); };
  fill();
  show(true, x.name, extraHead(x), h("div", { class: "row" }, h("label", { class: "num" }, L("Τι μετράς;", "What do you measure?"), h("select", { onchange: e => { kind = Number(e.target.value); from = UNITS[kind][2]; fill(); } }, UNITS.map((u, i) => h("option", { value: String(i) }, u[0])))),
    h("label", { class: "num" }, L("Πόσο;", "How much?"), h("input", { type: "number", step: "any", value: 1, oninput: e => { value = e.target.value === "" ? NaN : Number(e.target.value); draw(); } })), h("label", { class: "num" }, L("Σε τι;", "In what?"), units)), out, homeRow());
}
function powerCostPage() {
  const x = EXTRAS.power, v = { watt: 60, hours: 8, price: 0.15 }, out = h("div", { role: "status" }); view++;
  const draw = () => { const kwh = v.watt * v.hours / 1000; out.replaceChildren(facts([[L("Την ημέρα", "Per day"), `${num(kwh)} kWh, ${euro(kwh * v.price)}`], [L("Τον μήνα", "Per month"), `${num(kwh * 30.4)} kWh, ${euro(kwh * 30.4 * v.price)}`], [L("Τον χρόνο", "Per year"), `${num(kwh * 365)} kWh, ${euro(kwh * 365 * v.price)}`]]), v.hours > 24 ? h("p", { class: "warn" }, L("Η ημέρα έχει 24 ώρες.", "A day has 24 hours.")) : ""); };
  const set = k => e => { v[k] = Number(e.target.value) || 0; draw(); };
  const watts = numberBox("Watt", v.watt, set("watt"));
  draw();
  const known = [[L("Λάμπα LED", "LED bulb"), 9], [L("Laptop", "Laptop"), 50], [L("Τηλεόραση", "TV"), 100], [L("Υπολογιστής για παιχνίδια", "Gaming computer"), 400], [L("Κλιματιστικό", "Air conditioner"), 1000], [L("Σίδερο", "Iron"), 2200], [L("Θερμοσίφωνας", "Water heater"), 4000]];
  show(true, x.name, extraHead(x), h("div", { class: "row" }, watts, numberBox(L("Ώρες την ημέρα", "Hours per day"), v.hours, set("hours")), numberBox(L("Τιμή για 1 kWh, σε €", "Price per 1 kWh, in €"), v.price, set("price"))),
    h("p", { class: "lead" }, L("Η τιμή 0,15 είναι παράδειγμα. Γράψε αυτή του λογαριασμού σου.", "The price 0.15 is an example. Type the one on your bill.")), h("section", {}, h("h2", {}, L("Περίπου πόσο καίνε", "Roughly what things use")), h("div", { class: "row" }, known.map(([n, w]) => btn(`${n}, ${w} W`, async () => { v.watt = w; watts.querySelector("input").value = w; draw(); }, "small")))), out, homeRow());
}
function fuelPage() {
  const x = EXTRAS.fuel, v = { km: 500, use: 7, price: 1.8, toll: 0, people: 1 }, out = h("div", { role: "status" }); view++;
  const draw = () => { const litres = v.km * v.use / 100, cost = litres * v.price + v.toll; out.replaceChildren(facts([[L("Καύσιμα", "Fuel"), L(`${num(litres, 1)} λίτρα, ${euro(litres * v.price)}`, `${num(litres, 1)} litres, ${euro(litres * v.price)}`)], [L("Σύνολο", "Total"), euro(cost)], ...(v.people > 1 ? [[L("Ο καθένας", "Each person"), euro(cost / v.people)]] : [])])); };
  const box = (k, label) => numberBox(label, v[k], e => { v[k] = Number(e.target.value) || 0; draw(); });
  draw();
  show(true, x.name, extraHead(x), h("div", { class: "row" }, box("km", L("Χιλιόμετρα, και με την επιστροφή", "Kilometres, return included")), box("use", L("Λίτρα στα 100 km", "Litres per 100 km")), box("price", L("Τιμή λίτρου, σε €", "Price per litre, in €")), box("toll", L("Διόδια, σε €", "Tolls, in €")), box("people", L("Άτομα", "People"))),
    h("p", { class: "lead" }, L("Οι αριθμοί είναι παράδειγμα. Γράψε τους δικούς σου.", "The numbers are an example. Type your own.")), out, homeRow());
}
// Όλες οι ημερομηνίες σε UTC, για να μην τις χαλά η αλλαγή ώρας.
const DAY = 864e5, utc = (y, m, d) => Date.UTC(y, m - 1, d);
function easter(y) {
  const d = (19 * (y % 19) + 15) % 30, e = (2 * (y % 4) + 4 * (y % 7) - d + 34) % 7, f = d + e + 114;
  return utc(y, Math.floor(f / 31), f % 31 + 1) + (Math.floor(y / 100) - Math.floor(y / 400) - 2) * DAY;  // από το ιουλιανό στο σημερινό ημερολόγιο
}
function holidays(y) {
  const p = easter(y);
  return [[utc(y, 1, 1), L("Πρωτοχρονιά", "New Year's Day")], [utc(y, 1, 6), L("Θεοφάνια", "Epiphany")], [p - 48 * DAY, L("Καθαρά Δευτέρα", "Clean Monday")], [utc(y, 3, 25), L("25η Μαρτίου", "25 March")], [p - 2 * DAY, L("Μεγάλη Παρασκευή", "Good Friday")], [p + DAY, L("Δευτέρα του Πάσχα", "Easter Monday")],
    [utc(y, 5, 1), L("Πρωτομαγιά", "May Day")], [p + 50 * DAY, L("Αγίου Πνεύματος", "Whit Monday")], [utc(y, 8, 15), L("Δεκαπενταύγουστος", "15 August")], [utc(y, 10, 28), L("28η Οκτωβρίου", "28 October")], [utc(y, 12, 25), L("Χριστούγεννα", "Christmas Day")], [utc(y, 12, 26), L("26 Δεκεμβρίου", "26 December")]];
}
const dateText = ms => new Date(ms).toLocaleDateString(LOCALE, { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
const today = () => { const d = new Date(); return utc(d.getFullYear(), d.getMonth() + 1, d.getDate()); };
const isoDay = ms => new Date(ms).toISOString().slice(0, 10);
function countDays(a, b) {
  if (a > b) [a, b] = [b, a];
  const free = new Map(); for (let y = new Date(a).getUTCFullYear(); y <= new Date(b).getUTCFullYear(); y++) for (const [d, name] of holidays(y)) free.set(d, name);
  let work = 0; const inside = [];
  for (let d = a; d <= b; d += DAY) { const weekday = ![0, 6].includes(new Date(d).getUTCDay()); if (free.has(d)) inside.push([dateText(d), free.get(d)]); else if (weekday) work++; }
  return { days: (b - a) / DAY, work, inside };
}
function daysPage() {
  const x = EXTRAS.days, v = { a: today(), b: today() + 30 * DAY, add: 30 }, out = h("div", { class: "form", role: "status" }), plus = h("p", { class: "lead", role: "status" }); view++;
  const draw = () => {
    if (!(v.a && v.b) || Math.abs(v.a - v.b) > 200 * 366 * DAY) return out.replaceChildren(h("p", { class: "warn" }, L("Διάλεξε δύο ημερομηνίες, έως 200 χρόνια διαφορά.", "Pick two dates, up to 200 years apart.")));
    const r = countDays(v.a, v.b);
    out.replaceChildren(facts([[L("Ημέρες", "Days"), num(r.days)], [L("Εβδομάδες", "Weeks"), L(`${Math.floor(r.days / 7)} και ${r.days % 7} ημέρες`, `${Math.floor(r.days / 7)} and ${r.days % 7} days`)], [L("Εργάσιμες, μαζί με την πρώτη και την τελευταία", "Working days, first and last included"), num(r.work)]]), r.inside.length ? h("details", {}, h("summary", {}, L(`Αργίες μέσα σε αυτές (${r.inside.length})`, `Holidays among them (${r.inside.length})`)), h("ul", {}, r.inside.map(i => h("li", {}, h("b", {}, i[1]), ": " + i[0])))) : "");
  };
  const later = () => { plus.textContent = Math.abs(v.add) < 1e5 ? dateText(today() + v.add * DAY) : ""; };
  const pick = (k, label) => h("label", { class: "num" }, label, h("input", { type: "date", value: isoDay(v[k]), oninput: e => { v[k] = e.target.value ? Date.parse(e.target.value + "T00:00:00Z") : null; draw(); } }));
  draw(); later();
  show(true, x.name, extraHead(x), h("div", { class: "row" }, pick("a", t("Από")), pick("b", t("Έως"))), out, h("section", {}, h("h2", {}, L("Τι μέρα θα είναι σε…", "What day will it be in…")), h("label", { class: "num" }, L("Ημέρες από σήμερα", "Days from today"), h("input", { type: "number", step: "1", value: v.add, oninput: e => { v.add = Math.trunc(Number(e.target.value)) || 0; later(); } })), plus), homeRow());
}

/* ---------- Υπενθυμίσεις ---------- */
const leftDays = r => Math.round((Date.parse(r.date + "T00:00:00Z") - today()) / DAY);
const leftText = n => n < 0 ? L(`Έληξε πριν ${-n} ημέρες`, `Expired ${-n} days ago`) : n === 0 ? L("Λήγει σήμερα", "Expires today") : n === 1 ? L("Λήγει αύριο", "Expires tomorrow") : L(`Σε ${n} ημέρες`, `In ${n} days`);
async function remindersPage() {
  const x = EXTRAS.reminders, me = ++view, { items } = await api("store", { name: "reminders" }); if (me !== view) return;
  items.sort((a, b) => a.date < b.date ? -1 : 1);
  const name = h("input", { type: "text", maxlength: "100", autocomplete: "off", placeholder: L("Π.χ. ΚΤΕΟ", "E.g. car inspection") }), date = h("input", { type: "date" });
  const save = async list => { await api("store", { name: "reminders", items: list }); await remindersPage(); };
  show(true, x.name, extraHead(x), items.length ? h("ul", { class: "files" }, items.map((r, i) => { const n = leftDays(r); return h("li", {}, h("div", { class: "size" }, h("div", {}, h("strong", {}, r.name), h("span", { class: "path" + (n <= 30 ? " soon" : "") }, `${leftText(n)}, ${dateText(Date.parse(r.date + "T00:00:00Z"))}`))),
    h("button", { class: "btn small wide", type: "button", "aria-label": t("Βγάλε: ") + r.name, onclick: act(() => save(items.filter((_, k) => k !== i))) }, t("Βγάλε"))); })) : h("p", { class: "lead" }, L("Δεν έχεις γράψει τίποτα ακόμα.", "You haven't written anything yet.")),
    h("section", {}, h("h2", {}, L("Νέα υπενθύμιση", "New reminder")), h("label", { class: "num" }, L("Τι λήγει;", "What expires?"), name), h("label", { class: "num" }, L("Πότε;", "When?"), date)), homeRow(btn(t("Αποθήκευση"), () => save([...items, { name: name.value, date: date.value }]), "red")));
}
async function dueSoon() {  // μπαίνει πάνω στην αρχική, μόνο αν κάτι πλησιάζει
  const { items } = await api("store", { name: "reminders" }), due = items.filter(r => leftDays(r) <= 30).sort((a, b) => a.date < b.date ? -1 : 1);
  return due.length ? h("a", { class: "warn due", href: "#x/reminders" }, h("strong", {}, L("Πλησιάζει: ", "Coming up: ")), due.slice(0, 3).map(r => `${r.name} (${leftText(leftDays(r)).toLocaleLowerCase(LOCALE)})`).join(", ") + (due.length > 3 ? L(` και ${due.length - 3} ακόμα`, ` and ${due.length - 3} more`) : "")) : null;
}

/* ---------- Χρονόμετρο ---------- */
function beep(pan, pitch, seconds) {
  const a = new AudioContext(), o = a.createOscillator(), g = a.createGain(), p = a.createStereoPanner();
  o.frequency.value = pitch || 660; p.pan.value = pan || 0; g.gain.setValueAtTime(0, a.currentTime); g.gain.linearRampToValueAtTime(0.25, a.currentTime + 0.03); g.gain.linearRampToValueAtTime(0, a.currentTime + (seconds || 0.8));
  o.connect(g).connect(p).connect(a.destination); o.start(); o.stop(a.currentTime + (seconds || 0.8)); o.onended = () => a.close();
}
async function timerPage() {
  const x = EXTRAS.timer, me = ++view, clock = h("strong", { class: "clock", role: "timer" }, "25:00"), what = h("p", { class: "lead", role: "status" }, L("Έτοιμο", "Ready")), row = h("div", { class: "row" }), v = { work: 25, rest: 5 };
  let until = null, rest = false, held = null, rounds = 0;
  const start = (r, seconds) => { rest = r; held = null; until = Date.now() + (seconds === undefined ? v[r ? "rest" : "work"] * 60 : seconds) * 1000; what.textContent = r ? L("Διάλειμμα", "Break") : L("Δουλειά", "Work"); buttons(); tick(); };
  const tick = () => { const s = until ? Math.max(0, Math.ceil((until - Date.now()) / 1000)) : held !== null ? held : v.work * 60; clock.textContent = `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; if (until) document.title = `${clock.textContent} · Veagle Core`; return s; };
  const buttons = () => row.replaceChildren(...(until ? [btn(L("Παύση", "Pause"), async () => { held = tick(); until = null; what.textContent = L("Παύση", "Paused"); buttons(); }), btn(rest ? L("Πίσω στη δουλειά", "Back to work") : L("Διάλειμμα τώρα", "Break now"), async () => start(!rest))]
    : [btn(held !== null ? t("Συνέχεια") : t("Ξεκίνα"), async () => held !== null ? start(rest, held) : start(false), "red")]), ...(until || held !== null ? [btn(L("Από την αρχή", "Start over"), async () => { until = held = null; rest = false; what.textContent = L("Έτοιμο", "Ready"); buttons(); tick(); })] : []));
  const set = k => e => { v[k] = Math.min(180, Math.max(1, Number(e.target.value) || 1)); if (!until && held === null) tick(); };
  buttons();
  const minutes = k => { const b = numberBox(k === "work" ? L("Λεπτά δουλειάς", "Minutes of work") : L("Λεπτά διαλείμματος", "Minutes of break"), v[k], set(k), "1"); b.querySelector("input").max = 180; return b; };
  show(true, x.name, extraHead(x), h("div", { class: "box middle" }, h("div", {}, clock, what)), row, h("div", { class: "row" }, minutes("work"), minutes("rest")), homeRow());
  while (me === view && !closed) {
    await pause(250);
    if (me !== view || !until || tick()) continue;
    if (!rest) rounds++;
    beep(0, rest ? 520 : 780); start(!rest); what.textContent += L(`. Έχεις κάνει ${rounds} γύρους.`, `. Rounds done: ${rounds}.`);
    api("break", { rest }).catch(() => {});
  }
}

/* ---------- Πληκτρολόγιο, ήχος, κάμερα ---------- */
const KEYS = ["Escape F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12", "Backquote Digit1 Digit2 Digit3 Digit4 Digit5 Digit6 Digit7 Digit8 Digit9 Digit0 Minus Equal Backspace", "Tab KeyQ KeyW KeyE KeyR KeyT KeyY KeyU KeyI KeyO KeyP BracketLeft BracketRight Backslash",
  "CapsLock KeyA KeyS KeyD KeyF KeyG KeyH KeyJ KeyK KeyL Semicolon Quote Enter", "ShiftLeft IntlBackslash KeyZ KeyX KeyC KeyV KeyB KeyN KeyM Comma Period Slash ShiftRight", "ControlLeft MetaLeft AltLeft Space AltRight ContextMenu ControlRight",
  "Insert Home PageUp Delete End PageDown ArrowUp ArrowLeft ArrowDown ArrowRight", "NumLock NumpadDivide NumpadMultiply NumpadSubtract Numpad7 Numpad8 Numpad9 NumpadAdd Numpad4 Numpad5 Numpad6 Numpad1 Numpad2 Numpad3 Numpad0 NumpadDecimal NumpadEnter"].map(r => r.split(" "));
const keyName = c => ({ Backquote: "`", Minus: "-", Equal: "=", BracketLeft: "[", BracketRight: "]", Backslash: "\\", Semicolon: ";", Quote: "'", Comma: ",", Period: ".", Slash: "/", IntlBackslash: "<>", Escape: "Esc", Backspace: "⌫", ControlLeft: "Ctrl", ControlRight: "Ctrl", ShiftLeft: "Shift", ShiftRight: "Shift", AltLeft: "Alt", AltRight: "Alt Gr", MetaLeft: "Win", ContextMenu: "Menu", ArrowUp: "↑", ArrowDown: "↓", ArrowLeft: "←", ArrowRight: "→", NumpadDivide: "/", NumpadMultiply: "*", NumpadSubtract: "-", NumpadAdd: "+", NumpadDecimal: ".", NumpadEnter: "Enter" })[c] || c.replace(/^(Key|Digit|Numpad)/, "");
async function keysPage() {
  const x = EXTRAS.keys, me = ++view, caps = {}, last = h("p", { class: "lead", role: "status" }, L("Κάνε κλικ στο πλαίσιο και πάτα πλήκτρα. Για να βγεις, κάνε κλικ αλλού ή πάτα Shift + Tab.", "Click the frame and press keys. To leave it, click elsewhere or press Shift + Tab."));
  const board = h("div", { class: "keys", tabindex: "0", role: "application", "aria-label": L("Δοκιμή πλήκτρων", "Key test"), onkeydown: e => { if (e.code === "Tab" && e.shiftKey) return; e.preventDefault(); const c = caps[e.code]; if (c) c.className = "down"; last.textContent = L("Πάτησες: ", "You pressed: ") + (c ? keyName(e.code) : e.key || e.code); }, onkeyup: e => { e.preventDefault(); if (caps[e.code]) caps[e.code].className = "done"; }, onblur: () => Object.values(caps).forEach(c => { if (c.className === "down") c.className = "done"; }) },
    KEYS.map(r => h("div", {}, r.map(c => caps[c] = h("span", {}, keyName(c))))));
  let stream = null, audio = null;
  const video = h("video", { autoplay: "", muted: "", playsinline: "", "aria-label": L("Η κάμερά σου", "Your camera") }), level = h("progress", { max: 100, value: 0, "aria-label": L("Πόσο δυνατά ακούγεσαι", "How loud you are") }), seeing = h("div", { class: "form" }), status = h("p", { class: "lead", role: "status" });
  video.muted = true;
  const off = () => { if (stream) stream.getTracks().forEach(s => s.stop()); if (audio) audio.close(); stream = audio = null; seeing.replaceChildren(); };
  const open = what => async () => {
    off();
    let got;
    try { got = await navigator.mediaDevices.getUserMedia(what); } catch (e) { throw new Error(e.name === "NotFoundError" ? L("Δεν βρέθηκε συσκευή.", "No device found.") : e.name === "NotReadableError" ? L("Τη χρησιμοποιεί άλλο πρόγραμμα. Κλείσε το και δοκίμασε ξανά.", "Another program is using it. Close it and try again.") : L("Δεν δόθηκε άδεια. Δες το εικονίδιο δίπλα στη διεύθυνση του browser.", "Permission wasn't given. Check the icon next to the browser's address.")); }
    if (me !== view) { got.getTracks().forEach(s => s.stop()); return; }
    stream = got; status.textContent = stream.getTracks()[0].label;
    if (what.video) { video.srcObject = stream; seeing.replaceChildren(video); }
    else { audio = new AudioContext(); const ear = audio.createAnalyser(); audio.createMediaStreamSource(stream).connect(ear); const data = new Uint8Array(ear.fftSize); seeing.replaceChildren(h("p", { class: "lead" }, L("Μίλα. Η μπάρα πρέπει να κουνιέται.", "Speak. The bar should move.")), level);
      const mine = audio; (async () => { while (audio === mine && me === view) { ear.getByteTimeDomainData(data); level.value = Math.min(100, Math.max(...data.map(d => Math.abs(d - 128))) * 1.6); await pause(60); } })(); }
  };
  show(false, x.name, extraHead(x), h("section", {}, h("h2", {}, L("Πληκτρολόγιο", "Keyboard")), last, board), h("section", {}, h("h2", {}, L("Ηχεία", "Speakers")), h("div", { class: "row" }, btn(L("Αριστερό", "Left"), async () => beep(-1, 440, 1.2)), btn(L("Δεξί", "Right"), async () => beep(1, 660, 1.2)), btn(L("Και τα δύο", "Both"), async () => beep(0, 550, 1.2)))),
    h("section", {}, h("h2", {}, L("Κάμερα και μικρόφωνο", "Camera and microphone")), h("div", { class: "row" }, btn(L("Δοκίμασε την κάμερα", "Test the camera"), open({ video: true })), btn(L("Δοκίμασε το μικρόφωνο", "Test the microphone"), open({ audio: true })), btn(L("Κλείσ' τα", "Turn off"), async () => { off(); status.textContent = ""; })), status, seeing), homeRow());
  while (me === view && !closed) await pause(300);
  off();
}

/* ---------- Άνοιξέ τα όλα μαζί ---------- */
async function togetherPage(edit) {  // edit: ποια ομάδα αλλάζει, -1 για νέα
  const x = EXTRAS.together, me = ++view, { sets } = await api("sets"); if (me !== view) return;
  const what = i => i.kind === "app" ? L("Πρόγραμμα", "Program") : i.kind === "web" ? L("Σελίδα", "Page") : i.value;
  if (edit === undefined) {
    const said = h("p", { class: "lead", role: "status" }, sets.length ? "" : L("Δεν έχεις ομάδα ακόμα. Φτιάξε την πρώτη.", "You have no group yet. Make the first one."));
    const open = (s, n) => async () => { const r = await api("sets_open", { number: n }); said.className = r.failed.length ? "warn" : "lead"; said.textContent = r.failed.length ? L(`Άνοιξαν ${r.opened}. Δεν άνοιξαν: ${r.failed.join(", ")}`, `Opened ${r.opened}. Didn't open: ${r.failed.join(", ")}`) : L(`Ανοίγουν όλα: ${s.name}`, `Opening them all: ${s.name}`); };
    const drop = (s, n) => async () => { if (confirm(L(`Να βγει η ομάδα «${s.name}»; Τα προγράμματα και τα αρχεία μένουν.`, `Remove the group “${s.name}”? The programs and files stay.`))) { await api("sets", { sets: sets.filter((_, k) => k !== n) }); await togetherPage(); } };
    const named = (b, s) => { b.setAttribute("aria-label", `${b.textContent}: ${s.name}`); return b; };
    show(true, x.name, extraHead(x), said, sets.map((s, n) => h("section", {}, h("h2", {}, s.name), h("p", { class: "lead" }, s.items.map(i => i.name).join(", ")), h("div", { class: "row" }, named(btn(L("Άνοιξέ τα", "Open them"), open(s, n), "red"), s), named(btn(L("Άλλαξέ την", "Edit"), () => togetherPage(n)), s), named(btn(t("Βγάλε"), drop(s, n)), s)))),
      homeRow(btn(L("Νέα ομάδα", "New group"), () => togetherPage(-1), sets.length ? "" : "red")));
    return;
  }
  const old = sets[edit], items = old ? [...old.items] : [], rows = h("ul", { class: "files" });
  const name = h("input", { type: "text", maxlength: "60", autocomplete: "off", placeholder: L("Π.χ. Δουλειά", "E.g. Work"), value: old ? old.name : "" }), page = h("input", { type: "text", maxlength: "2000", autocomplete: "off", spellcheck: "false", placeholder: "www.example.gr" });
  const draw = () => rows.replaceChildren(...(items.length ? items.map((i, n) => h("li", {}, h("div", { class: "size" }, h("div", {}, h("strong", {}, i.name), h("span", { class: "path" }, what(i)))),
    h("button", { class: "btn small wide", type: "button", "aria-label": t("Βγάλε: ") + i.name, onclick: () => { items.splice(n, 1); draw(); } }, t("Βγάλε")))) : [h("li", {}, L("Άδεια ακόμα. Πρόσθεσε κάτι από κάτω.", "Still empty. Add something below."))]));
  const add = i => { if (!items.some(o => o.kind === i.kind && o.value === i.value)) items.push(i); draw(); };
  const path = p => add({ kind: "path", value: p, name: p.split("\\").filter(Boolean).pop() || p });
  const list = h("div", { class: "form" });
  const programs = async () => {
    list.replaceChildren(h("p", { class: "lead", role: "status" }, L("Διαβάζω το μενού Έναρξη…", "Reading the Start menu…")));
    let all; try { all = (await api("apps")).apps; } catch (e) { list.replaceChildren(); throw e; }
    if (me !== view) return;
    const box = h("select", { size: "8", "aria-label": L("Προγράμματα", "Programs") }), fill = q => box.replaceChildren(...all.filter(a => a.name.toLocaleLowerCase(LOCALE).includes(q.toLocaleLowerCase(LOCALE))).map(a => h("option", { value: a.id }, a.name)));
    const put = async () => { const a = all.find(o => o.id === box.value); if (!a) throw new Error(L("Διάλεξε πρώτα ένα πρόγραμμα από τη λίστα", "Pick a program from the list first")); add({ kind: "app", value: a.id, name: a.name }); };
    box.addEventListener("dblclick", act(put)); fill("");
    const find = h("input", { type: "text", autocomplete: "off", oninput: e => fill(e.target.value) });
    list.replaceChildren(h("label", { class: "num" }, L("Ψάξε το πρόγραμμα", "Find the program"), find), box, h("div", { class: "row" }, btn(L("Βάλ' το στην ομάδα", "Add to the group"), put))); find.focus();
  };
  draw();
  show(true, x.name, extraHead(x), h("label", { class: "num" }, L("Όνομα ομάδας", "Group name"), name), h("section", {}, h("h2", {}, L("Τι θα ανοίγει", "What it will open")), rows),
    h("section", {}, h("h2", {}, L("Πρόσθεσε", "Add")), h("div", { class: "row" }, btn(L("Πρόγραμμα", "Program"), programs), btn(L("Αρχείο", "File"), async () => { const r = await api("pick", { title: L("Διάλεξε αρχείο", "Pick a file"), file: true }); if (r.file) path(r.file); }), btn(L("Φάκελο", "Folder"), async () => { const r = await api("pick", { title: t("Διάλεξε φάκελο") }); if (r.folder) path(r.folder); })), list,
      h("label", { class: "num" }, L("Διεύθυνση σελίδας", "Page address"), page), h("div", { class: "row" }, btn(L("Βάλε τη σελίδα", "Add the page"), async () => { const v = page.value.trim(); if (!v) throw new Error(L("Γράψε πρώτα τη διεύθυνση", "Type the address first")); add({ kind: "web", value: v, name: v }); page.value = ""; }))),
    h("div", { class: "row ends" }, btn(L("Άκυρο", "Cancel"), () => togetherPage()), btn(t("Αποθήκευση"), async () => { const now = { name: name.value, items }; await api("sets", { sets: old ? sets.map((s, n) => n === edit ? now : s) : [...sets, now] }); await togetherPage(); }, "red")));
}

/* ---------- Ποντίκι και χειριστήριο ---------- */
const TWICE = 80;  // κανείς δεν πατά δύο φορές σε λιγότερο από 80 χιλιοστά του δευτερολέπτου
function mousePage() {
  const x = EXTRAS.mouse, me = ++view, names = [L("Αριστερό", "Left"), L("Ροδέλα (πάτημα)", "Wheel (press)"), L("Δεξί", "Right"), L("Πίσω", "Back"), L("Μπροστά", "Forward")];
  let count, twice, up, wheel;
  const caps = names.map(() => h("span")), roll = [h("span"), h("span")], say = h("p", { class: "lead", role: "status" });
  const paint = () => {
    caps.forEach((c, i) => { c.textContent = `${names[i]}: ${count[i]}`; });
    roll.forEach((c, i) => { c.textContent = `${i ? L("Ροδέλα κάτω", "Wheel down") : L("Ροδέλα πάνω", "Wheel up")}: ${wheel[i]}`; if (wheel[i]) c.className = "done"; });
    const bad = twice.reduce((a, b) => a + b, 0);
    say.className = bad > 1 ? "warn" : "lead";
    say.textContent = bad ? L(`Ύποπτα διπλά κλικ: ${bad} (${names.filter((_, i) => twice[i]).join(", ")}). ${bad > 1 ? "Αν πατούσες μία φορά, ο διακόπτης του ποντικιού έχει φθαρεί." : "Συνέχισε με αργά κλικ για σιγουριά."}`, `Suspicious double clicks: ${bad} (${names.filter((_, i) => twice[i]).join(", ")}). ${bad > 1 ? "If you pressed only once, the switch in the mouse is worn." : "Go on with slow clicks to be sure."}`)
      : count[0] >= 20 ? L("Καθαρό: 20 κλικ χωρίς διπλό.", "Clean: 20 clicks without a double.") : L("Κάνε 20 αργά κλικ μέσα στο πλαίσιο και δοκίμασε και τα άλλα κουμπιά.", "Click slowly 20 times inside the frame and try the other buttons too.");
  };
  const zero = () => { count = names.map(() => 0); twice = names.map(() => 0); up = names.map(() => -1e9); wheel = [0, 0]; [...caps, ...roll].forEach(c => { c.className = ""; }); paint(); };
  const stop = e => e.preventDefault();
  const pad = h("div", { class: "keys pad", role: "group", "aria-label": L("Δοκιμή ποντικιού", "Mouse test"), oncontextmenu: stop, onauxclick: stop,
    onmousedown: e => { e.preventDefault(); if (e.button > 4) return; if (e.timeStamp - up[e.button] < TWICE) twice[e.button]++; count[e.button]++; caps[e.button].className = "down"; paint(); },
    onmouseup: e => { e.preventDefault(); if (e.button > 4) return; up[e.button] = e.timeStamp; caps[e.button].className = "done"; },
    onmouseleave: () => caps.forEach(c => { if (c.className === "down") c.className = "done"; }) }, h("div", {}, caps), h("div", {}, roll));
  pad.addEventListener("wheel", e => { e.preventDefault(); if (e.deltaY) wheel[e.deltaY > 0 ? 1 : 0]++; paint(); }, { passive: false });
  zero();

  const none = L("Δεν βλέπω χειριστήριο. Σύνδεσέ το και πάτα ένα κουμπί του.", "I see no controller. Connect it and press one of its buttons.");
  const title = h("p", { class: "lead", role: "status" }, none), box = h("div", { class: "form" }), result = h("p", { class: "lead", role: "status" });
  const pads = () => [...navigator.getGamepads()].filter(Boolean), axisName = i => i < 4 ? L(`${i < 2 ? "Αριστερός" : "Δεξιός"} μοχλός, ${i % 2 ? "πάνω-κάτω" : "πλάγια"}`, `${i < 2 ? "Left" : "Right"} stick, ${i % 2 ? "up-down" : "sideways"}`) : L(`Άξονας ${i + 1}`, `Axis ${i + 1}`);
  let shape = "", cells = [], bars = [];
  const drift = btn(L("Μέτρησε αν ξεφεύγει ο μοχλός", "Measure stick drift"), async () => {
    const g = pads()[0]; if (!g) throw new Error(none);
    const worst = g.axes.map(() => 0);
    result.className = "lead"; result.textContent = L("Μην αγγίζεις τους μοχλούς για 3 δευτερόλεπτα…", "Don't touch the sticks for 3 seconds…");
    for (let i = 0; i < 60; i++) { await pause(50); if (me !== view) return; const now = pads()[0]; if (!now) { result.textContent = none; return; } now.axes.slice(0, 4).forEach((a, n) => { worst[n] = Math.max(worst[n], Math.abs(a)); }); }
    const top = Math.round(Math.max(0, ...worst) * 100), where = axisName(worst.indexOf(Math.max(...worst)));
    result.className = top > 15 ? "warn" : "lead";
    result.textContent = top > 15 ? L(`Ξεφεύγει ${top}%: ${where}. Στα παιχνίδια θα φαίνεται σαν να τον σπρώχνεις.`, `It drifts ${top}%: ${where}. In games it will look as if you were pushing it.`) : top > 6 ? L(`Ξεφεύγει λίγο, ${top}%. Τα περισσότερα παιχνίδια το αγνοούν.`, `It drifts slightly, ${top}%. Most games ignore that.`) : L(`Εντάξει. Μένει στο κέντρο (${top}%).`, `Fine. It stays in the centre (${top}%).`);
  });
  const build = g => {
    cells = g.buttons.map((_, i) => h("span", {}, String(i + 1))); bars = g.axes.map((_, i) => h("progress", { max: 200, value: 100, "aria-label": axisName(i) }));
    box.replaceChildren(h("div", { class: "keys" }, h("div", {}, cells)), ...bars.map((b, i) => h("label", { class: "num" }, axisName(i), b)), h("div", { class: "row" }, drift), result);
  };
  show(false, x.name, extraHead(x), h("section", {}, h("h2", {}, L("Ποντίκι", "Mouse")), say, pad, h("div", { class: "row" }, btn(L("Μηδένισε", "Reset"), async () => zero()))),
    h("section", {}, h("h2", {}, L("Χειριστήριο παιχνιδιών", "Game controller")), title, box), homeRow());
  (async () => {
    while (me === view && !closed) {
      const g = pads()[0], now = g ? `${g.id}|${g.buttons.length}|${g.axes.length}` : "";
      if (now !== shape) { shape = now; title.textContent = g ? g.id : none; result.textContent = ""; if (g) build(g); else box.replaceChildren(); }
      if (g) { g.buttons.forEach((b, i) => { if (b.pressed) cells[i].className = "down"; else if (cells[i].className === "down") cells[i].className = "done"; }); g.axes.forEach((a, i) => { bars[i].value = 100 + a * 100; }); }
      await pause(40);
    }
  })();
}

/* ---------- Καμένα pixel ---------- */
function pixelsPage() {
  const x = EXTRAS.pixels; view++;
  const go = async () => {
    const colours = ["#000", "#fff", "#f00", "#0f0", "#00f", "#808080"], sheet = h("div", { class: "sheet", tabindex: "0", role: "button", "aria-label": L("Επόμενο χρώμα", "Next colour") });
    let i = 0;
    const paint = () => { sheet.style.background = colours[i % colours.length]; }, next = () => { i++; if (i >= colours.length) end(); else paint(); };
    const end = () => { document.removeEventListener("fullscreenchange", gone); sheet.remove(); if (document.fullscreenElement) document.exitFullscreen(); }, gone = () => { if (!document.fullscreenElement) end(); };
    sheet.addEventListener("click", next); sheet.addEventListener("keydown", e => { if ([" ", "Enter", "ArrowRight"].includes(e.key)) { e.preventDefault(); next(); } else if (e.key === "Escape") end(); });
    document.body.append(sheet); paint(); sheet.focus();
    try { await sheet.requestFullscreen(); sheet.focus(); document.addEventListener("fullscreenchange", gone); } catch { end(); throw new Error(L("Ο browser δεν άφησε την πλήρη οθόνη. Πάτα F11 και δοκίμασε ξανά.", "The browser refused full screen. Press F11 and try again.")); }
  };
  show(true, x.name, extraHead(x), h("p", {}, L("Κλικ ή κενό για το επόμενο χρώμα. Esc για έξοδο. Μετά από 6 χρώματα κλείνει μόνο του.", "Click or space for the next colour. Esc to leave. After 6 colours it closes by itself.")), h("p", { class: "lead" }, L("Μια κουκκίδα που μένει μαύρη είναι καμένο pixel. Αν μένει πάντα κόκκινη, πράσινη ή μπλε, είναι κολλημένο.", "A dot that stays black is a dead pixel. If it is always red, green or blue, it is stuck.")), homeRow(btn(t("Ξεκίνα"), go, "red")));
}

// Εξηγήσεις κουμπιών για τις σελίδες αυτού του αρχείου και του extra.js. Τις δείχνει το nexus-tips.js.
const EXTRA_TIPS = [
  [L("Αντιγραφή", "Copy"), L("Μπαίνει στο πρόχειρο. Μετά πάτα Ctrl + V όπου το θέλεις.", "Goes to the clipboard. Then press Ctrl + V where you want it.")],
  [L("Αντιγραφή εντολής", "Copy command"), L("Για να την τρέξεις εσύ στο Τερματικό των Windows", "So you can run it yourself in Windows Terminal")],
  [L("Συντόμευση", "Shortcut"), L("Βάζει ένα εικονίδιο στην επιφάνεια εργασίας", "Puts an icon on the desktop")],
  [L("Άνοιξέ το", "Open it"), L("Ανοίγει το παράθυρο των Windows", "Opens the Windows page")],
  [L("Άνοιξε", "Open"), L("Ανοίγει στο internet, σε νέα καρτέλα", "Opens on the internet, in a new tab")],
  [t("Δείξε"), L("Ανοίγει τον φάκελό του στα Windows", "Opens its folder in Windows")],
  [L("Αποθήκευση για Excel", "Save for Excel"), L("Κατεβάζει τον πίνακα σε αρχείο CSV, στις Λήψεις", "Saves the table as a CSV file, in Downloads")],
  [L("Αποθήκευση ως εικόνα", "Save as picture"), L("Κατεβάζει το QR σε PNG, στις Λήψεις", "Saves the QR as PNG, in Downloads")],
  [L("Εκτύπωση", "Print"), L("Τυπώνει μόνο την κάρτα με το QR", "Prints only the card with the QR")],
  [L("Ξανά", "Again"), L("Γυρίζει στις επιλογές", "Goes back to the choices")],
  [L("Σβήσε το ιστορικό", "Clear the history"), L("Ρωτά πρώτα. Μετά δεν γυρίζει πίσω.", "Asks first. After that it can't be undone.")],
  [L("Σταμάτα", "Stop"), L("Σταματά την παρακολούθηση. Όσα σημείωσε μένουν.", "Stops watching. What it recorded stays.")],
  [L("Άνοιξέ τον", "Wake it"), L("Στέλνει σήμα στον υπολογιστή να ανοίξει", "Sends the computer a signal to turn on")],
  [L("Κλείσ' το", "Close it"), L("Το κινητό δεν μπορεί πια να στείλει", "The phone can no longer send")],
  [L("Φτιάξε το QR", "Make the QR"), L("Φτιάχνεται εδώ, δεν στέλνεται πουθενά", "It's made here and sent nowhere")],
  [L("Άλλον", "Another"), L("Φτιάχνει νέο κωδικό", "Makes a new password")],
  [L("Σύγκρινε", "Compare"), L("Δείχνει τις γραμμές που διαφέρουν", "Shows the lines that differ")],
  [L("ΚΕΦΑΛΑΙΑ", "CAPITALS"), L("Όλα κεφαλαία, χωρίς τόνους", "All capitals, without accents")], [L("πεζά", "lower case"), L("Όλα μικρά", "All lower case")],
  [L("Πρώτο Γράμμα", "First Letters"), L("Κεφαλαίο στην αρχή κάθε λέξης", "A capital at the start of every word")], [L("Κανονική πρόταση", "Normal sentence"), L("Κεφαλαίο μόνο στην αρχή κάθε πρότασης", "A capital only at the start of each sentence")],
  [L("Πιο κοντά", "Closer"), L("Μεγαλώνει τον χάρτη. Μπορείς και να τον σύρεις.", "Zooms in. You can also drag the map.")], [L("Πιο μακριά", "Farther"), L("Μικραίνει τον χάρτη", "Zooms out")], [L("Όλοι οι τόποι", "All places"), L("Γυρίζει εκεί που φαίνονται όλοι", "Goes back to where all of them show")],
  [L("Παύση", "Pause"), L("Κρατά τον χρόνο που έμεινε", "Keeps the time that is left")], [L("Από την αρχή", "Start over"), L("Μηδενίζει το ρολόι", "Resets the clock")],
  [L("Διάλειμμα τώρα", "Break now"), L("Ξεκινά το διάλειμμα πριν τελειώσει η ώρα", "Starts the break before time is up")], [L("Πίσω στη δουλειά", "Back to work"), L("Τελειώνει το διάλειμμα τώρα", "Ends the break now")],
  [L("Βρες ποιος το κρατά", "Find what holds it"), L("Κοιτάζει ποια προγράμματα έχουν ανοιχτό κάτι από τον δίσκο. Δεν κλείνει τίποτα.", "Looks for programs that have something open on the drive. Closes nothing.")],
  [L("Βρες τι το κρατά", "Find what is holding it"), L("Κοιτάζει ποια προγράμματα το έχουν ανοιχτό. Δεν κλείνει τίποτα.", "Looks for programs that have it open. Closes nothing.")], [L("Σύγκρινέ τους", "Compare them"), L("Διαβάζει τους δύο φακέλους. Δεν αλλάζει κανέναν.", "Reads both folders. Changes neither.")],
  [L("Μάζεψέ τα", "Collect them"), L("Φτιάχνει έναν νέο φάκελο. Δεν κάνει format.", "Makes a new folder. It doesn't reinstall Windows.")], [L("Βρες τι φταίει", "Find what is wrong"), L("Δοκιμάζει να γράψει ένα μικρό αρχείο, που σβήνεται αμέσως", "Tries to write a small file, removed at once")], [L("Εκτύπωση", "Print"), L("Ανοίγει το παράθυρο εκτύπωσης με όλη τη λίστα", "Opens the print window with the whole list")],
  [L("Άνοιξέ τα", "Open them"), L("Ανοίγει τώρα όλα όσα έχει η ομάδα", "Opens everything in the group now")], [L("Άλλαξέ την", "Edit"), L("Προσθέτεις ή βγάζεις πράγματα από την ομάδα", "Add or remove things from the group")], [L("Νέα ομάδα", "New group"), L("Ξεκινά μια άδεια ομάδα", "Starts an empty group")],
  [L("Βάλ' το στην ομάδα", "Add to the group"), L("Προσθέτει το πρόγραμμα που διάλεξες", "Adds the program you picked")], [L("Βάλε τη σελίδα", "Add the page"), L("Προσθέτει τη διεύθυνση στην ομάδα", "Adds the address to the group")], [L("Πρόγραμμα", "Program"), L("Διαλέγεις από το μενού Έναρξη", "Pick from the Start menu")], [L("Φάκελο", "Folder"), L("Θα ανοίγει σε παράθυρο των Windows", "It will open in a Windows window")],
  [L("Μηδένισε", "Reset"), L("Ξεκινά το μέτρημα των κλικ από την αρχή", "Starts counting the clicks again")], [L("Μέτρησε αν ξεφεύγει ο μοχλός", "Measure stick drift"), L("Άφησε τους μοχλούς ήσυχους για 3 δευτερόλεπτα", "Leave the sticks alone for 3 seconds")],
  [L("Αριστερό", "Left"), L("Ένας ήχος μόνο από αριστερά", "A sound only from the left")], [L("Δεξί", "Right"), L("Ένας ήχος μόνο από δεξιά", "A sound only from the right")], [L("Και τα δύο", "Both"), L("Ένας ήχος και από τα δύο", "A sound from both")],
  [L("Δοκίμασε την κάμερα", "Test the camera"), L("Ο browser θα ζητήσει άδεια. Δεν γράφεται βίντεο.", "The browser will ask for permission. No video is recorded.")], [L("Δοκίμασε το μικρόφωνο", "Test the microphone"), L("Ο browser θα ζητήσει άδεια. Δεν γράφεται ήχος.", "The browser will ask for permission. No sound is recorded.")], [L("Κλείσ' τα", "Turn off"), L("Κλείνει κάμερα και μικρόφωνο", "Turns off camera and microphone")]
];

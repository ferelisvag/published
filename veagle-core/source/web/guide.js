"use strict";
/* Η σελίδα «Οδηγός»: η ιστορία, πώς δουλεύει, και όλα τα εργαλεία αναλυτικά. Τα κείμενα κάθε εργαλείου είναι τα ίδια που
   φαίνονται στο πλάι του (GUIDES, EXTRAS, tool.json), οπότε ό,τι νέο μπει στο CATALOG εμφανίζεται κι εδώ μόνο του. */
const STORY = [
  L("Μου αρέσει να λύνω καθημερινά προβλήματα. Και κυρίως, να κάνω τη ζωή μου πιο εύκολη.", "I like solving everyday problems. And above all, making my life easier."),
  L("Έτσι βγήκαν αυτές οι εφαρμογές: μία μία, συνήθως για κάτι που δυσκόλευε εμένα. Μια φωτογραφία που δεν ανοίγει, ένας γεμάτος δίσκος, ένα internet που κολλάει: μικρά πράγματα που τρώνε την ώρα μας.", "That is how these apps came about: one at a time, usually for something that was giving me trouble. A photo that won't open, a full drive, internet that gets stuck: small things that eat up our time."),
  L("Με τον καιρό μαζεύτηκαν πολλές. Το Veagle Core τις βάζει όλες σε ένα μέρος, για να μη χρειάζεται να θυμάσαι πού είναι η καθεμία.", "Over time there were a lot of them. Veagle Core puts them all in one place, so you don't have to remember where each one is."),
  L("Θέλω να είναι για όλους, όχι μόνο για όσους ξέρουν από υπολογιστές. Γι' αυτό μιλά απλά, σου δείχνει τι θα γίνει πριν γίνει και αφήνει εσένα να αποφασίσεις.", "I want it to be for everyone, not only for people who know computers. That is why it speaks plainly, shows you what will happen before it happens, and leaves the decision to you.")
];
const KIND_HELP = {
  read: L("Κοιτά και σου δείχνει. Δεν αλλάζει τίποτα.", "Looks and shows you. Changes nothing."), copy: L("Γράφει καινούρια αρχεία δίπλα. Τα αρχικά μένουν όπως είναι.", "Writes new files alongside. The originals stay as they are."),
  change: L("Μετακινεί ή μετονομάζει δικά σου αρχεία. Πρώτα βλέπεις προεπισκόπηση.", "Moves or renames your own files. You see a preview first."), test: L("Κάνει μια δοκιμή και σου λέει το αποτέλεσμα.", "Runs a test and tells you the result."),
  net: L("Βγαίνει στο internet για να απαντήσει, μόνο όταν το ξεκινήσεις.", "Goes on the internet for the answer, only when you start it."), lan: L("Μιλά με άλλες συσκευές στο σπίτι σου, μόνο όταν το ξεκινήσεις.", "Talks to other devices in your home, only when you start it."),
  page: L("Ό,τι γράψεις μένει στη σελίδα και χάνεται όταν φύγεις.", "What you type stays on the page and is gone when you leave."), keep: L("Θυμάται μια λίστα, μόνο σε αυτόν τον υπολογιστή.", "Remembers a list, only on this computer."),
  set: L("Ανοίγει ή αλλάζει μια ρύθμιση που διαλέγεις εσύ.", "Opens or changes a setting that you choose."), many: L("Ανοίγει μια ολόκληρη εφαρμογή με πολλά εργαλεία.", "Opens a whole app with many tools."), web: L("Η σελίδα του είναι στο internet και ανοίγει σε νέα καρτέλα.", "Its page is on the internet and opens in a new tab.")
};
const guideOf = x => { const [kind, id] = x.key.split("/"); return kind === "x" ? EXTRAS[id] : kind === "tool" || x.key === "backup" ? GUIDES[x.key] || tools.find(i => i.id === id).guide : GUIDES[kind === "app" ? id : kind]; };
function guidePage() {
  view++;
  const all = [...items().values()], said = h("p", { role: "status" }), list = (title, rows) => h("section", {}, h("h4", {}, title), h("ul", {}, rows.map(r => h("li", {}, r))));
  const one = x => {
    const g = guideOf(x);
    const box = h("details", { class: "tool c-" + x.cat.id }, h("summary", {}, icon(x.icon), h("span", {}, h("strong", {}, x.name), h("small", {}, x.desc)), h("span", { class: "kind " + x.kind }, KINDS[x.kind])),
      h("div", { class: "inside" }, list(t("Τι θα χρειαστείς"), g.need), list(t("Τι θα συναντήσεις"), g.see), list(t("Καλό να ξέρεις"), g.know)), h("p", {}, h("a", { class: "btn small", href: "#" + x.key, "aria-label": L(`Άνοιξε: ${x.name}`, `Open: ${x.name}`) }, L("Πήγαινε στο εργαλείο", "Go to the tool"))));
    box.words = fold([x.name, x.desc, x.words, ...g.need, ...g.see, ...g.know].join(" ")); return box;
  };
  const groups = CATALOG.map(cat => h("section", { class: "c-" + cat.id, "data-cat": cat.id }, h("h3", { class: "lit", tabindex: "-1" }, icon(cat.icon), cat.name), h("p", { class: "path" }, cat.desc), all.filter(x => x.cat === cat).map(one)));
  const boxes = groups.flatMap(g => [...g.querySelectorAll(".tool")]);
  const find = h("input", { type: "search", "aria-label": L("Ψάξε μέσα στον οδηγό", "Search the guide"), autocomplete: "off", placeholder: L("Ψάξε μέσα στον οδηγό", "Search the guide"), oninput: () => sift() });
  const sift = () => {
    const words = fold(find.value).split(/\s+/).filter(Boolean); let n = 0;
    for (const b of boxes) { b.hidden = !words.every(w => b.words.includes(w)); if (!b.hidden) n++; }
    for (const g of groups) g.hidden = !g.querySelector(".tool:not([hidden])");
    said.textContent = !words.length ? "" : n ? L(`Ταιριάζουν ${n}`, `${n} match`) : L("Δεν βρέθηκε κάτι. Δοκίμασε άλλη λέξη.", "Nothing found. Try another word.");
  };
  const every = open => () => { for (const b of boxes) b.open = open; };
  const jump = cat => h("button", { class: "btn small c-" + cat.id, type: "button", onclick: () => {
    if (find.value) { find.value = ""; sift(); }
    const g = groups.find(g => g.dataset.cat === cat.id); g.scrollIntoView(); g.querySelector("h3").focus({ preventScroll: true });
  } }, icon(cat.icon), cat.name);
  const count = all.length;
  show(false, L("Οδηγός", "Guide"), heading(L("Οδηγός", "Guide"), L(`Όλα μαζεμένα: γιατί υπάρχει το Veagle Core, πώς δουλεύει και τι κάνει το καθένα από τα ${count} εργαλεία.`, `Everything in one place: why Veagle Core exists, how it works and what each of the ${count} tools does.`)),
    h("section", { class: "story hud", "aria-labelledby": "story" }, h("img", { src: "eagle-white.png", alt: "" }), h("div", {}, h("h2", { id: "story" }, L("Γιατί τις έφτιαξα", "Why I made them")), STORY.map(p => h("p", {}, p)), h("p", { class: "sign" }, "Vagelis Ferelis"))),
    h("section", {}, h("h2", {}, L("Πώς δουλεύει", "How it works")), h("ol", { class: "how" }, [
      [L("Βρες το εργαλείο", "Find the tool"), L("Γράψε στην αρχική τι θέλεις με δικά σου λόγια ή διάλεξε κατηγορία. Με το αστεράκι κρατάς μπροστά όσα χρησιμοποιείς.", "On the home page, type what you want in your own words or pick a category. The star keeps the ones you use up front.")],
      [L("Διάλεξε τι θα δουλέψει", "Choose what to work on"), L("Σύρε έναν φάκελο ή τα αρχεία πάνω στη σελίδα, ή πάτα το κουμπί για να τα βρεις.", "Drag a folder or the files onto the page, or press the button to find them.")],
      [L("Δες πρώτα τι θα γίνει", "See first what will happen"), L("Όσα πειράζουν αρχεία δείχνουν προεπισκόπηση. Ως εκεί δεν έχει αλλάξει τίποτα.", "Those that touch files show a preview. Up to that point nothing has changed.")],
      [L("Πάτα το κόκκινο κουμπί", "Press the red button"), L("Μόνο αν συμφωνείς. Στο τέλος βλέπεις τι έγινε και τι δεν έγινε.", "Only if you agree. At the end you see what was done and what wasn't.")]
    ].map(([a, b]) => h("li", { class: "hud" }, h("strong", {}, a), h("span", {}, b))))),
    h("section", {}, h("h2", {}, L("Αν κάτι δεν πάει όπως ήθελες", "If something isn't what you wanted")), h("ul", { class: "plain" }, [
      L("Άνοιξε το «Ιστορικό». Όσα μετακινούν ή μετονομάζουν αρχεία έχουν κουμπί για αναίρεση.", "Open “History”. Tools that move or rename files have an undo button."),
      L("Τίποτα δεν σβήνεται για πάντα από εδώ. Ό,τι φεύγει, πάει σε φάκελο ή στον Κάδο Ανακύκλωσης.", "Nothing is deleted for good from here. Whatever goes, goes to a folder or to the Recycle Bin."),
      L("Αν κολλήσεις, γράψε στο info@ferelis.gr τι έκανες και τι είδες.", "If you get stuck, write to info@ferelis.gr with what you did and what you saw.")].map(x => h("li", {}, x)))),
    h("section", {}, h("h2", {}, L("Τι σημαίνουν οι ετικέτες", "What the labels mean")), h("dl", {}, Object.keys(KINDS).map(k => h("div", {}, h("dt", {}, h("span", { class: "kind " + k }, KINDS[k])), h("dd", {}, KIND_HELP[k]))))),
    h("section", {}, h("h2", {}, L("Όλα τα εργαλεία", "All the tools")), h("nav", { class: "row", "aria-label": L("Κατηγορίες οδηγού", "Guide categories") }, CATALOG.map(jump)),
      h("div", { class: "row" }, find, btn(L("Άνοιξέ τα όλα", "Open all"), every(true), "small"), btn(L("Κλείσ' τα όλα", "Close all"), every(false), "small")), said),
    h("div", { class: "manual" }, groups));
}

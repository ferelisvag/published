"use strict";
/* Ελληνικά και αγγλικά. Γράφουμε ελληνικά: t("κείμενο") ή t`Βρέθηκαν ${n} αρχεία`. Τα αγγλικά είναι στο en.js, με κλειδί «Βρέθηκαν {0} αρχεία». */
const ENGLISH = document.documentElement.lang === "en", LOCALE = ENGLISH ? "en-GB" : "el-GR";
function t(text, ...values) {
  const key = typeof text === "string" ? text : text.reduce((a, part, i) => a + "{" + (i - 1) + "}" + part);
  const out = ENGLISH && EN[key] || key;
  return typeof text === "string" ? out : out.replace(/\{(\d+)\}/g, (_, i) => values[i]);
}
// Για τα extra.js και small.js: και οι δύο γλώσσες δίπλα δίπλα.
const L = (el, en) => ENGLISH ? en : el;
const deepT = x => typeof x === "string" ? t(x) : Array.isArray(x) ? x.map(deepT) : x && typeof x === "object" ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, deepT(v)])) : x;
// Τα σταθερά κείμενα του index.html
if (ENGLISH) {
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) { const text = walk.currentNode.data.trim(); if (EN[text]) walk.currentNode.data = walk.currentNode.data.replace(text, () => EN[text]); }
  for (const el of document.querySelectorAll("[aria-label]")) el.setAttribute("aria-label", t(el.getAttribute("aria-label")));
}
document.getElementById("lang").textContent = ENGLISH ? "Ελληνικά" : "English";
document.getElementById("lang").lang = ENGLISH ? "el" : "en";

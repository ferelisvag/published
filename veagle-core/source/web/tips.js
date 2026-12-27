"use strict";
/* Μια μικρή εξήγηση για κάθε κουμπί: εμφανίζεται όταν αφήνεις το ποντίκι πάνω του ή φτάνεις εκεί με το Tab.
   Κοινό για το Veagle Core, το Veagle PC Pulse και το Veagle Toolkit. Κάθε εφαρμογή δίνει τη δική της tipFor(στοιχείο). */
function startTips(tipFor) {
  const box = document.createElement("div");
  let el = null, timer = null;
  startTips.find = tipFor;  // για έλεγχο ποια κουμπιά δεν έχουν εξήγηση
  box.id = "tipbox"; box.setAttribute("role", "tooltip"); box.hidden = true;
  Object.assign(box.style, { position: "fixed", zIndex: "1000", maxWidth: "min(300px, calc(100vw - 16px))", padding: "8px 12px", borderRadius: "8px", background: "#11161b", color: "#e7ecf3",
    border: "1px solid #6b7686", boxShadow: "0 6px 20px rgba(0,0,0,.5)", font: "400 14px/1.45 'IBM Plex Sans',system-ui,sans-serif", letterSpacing: "normal", textTransform: "none", textAlign: "left", pointerEvents: "none" });
  const hide = () => { clearTimeout(timer); if (el) el.removeAttribute("aria-describedby"); el = null; box.hidden = true; };
  const show = (target, text) => {
    if (!target.isConnected) return hide();
    (target.closest("dialog") || document.fullscreenElement || document.body).append(box);
    box.textContent = text; box.hidden = false; target.setAttribute("aria-describedby", "tipbox");
    const r = target.getBoundingClientRect(), b = box.getBoundingClientRect(), above = r.top - b.height - 8;
    box.style.left = Math.max(8, Math.min(r.left + r.width / 2 - b.width / 2, document.documentElement.clientWidth - b.width - 8)) + "px";
    box.style.top = (above >= 8 ? above : Math.min(r.bottom + 8, innerHeight - b.height - 8)) + "px";
  };
  const find = node => {
    for (let x = node; x && x.nodeType === 1 && x !== document.body; x = x.parentElement) { const text = tipFor(x); if (text) return [x, text]; }
    return null;
  };
  const over = (node, wait) => {
    const hit = node && node.nodeType === 1 && find(node);
    if (!hit) return hide();
    if (hit[0] === el) return;
    hide(); el = hit[0]; timer = setTimeout(show, wait, ...hit);
  };
  addEventListener("pointerover", ev => { if (ev.pointerType !== "touch") over(ev.target, 400); });
  addEventListener("focusin", ev => { if (ev.target.matches && ev.target.matches(":focus-visible")) over(ev.target, 0); });
  addEventListener("focusout", hide);
  addEventListener("pointerdown", hide);
  addEventListener("scroll", hide, true);
  addEventListener("keydown", ev => { if (ev.key === "Escape") hide(); });
  document.documentElement.addEventListener("pointerleave", hide);
}

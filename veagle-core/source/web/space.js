"use strict";
/* Το κινούμενο φόντο, όπως στο ferelis.gr/ferelisapps: αστέρια σε βάθος που ακολουθούν λίγο το ποντίκι, σπάνια ένα πεφταστέρι,
   και στην αρχική η σφαίρα δικτύου πίσω από τον αετό. Είναι μόνο διακόσμηση.
   Σταματά με το κουμπί επάνω δεξιά, όταν δεν φαίνεται η καρτέλα και όταν τα Windows έχουν κλειστά τα εφέ κίνησης. */
const CALM = matchMedia("(prefers-reduced-motion:reduce)").matches;
const space = { still: false, clock: 4000, last: 0, tx: 0, ty: 0, mx: 0, my: 0 };
const sky = document.createElement("canvas"), globe = document.createElement("canvas");
sky.id = "sky"; globe.className = "globe"; sky.setAttribute("aria-hidden", "true"); globe.setAttribute("aria-hidden", "true");
document.body.prepend(sky);

/* ---------- Αστέρια ---------- */
let stars3d = [], shot = null, nextShot = 9000, wide = 0, high = 0;
const wrap = (v, max) => (v % max + max) % max;
function fit() {
  const scale = Math.min(devicePixelRatio || 1, 1.5);
  wide = innerWidth; high = innerHeight; sky.width = wide * scale; sky.height = high * scale;
  sky.getContext("2d").setTransform(scale, 0, 0, scale, 0, 0);
  stars3d = Array.from({ length: Math.min(700, Math.round(wide * high / 3600)) }, () => ({ x: Math.random() * wide, y: Math.random() * high, z: Math.random() ** 1.8, twinkle: Math.random() * 6.28, cool: Math.random() < .22 }));
}
function drawSky(time) {
  const c = sky.getContext("2d"), down = scrollY;
  c.clearRect(0, 0, wide, high);
  for (const s of stars3d) {
    c.globalAlpha = (.18 + .7 * s.z) * (.75 + .25 * Math.sin(time / 700 + s.twinkle)); c.fillStyle = s.cool ? "#96dcff" : "#e7ecf3";
    c.fillRect(wrap(s.x - time * .003 * s.z - space.mx * 40 * s.z, wide), wrap(s.y - down * .12 * s.z - space.my * 30 * s.z, high), .5 + 1.4 * s.z, .5 + 1.4 * s.z);
  }
  c.globalAlpha = 1;
  if (!shot && time > nextShot) { shot = { from: time, x: wide * (.1 + Math.random() * .8), y: Math.random() * high * .4, dx: -200 - Math.random() * 200, dy: 120 + Math.random() * 100 }; nextShot = time + 9000 + Math.random() * 12000; }
  if (!shot) return;
  const k = (time - shot.from) / 900, x = shot.x + shot.dx * k, y = shot.y + shot.dy * k;
  if (k >= 1) { shot = null; return; }
  const tail = c.createLinearGradient(x, y, x - shot.dx * .25, y - shot.dy * .25);
  tail.addColorStop(0, `rgba(255,255,255,${.8 * (1 - k)})`); tail.addColorStop(1, "rgba(255,255,255,0)");
  c.strokeStyle = tail; c.lineWidth = 1.2; c.beginPath(); c.moveTo(x, y); c.lineTo(x - shot.dx * .25, y - shot.dy * .25); c.stroke();
}

/* ---------- Σφαίρα δικτύου: 64 σημεία, το καθένα με τα 3 πιο κοντινά του, και 8 κόκκινοι κόμβοι ---------- */
const MESH = (() => {
  let seed = 5; const random = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
  const away = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2, turn = Math.PI * (3 - Math.sqrt(5));
  const points = Array.from({ length: 64 }, (_, i) => {
    const y = 1 - 2 * (i + .5) / 64, r = Math.sqrt(1 - y * y), p = [Math.cos(i * turn) * r, y, Math.sin(i * turn) * r].map(v => v + (random() - .5) * .18), size = Math.hypot(...p);
    return p.map(v => v / size);
  });
  const nearest = (i, among, n) => among.filter(j => j !== i).sort((a, b) => away(points[i], points[a]) - away(points[i], points[b])).slice(0, n);
  const pairs = (from, n) => [...new Set(from.flatMap(i => nearest(i, from, n).map(j => Math.min(i, j) + "-" + Math.max(i, j))))].map(k => k.split("-").map(Number));
  const all = points.map((_, i) => i), hubs = [0];
  while (hubs.length < 8) hubs.push(all.filter(i => !hubs.includes(i)).sort((a, b) => Math.min(...hubs.map(j => away(points[b], points[j]))) - Math.min(...hubs.map(j => away(points[a], points[j]))))[0]);
  return { points, hubs: new Set(hubs), thin: pairs(all, 3), red: pairs(hubs, 3) };
})();
function drawGlobe(time) {
  const scale = Math.min(devicePixelRatio || 1, 2), size = globe.clientWidth, full = Math.round(size * scale);
  if (!size) return;
  if (globe.width !== full) globe.width = globe.height = full;
  const c = globe.getContext("2d"), mid = size / 2, R = size * .389, u = size / 360;
  c.setTransform(scale, 0, 0, scale, 0, 0); c.clearRect(0, 0, size, size);
  // Πίσω από τον αετό όλα σβήνουν απαλά, για να ξεχωρίζει.
  const fade = (x, y) => { const d = Math.hypot((x - mid) / (size * .313), (y - mid) / (size * .33)); return d >= 1 ? 1 : d <= .72 ? .2 : .2 + .8 * (d - .72) / .28; };
  const angle = time * .00012 + space.mx * .9, tilt = .45 + space.my * .35, cA = Math.cos(angle), sA = Math.sin(angle), cT = Math.cos(tilt), sT = Math.sin(tilt);
  const at = MESH.points.map(([x, y, z]) => { const z1 = z * cA - x * sA; return [mid + R * (x * cA + z * sA), mid - R * (y * cT - z1 * sT), (y * sT + z1 * cT + 1) / 2]; });
  const line = (list, color, low, more, width) => {
    c.strokeStyle = color; c.lineWidth = width;
    for (const [i, j] of list) for (let s = 0; s < 6; s++) {
      const p = at[i], q = at[j], x = p[0] + (q[0] - p[0]) * s / 6, y = p[1] + (q[1] - p[1]) * s / 6, dx = (q[0] - p[0]) / 6, dy = (q[1] - p[1]) / 6;
      c.globalAlpha = (low + more * (p[2] + q[2]) / 2) * fade(x + dx / 2, y + dy / 2); c.beginPath(); c.moveTo(x, y); c.lineTo(x + dx, y + dy); c.stroke();
    }
  };
  const dot = (x, y, r, color, alpha) => { c.globalAlpha = alpha; c.fillStyle = color; c.beginPath(); c.arc(x, y, r, 0, 6.2832); c.fill(); };
  c.globalAlpha = .9; c.strokeStyle = "#3c4c64"; c.lineWidth = 1; c.beginPath(); c.ellipse(mid, mid, R * 1.18, R * .3, -.21, 0, 6.2832); c.stroke();
  line(MESH.thin, "#8fa3c0", .08, .34, 1); line(MESH.red, "#ff1e38", .16, .66, 1.2);
  MESH.red.forEach(([i, j], k) => { const f = (time * .00022 + k * .37) % 1, x = at[i][0] + (at[j][0] - at[i][0]) * f, y = at[i][1] + (at[j][1] - at[i][1]) * f; dot(x, y, 1.5 * u, "#fff", (.25 + .3 * (at[i][2] + at[j][2])) * fade(x, y)); });
  at.forEach(([x, y, z], i) => {
    if (!MESH.hubs.has(i)) return dot(x, y, u * (1.3 + 1.2 * z), "#c9d3e3", (.18 + .72 * z) * fade(x, y));
    dot(x, y, u * (7 + 5 * z), "#ff1e38", .16 * z * fade(x, y)); dot(x, y, u * (3 + 2.4 * z), "#ff1e38", (.35 + .65 * z) * fade(x, y));
  });
  const o = time * .0004, ox = R * 1.18 * Math.cos(o), oy = R * .3 * Math.sin(o), sx = mid + ox * Math.cos(.21) + oy * Math.sin(.21), sy = mid - ox * Math.sin(.21) + oy * Math.cos(.21);
  dot(sx, sy, u * 7, "#ff1e38", .25); dot(sx, sy, u * 3, "#ff1e38", 1); c.globalAlpha = 1;
}

/* ---------- Ρυθμός: ως 30 εικόνες το δευτερόλεπτο, για να μη ζορίζει τον υπολογιστή ---------- */
function paint() { drawSky(space.clock); if (globe.isConnected) drawGlobe(space.clock); }
function beat(now) {
  if (space.still || CALM) { space.last = 0; return; }
  requestAnimationFrame(beat);
  if (now - space.last < 31) return;
  space.clock += space.last ? Math.min(now - space.last, 100) : 0; space.last = now;
  space.mx += (space.tx - space.mx) * .07; space.my += (space.ty - space.my) * .07;
  paint();
}
function setStill(still) {
  const was = space.still; space.still = still;
  document.documentElement.classList.toggle("still", still);
  const label = still ? L("Ξεκίνα την κίνηση", "Start the motion") : L("Σταμάτα την κίνηση", "Stop the motion");
  $("motion").setAttribute("aria-label", label); $("motion").replaceChildren(icon(still ? "play" : "pause"));
  if (was && !still) requestAnimationFrame(beat);
}
$("motion").hidden = CALM;
$("motion").onclick = act(async () => { setStill(!space.still); await saveList("motion", space.still ? ["off"] : []); });
addEventListener("resize", () => { fit(); paint(); });
addEventListener("scroll", () => { if (space.still || CALM) paint(); }, { passive: true });
addEventListener("pointermove", e => {
  space.tx = e.clientX / wide - .5; space.ty = e.clientY / high - .5;
  const card = e.target.closest && e.target.closest(".cat,.tile");  // το φως που ακολουθεί το ποντίκι πάνω στις κάρτες
  if (card) { const r = card.getBoundingClientRect(); card.style.setProperty("--mx", e.clientX - r.left + "px"); card.style.setProperty("--my", e.clientY - r.top + "px"); }
}, { passive: true });
setStill(false); fit(); paint(); requestAnimationFrame(beat);

/* ---------- Γραμμή κυκλώματος κάτω από την αναζήτηση ---------- */
const BUS = (() => {
  const top = "M0 70H150L182 38H420L452 70H640L672 38H900L932 70H1124", low = "M0 88H260L286 62H520L546 88H760L786 62H1000L1026 88H1124";
  const text = `<svg xmlns="http://www.w3.org/2000/svg" class="bus" viewBox="0 0 1124 106" aria-hidden="true"><path class="low" d="${low}"/><path d="${top}"/><path d="M182 38V12M672 38V10M452 70V96"/>`
    + `<path class="pulse p1" pathLength="1000" d="${top}"/><path class="pulse white p2" pathLength="1000" d="${top}"/><path class="pulse p3" pathLength="1000" d="${low}"/><path class="pulse white p4" pathLength="1000" d="${low}"/>`
    + `<circle class="halo" cx="300" cy="38" r="6"/><circle class="halo p2" cx="786" cy="62" r="6"/>` + [[182, 12], [672, 10], [452, 96], [300, 38], [786, 62], [420, 38], [900, 38]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="5"/>`).join("") + "</svg>";
  return document.importNode(new DOMParser().parseFromString(text, "image/svg+xml").documentElement, true);
})();

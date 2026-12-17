/* Die Bühne: zwei gerenderte Räume auf einer Zeichenfläche.
   Raum A baut sich beim Scrollen auf, dann fährt die Kamera durch die Tür in Raum B, den das Formular ausbaut.
   Alle Koordinaten sind Bildpunkte der Renderings; GEO (raum/geo.js) kommt aus quellen/raum.py. */
(() => {
const c01 = v => v < 0 ? 0 : v > 1 ? 1 : v, seg = (p, a, b) => c01((p - a) / (b - a));
const raus = t => 1 - (1 - t) ** 3, weich = t => t * t * (3 - 2 * t), sanft = t => t * t * t * (t * (6 * t - 15) + 10), feder = t => t <= 0 ? 0 : t >= 1 ? 1 : 1 - Math.exp(-6.2 * t) * Math.cos(8.4 * t);
const RUHIG = matchMedia('(prefers-reduced-motion:reduce)').matches;
const flaeche = document.getElementById('szene'), DUNKEL = '#0a0a0c'; let x = flaeche.getContext('2d', { alpha: false });
const BW = 1920, BH = 1200, B = {}, lade_ = {};
let w = 1, h = 1, dpr = 1, art = '', A = null, schmal = false, schmutzig = true, sichtbar = true;

/* ---- Bilder ---- */
function bild(n) {
  return lade_[n] ||= (async () => { try { const b = await holen(`raum/${n}.webp`); B[n] = n === 'rolle' || n === 'kelle' ? mitSchatten(b) : b; warm.push(b); } catch { delete lade_[n]; } schmutzig = true; })();
}
const warm = [], HAUCH = .0015; // frisch geladene Bilder: je Takt eines unsichtbar zeichnen, damit es beim ersten großen Auftritt schon im Grafikspeicher liegt
/* Das Gleiche für die Zeichenarten: in der Ruhe vor dem ersten Scrollen einmal unsichtbar vormachen, sonst stockt ihr erster Auftritt */
const proben = RUHIG ? [] : [
  () => { kreide(A.kreide, .6); return true; },
  () => { const m = B[art + 1]; if (m) stuecke(m, A.s1, .6, (s, r) => ({ x: 0, y: r * 40, s: 1 + r * .2, r: r * .05 })); return !!m; },
  () => { const m = B[art + 4]; if (m && B.rolle) bahnen(m, A.s4, .4, { werkzeug: 'rolle' }); return !!(m && B.rolle); }];
function vorwaermen() {
  x.save(); x.setTransform(dpr, 0, 0, dpr, 0, 0); x.globalAlpha = HAUCH;
  if (warm.length) { x.drawImage(warm.shift(), 0, 0, 2, 2, 0, 0, 2, 2); if (warm.length) nochmal = true; }
  else if (p === 0 && proben.length && proben[0]()) { proben.shift(); if (proben.length) nochmal = true; }
  x.restore();
}
async function holen(u) {
  if (window.createImageBitmap && location.protocol !== 'file:') try { const a = await fetch(u, { priority: 'low' }); if (a.ok) return await createImageBitmap(await a.blob()); } catch {} // entpackt neben dem Hauptfaden
  const i = new Image(); i.src = u; await i.decode(); return i;
}
const leinwand = (b, h) => { const c = document.createElement('canvas'); c.width = Math.ceil(b); c.height = Math.ceil(h); return c; };
const RAND = 40; // Schatten des Werkzeugs einmal vorab, nicht in jedem Bild
function mitSchatten(b) { const c = leinwand(breite(b) + RAND * 2, hoehe(b) + RAND * 2), g = c.getContext('2d'); g.shadowColor = 'rgba(0,0,0,.45)'; g.shadowBlur = 18; g.shadowOffsetX = -7; g.shadowOffsetY = 10; g.drawImage(b, RAND, RAND); return c; }
const breite = i => i.width, hoehe = i => i.height;

/* ---- Flächen aus GEO in Bildpunkte, mit Schwerpunkt und Hüllrechteck ---- */
const poly = (P, bw, bh) => P.map(p => { const q = p.map(([a, b]) => [a * bw, b * bh]), X = q.map(v => v[0]), Y = q.map(v => v[1]), x0 = Math.min(...X) - 1, y0 = Math.min(...Y) - 1, x1 = Math.max(...X) + 1, y1 = Math.max(...Y) + 1;
  return { q, x0, y0, x1, y1, w: x1 - x0, h: y1 - y0, mx: (x0 + x1) / 2, my: (y0 + y1) / 2 }; });
const pfad = (c, q) => { c.moveTo(q[0][0], q[0][1]); for (let i = 1; i < q.length; i++) c.lineTo(q[i][0], q[i][1]); c.closePath(); };
/* Sammelt die schon liegenden Teile auf einer Zwischenfläche, damit nur neue ausgeschnitten werden müssen */
const depot = new Map();
function liegt(img, T, n, ox, oy) {
  let d = depot.get(T); if (!d) { const c = leinwand(breite(img), hoehe(img)); depot.set(T, d = { c, g: c.getContext('2d'), n: 0, img }); }
  if (d.img !== img || n < d.n) { d.g.clearRect(0, 0, d.c.width, d.c.height); d.n = 0; d.img = img; }
  if (n > d.n) { const g = d.g; g.save(); g.translate(-ox, -oy); g.beginPath(); for (let i = d.n; i < n; i++) pfad(g, T[i].breit ||= T[i].q.map(([a, b]) => [a + Math.sign(a - T[i].mx) * .6, b + Math.sign(b - T[i].my) * .6])); g.clip(); g.drawImage(img, ox, oy); g.restore(); d.n = n; }
  return d.c;
}
/* Setzt Teile eines Zielbilds nacheinander ein. flug(teil, rest) liefert Versatz und Größe, solange das Teil unterwegs ist. */
function stuecke(img, T, t, flug, { len = .3, ox = 0, oy = 0, ease = raus, alpha = true } = {}) {
  const n = T.length, v = t * (1 + len), da = Math.max(0, Math.min(n, Math.floor(n * (v - len)) + 1)); // Teile vor „da“ liegen schon
  if (da) x.drawImage(liegt(img, T, da, ox, oy), ox, oy);
  for (let k = da; k < n; k++) { const z = c01((v - k / n) / len), s = T[k]; if (z <= 0) break;
    const f = flug(s, 1 - ease(z), z); x.save(); if (alpha) x.globalAlpha *= c01(z * 3);
    x.translate(s.mx + f.x, s.my + f.y); if (f.r) x.rotate(f.r); x.scale(f.s ?? 1, f.s ?? 1); x.translate(-s.mx, -s.my);
    x.beginPath(); pfad(x, s.q); x.clip();
    const ax = Math.max(0, s.x0 - ox), ay = Math.max(0, s.y0 - oy), aw = Math.min(breite(img) - ax, s.w), ah = Math.min(hoehe(img) - ay, s.h);
    if (aw > 0 && ah > 0) x.drawImage(img, ax, ay, aw, ah, ax + ox, ay + oy, aw, ah); x.restore();
  }
}
/* Streicht Bahnen nacheinander, das Werkzeug läuft an der nassen Kante mit */
function bahnen(img, T, t, { ox = 0, oy = 0, werkzeug, gross = 1, quer = 0 } = {}) {
  const n = T.length, f = t * n, i = Math.min(n - 1, Math.floor(f)), r = weich(f - i); let wz = null;
  x.save(); x.beginPath();
  T.forEach((s, k) => { if (k < i) pfad(x, s.q); else if (k === i && t < 1) {
    const hoch = k % 2 === 0, y = hoch ? s.y1 - s.h * r : s.y0 + s.h * r; x.rect(s.x0, hoch ? y : s.y0, s.w, hoch ? s.y1 - y : y - s.y0); wz = { x: s.mx, y, b: s.w, hoch }; } });
  x.clip(); x.drawImage(img, ox, oy); x.restore();
  const g = B[werkzeug]; if (wz && g && t < 1) { const gb = breite(g) - RAND * 2, gh = hoehe(g) - RAND * 2, m = wz.b * gross / gb; x.save(); x.translate(wz.x, wz.y); if (quer) x.rotate((wz.hoch ? 1 : -1) * quer); x.drawImage(g, (-gb / 2 - RAND) * m, ((quer ? -gh / 2 : -gh * .07) - RAND) * m, breite(g) * m, hoehe(g) * m); x.restore(); }
}
function kreide(P, t, staerke = 2.4) { // Schnurschlag: raue, orange Linien
  x.save(); x.lineCap = 'round'; x.lineJoin = 'round';
  P.forEach((s, i) => { const z = c01(t * (1 + P.length * .25) - i * .25); if (z <= 0) return; const q = s.zu ? [...s.q, s.q[0]] : s.q, L = []; let sum = 0; for (let k = 1; k < q.length; k++) { const d = Math.hypot(q[k][0] - q[k - 1][0], q[k][1] - q[k - 1][1]); L.push(d); sum += d; }
    let rest = sum * weich(z); x.beginPath(); x.moveTo(q[0][0], q[0][1]); for (let k = 0; k < L.length && rest > 0; k++) { const u = Math.min(1, rest / L[k]); x.lineTo(q[k][0] + (q[k + 1][0] - q[k][0]) * u, q[k][1] + (q[k + 1][1] - q[k][1]) * u); rest -= L[k]; }
    const a = x.globalAlpha; x.strokeStyle = '#ff5a1c'; x.globalAlpha = a * .28; x.lineWidth = staerke * 3.2; x.stroke(); x.globalAlpha = a * .95; x.lineWidth = staerke; x.setLineDash([26, 1.5, 9, 1]); x.stroke(); x.setLineDash([]); x.globalAlpha = a; });
  x.restore();
}

/* ---- Raum A ---- */
function baueA() {
  const g = GEO['A_' + art], W = art === 'quer' ? 1920 : 1000, H = art === 'quer' ? 1200 : 1780, P = k => poly(g[k], W, H), m = (a, b) => { const r = []; for (let i = 0; i < Math.max(a.length, b.length); i++) { if (a[i]) r.push(a[i]); if (b[i]) r.push(b[i]); } return r; };
  A = { W, H, kreide: P('kreide'), s1: m(P('staender'), P('seite')), s2: P('wolle'), s3: m(m(P('platten'), P('seitplatten')), P('decke')), s4: P('farbe'), s5: P('dielen').sort((a, b) => a.y0 - b.y0 || a.x0 - b.x0), tuer: poly([g.tuer], W, H)[0] };
}
const PH = { k: [.02, .1], s1: [.095, .215], s2: [.25, .345], s3: [.375, .5], s4: [.535, .64], s5: [.655, .745], s6: [.755, .805], s7: [.812, .872], zoom: [.885, 1] };
function zeichneA(p) {
  const b = i => B[art + i], z = k => seg(p, ...PH[k]), voll = (i, a = 1) => { const m = b(i); if (m && a > 0) { x.globalAlpha = a; x.drawImage(m, 0, 0); x.globalAlpha = 1; } };
  const st = p >= PH.s7[0] ? 6 : p >= PH.s6[0] ? 5 : p >= PH.s5[0] ? 4 : p >= PH.s4[0] ? 3 : p >= PH.s3[0] ? 2 : p >= PH.s2[0] ? 1 : 0;
  let basis = st; while (basis > 0 && !b(basis)) basis--; voll(basis);
  if (st < 2) { const t = z('k'), weg = 1 - seg(p, PH.s1[1] - .02, PH.s1[1] + .02); if (t > 0 && weg > 0) { x.globalAlpha = weg; kreide(A.kreide, t, art === 'quer' ? 2.6 : 3.2); x.globalAlpha = 1; } }
  const naht = t => seg(t, .8, 1), q = Math.max(A.W, A.H) / 1920;
  if (st === 0) { const t = z('s1'), m = b(1); if (t > 0 && m) { stuecke(m, A.s1, t, (s, r) => ({ x: 0, y: r * s.h * .9 }), { len: .35 }); voll(1, naht(t)); } }
  if (st === 1) { const t = z('s2'), m = b(2); if (t > 0 && m) { stuecke(m, A.s2, t, (s, r) => ({ x: 0, y: -r * 90 * q, s: 1 + r * .35 }), { len: .4 }); voll(2, naht(t)); } }
  if (st === 2) { const t = z('s3'), m = b(3); if (t > 0 && m) { stuecke(m, A.s3, t, (s, r) => ({ x: r * (A.W / 2 - s.mx) * .55, y: r * 330 * q, s: 1 + r * .75, r: r * .16 * (s.mx < A.W / 2 ? -1 : 1) }), { len: .34 }); voll(3, naht(t)); } }
  if (st === 3) { const t = z('s4'), m = b(4); if (t > 0 && m) { voll(4, seg(t, .1, .9) * .0 + seg(t, .86, 1)); bahnen(m, A.s4, c01(t / .9), { werkzeug: 'rolle', gross: 1.22 }); } }
  if (st === 4) { const t = z('s5'), m = b(5); if (t > 0 && m) { stuecke(m, A.s5, t, (s, r) => ({ x: r * 60 * q, y: -r * 190 * q, r: r * .05 }), { len: .22 }); voll(5, naht(t)); } }
  if (st === 5) voll(6, weich(z('s6')));
  if (st === 6) voll(7, sanft(z('s7')));
}

/* ---- Raum B ---- */
const G_ = { t: 1500, m: 2100, b: 2000, f: 1700, a: 1300, p: 1600, s: 950 }, KL = Object.keys(G_), stand = {}, ziel = {}; KL.forEach(k => { stand[k] = 0; ziel[k] = 0; });
const Z = { branche: -1, moebel: 0, mZiel: 0, riss: 0, rissZiel: 0, name: '', schild: 0, schildZiel: 0, abend: 0, aZiel: 0, blick: 1 };
let GB = null;
function baueB() {
  const g = GEO.B, P = k => poly(g[k], BW, BH); GB = { t: P('t'), m: P('m'), b: P('b'), f: P('f'), a: P('a'), p: P('p'), s: P('s'), schild: poly([g.schild], BW, BH)[0], fuss: g.fuss.map(F => { const r = poly(F, BW, BH); r.forEach(s => s.zu = true); return r; }) };
  GB.f.sort((a, b) => (a.x0 - b.x0) * .6 + (b.y0 - a.y0)); GB.mExtra = GB.m.splice(15);
}
function ebene(k, z, t) {
  const m = B[`${k}_${z}`], L = GEO.lage[k]; if (!m || !L) return; const o = { ox: L[0], oy: L[1] };
  if (t >= 1) { x.drawImage(m, L[0], L[1]); return; }
  const a0 = x.globalAlpha, naht = a => { if (a > 0) { x.globalAlpha = a0 * a; x.drawImage(m, L[0], L[1]); x.globalAlpha = a0; } };
  if (k === 't') stuecke(m, GB.t, t, (s, r) => ({ x: r * 420, y: r * 60, s: 1 + r * .4, r: r * .08 }), { ...o, len: .5 });
  if (k === 'm') { naht(seg(t, .88, 1)); bahnen(m, GB.m, c01(t / .94), { ...o, werkzeug: 'rolle', gross: 1.3 }); }
  if (k === 'b') stuecke(m, GB.b, t, (s, r) => ({ x: 0, y: -r * 150, r: r * .12 }), { ...o, len: .2 });
  if (k === 'f') stuecke(m, GB.f, t, (s, r) => ({ x: 0, y: -r * 26, s: 1 - r * .6 }), { ...o, len: .16 });
  if (k === 'a') stuecke(m, GB.a, t, (s, r) => ({ x: 0, y: -r * 230 }), { ...o, len: .55 });
  if (k === 'p') bahnen(m, GB.p, c01(t / .94), { ...o, werkzeug: 'kelle', gross: 1.25, quer: .5 });
  if (k === 's') stuecke(m, GB.s, t, (s, r) => ({ x: -r * 70, y: 0 }), { ...o, len: .8 });
  naht(seg(t, .85, 1));
}
const tafel = {};
function schild(abend) {
  const s = GB.schild, n = Z.name.trim() || 'Ihr Name'; if (Z.schild <= 0) return; const k = abend ? 'a' : 't', R = 70, W = s.w + R * 5, H = s.h + R * 2; let T = tafel[k];
  if (!T || T.n !== n || T.schrift !== schriftDa || (T.skala !== skala && p >= 1)) { const c = leinwand(W * skala, H * skala), g = c.getContext('2d'); g.scale(skala, skala); g.translate(W / 2 - s.mx, H / 2 - s.my); schreibe(g, s, n, abend, skala); T = tafel[k] = { c, n, skala, schrift: schriftDa }; }
  const a = x.globalAlpha; x.globalAlpha = Z.schild * (Z.name.trim() ? 1 : .34); x.drawImage(T.c, s.mx - W / 2, s.my - H / 2, W, H); x.globalAlpha = a;
}
function schreibe(x, s, n, abend, skala) {
  x.textAlign = 'center'; x.textBaseline = 'middle'; // Buchstabenabstand wächst mit der Schrift
  const schrift = g => { x.font = `650 ${g}px Inter,system-ui,sans-serif`; try { x.letterSpacing = -g * .022 + 'px'; } catch {} }, breit = z => Math.max(...z.map(y => x.measureText(y).width)), W = (n.length > 64 ? n.slice(0, 63) + '…' : n).split(/\s+/); schrift(84);
  let Z2 = [W.join(' ')]; // lange Namen an der günstigsten Stelle auf zwei Zeilen teilen
  if (breit(Z2) > s.w * 1.25 && W.length > 1) for (let i = 1, m = 1e9; i < W.length; i++) { const z = [W.slice(0, i).join(' '), W.slice(i).join(' ')], q = breit(z); if (q < m) { m = q; Z2 = z; } }
  const g = Math.max(30, Math.min(Z2.length > 1 ? 66 : 84, 84 * s.w / breit(Z2))); schrift(g);
  const male = () => Z2.forEach((z, i) => x.fillText(z, s.mx, s.my + (i - (Z2.length - 1) / 2) * g * 1.12));
  if (abend) { x.shadowColor = 'rgba(255,214,160,.95)'; x.shadowBlur = 46 * skala; x.fillStyle = '#fff6e8'; male(); x.shadowBlur = 14 * skala; male(); }
  else { x.shadowColor = 'rgba(0,0,0,.5)'; x.shadowBlur = 7 * skala; x.shadowOffsetX = -5 * skala; x.shadowOffsetY = 6 * skala; x.fillStyle = '#f3efe8'; male(); }
}
let skala = 1, schriftDa = false;
function moebel(z) { const t = Z.moebel, n = `m${Z.branche}`, m = B[`${n}_${z}`], L = GEO.lage[n]; if (!m || !L || t <= 0) return; const a = x.globalAlpha; x.globalAlpha = a * c01(t * 4); x.drawImage(m, L[0], L[1] - (1 - feder(t)) * 170); x.globalAlpha = a; }
function abendbild() { x.drawImage(B.roh_abend, 0, 0); for (const k of KL) if (stand[k] > 0) ebene(k, 'abend', stand[k]); moebel('abend'); schild(true); }
const N = {};
function nacht() { // zum Überblenden erst das ganze Abendbild zusammensetzen, sonst schimmert der Rohbau durch
  const q = Math.min(1.5, Math.max(.5, skala)), n = [q, Z.branche, Z.moebel, Z.schild, Z.name, schriftDa, !!B[`m${Z.branche}_abend`], ...KL.map(k => stand[k] + (B[k + '_abend'] ? 'x' : ''))].join();
  if (N.n !== n) { const haupt = x; if (N.q !== q) { N.c = leinwand(BW * q, BH * q); N.g = N.c.getContext('2d'); N.q = q; } x = N.g; x.setTransform(q, 0, 0, q, 0, 0); x.globalAlpha = 1; abendbild(); x = haupt; N.n = n; }
  return N.c;
}
function zeichneB() {
  if (!B.roh_tag) { x.fillStyle = DUNKEL; x.fillRect(0, 0, BW, BH); return; }
  x.drawImage(B.roh_tag, 0, 0); for (const k of KL) if (stand[k] > 0) ebene(k, 'tag', stand[k]);
  if (Z.branche >= 0 && Z.riss > 0) { const a = x.globalAlpha; x.globalAlpha = a * (1 - seg(Z.moebel, .25, .6)); if (x.globalAlpha > 0) kreide(GB.fuss[Z.branche], Z.riss, 3); x.globalAlpha = a; }
  moebel('tag'); schild(false);
  if (Z.abend > 0) { // erst Dämmerung, dann geht das Licht an
    const a = x.globalAlpha, d = weich(seg(Z.abend, 0, .5)), an = sanft(seg(Z.abend, .38, 1));
    x.globalAlpha = a * d * .8; x.fillStyle = '#0a1324'; x.fillRect(0, 0, BW, BH);
    if (an >= 1 && B.roh_abend) { x.globalAlpha = a; abendbild(); } else if (an > 0 && B.roh_abend) { x.globalAlpha = a * an; x.drawImage(nacht(), 0, 0, BW, BH); }
    x.globalAlpha = a;
  }
}

/* ---- Bildausschnitt ---- */
function mass() {
  const r = flaeche.parentElement; w = r.clientWidth; h = r.clientHeight; dpr = Math.min(devicePixelRatio || 1, 2, 2200 / w); flaeche.width = Math.round(w * dpr); flaeche.height = Math.round(h * dpr);
  schmal = w < 900 && w <= h; const n = w / h < .8 ? 'hoch' : 'quer'; if (n !== art) { art = n; depot.clear(); baueA(); for (let i = 0; i < 8; i++) delete B[(n === 'quer' ? 'hoch' : 'quer') + i]; ladeA(); } schmutzig = true;
}
const deckend = (bw, bh, zw, zh, fx = .5, fy = .5) => { const s = Math.max(zw / bw, zh / bh); return { s, x: Math.min(0, Math.max(zw - bw * s, zw / 2 - bw * s * fx)), y: Math.min(0, Math.max(zh - bh * s, zh / 2 - bh * s * fy)) }; };
function zielB(u) { // schmale Geräte: der Raum rückt nach oben, darunter liegt das Formular
  if (!schmal) return deckend(BW, BH, w, h, .5, .46); const a = deckend(BW, BH, w, h, .62, .5), b = deckend(BW, BH, w, Math.round(h * .5), .615, .5); if (u >= 1) return b;
  const e = weich(u); return { s: a.s + (b.s - a.s) * e, x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e };
}
const setze = t => x.setTransform(t.s * dpr, 0, 0, t.s * dpr, t.x * dpr, t.y * dpr);
function maleB(T) { skala = T.s * dpr; setze(T); zeichneB(); }
function fussB(T) { x.setTransform(dpr, 0, 0, dpr, 0, 0); const y = T.y + BH * T.s; if (y < h) { x.fillStyle = DUNKEL; x.fillRect(0, y - 1, w, h - y + 2); } if (schmal) { const g = x.createLinearGradient(0, y - 90, 0, y); g.addColorStop(0, 'rgba(10,10,12,0)'); g.addColorStop(1, DUNKEL); x.fillStyle = g; x.fillRect(0, y - 90, w, 91); } }
function zeichne(p) {
  if (p >= 1) { const T = zielB(1); maleB(T); fussB(T); return; }
  const T = deckend(A.W, A.H, w, h, .5, art === 'quer' ? .52 : .46), q = sanft(seg(p, PH.zoom[0], 1)), D = A.tuer, dw = D.w * T.s, dh = D.h * T.s, zm = Math.max(w / dw, h / dh) * 1.16;
  const z0 = 1 + seg(p, 0, PH.zoom[0]) * .045, zz = z0 * (zm / z0) ** q, cx = T.x + D.mx * T.s, cy = T.y + D.my * T.s, fx = (zm * cx - w / 2) / (zm - 1), fy = (zm * cy - h / 2) / (zm - 1);
  x.setTransform(dpr, 0, 0, dpr, 0, 0); x.translate(fx, fy); x.scale(zz, zz); x.translate(-fx, -fy); x.translate(T.x, T.y); x.scale(T.s, T.s);
  zeichneA(p);
  if (q > 0) { // hinter der Tür liegt bereits der nächste Raum
    const E = zielB(schmal ? seg(p, .966, 1) : 1), mx = fx + zz * (cx - fx), my = fy + zz * (cy - fy), bx = (w / 2 - E.x) / E.s, by = (h / 2 - E.y) / E.s, hb = dw * zz / 2, hh = dh * zz / 2,
      li = Math.max(0, mx - hb), re = Math.min(w, mx + hb), ob = Math.max(0, my - hh), un = Math.min(schmal ? E.y + BH * E.s : h, my + hh), // sichtbarer Teil der Öffnung
      D_ = Math.log(zm / z0), qv = Math.min(1, Math.max(.2, Math.log(2 * E.s * Math.min(Math.min(bx, BW - bx) / dw, Math.min(by, BH - by) / dh) / z0) / D_)), // ab hier ist die Tür größer als das Bild
      s = E.s * Math.exp(-D_ / qv * Math.max(0, qv - q) ** 2), dx = mx - w / 2, dy = my - h / 2, // der Raum füllt die Öffnung immer und läuft ohne Knick auf seine Größe und Mitte aus
      rx = w / 2 + dx * weich(c01((dx > 0 ? li : w - re) / (w * .3))) - bx * s, ry = h / 2 + dy * weich(c01((dy > 0 ? ob : h - Math.min(h, my + hh)) / (h * .3))) - by * s;
    x.save(); x.setTransform(dpr, 0, 0, dpr, 0, 0); x.beginPath(); x.rect(mx - dw * zz / 2, my - dh * zz / 2, dw * zz, dh * zz); x.clip(); x.globalAlpha = seg(q, .02, .22); x.fillStyle = DUNKEL; x.fillRect(0, 0, w, h);
    const R = { s, x: Math.min(li, Math.max(re - BW * s, rx)), y: Math.min(ob, Math.max(un - BH * s, ry)) }; maleB(R); if (schmal) fussB(R); x.restore();
  }
}

/* ---- Laden: erst das Startbild, dann die Bauzustände, dann Raum B ---- */
async function ladeA() { const n = art; if (RUHIG) { await bild(n + 7); } else { await bild(n + 0); bild('rolle'); for (let i = 1; i < 8 && n === art; i++) await bild(n + i); } await bild('roh_tag'); await Promise.all(KL.map(k => bild(k + '_tag'))); bild('kelle'); }
const ladeAbend = () => { bild('roh_abend'); KL.forEach(k => ziel[k] && bild(k + '_abend')); if (Z.branche >= 0) bild(`m${Z.branche}_abend`); };

/* ---- Takt ---- */
const FOLGE = 17; let p = 0, pv = 0, pZiel = 0, vorher = 0, nochmal = false;
const geh = (a, b, d) => a < b ? Math.min(b, a + d) : Math.max(b, a - d);
function takt(jetzt) {
  const roh = jetzt - vorher || 16, dt = Math.min(60, roh); vorher = jetzt; let neu = schmutzig;
  if (p !== pZiel) { if (RUHIG || Math.abs(pZiel - p) > .6) { p = pZiel; pv = 0; } else { const t = Math.min(.1, roh / 1000), d = p - pZiel, k = pv + FOLGE * d, e = Math.exp(-FOLGE * t); p = pZiel + (d + k * t) * e; pv = (pv - FOLGE * k * t) * e; if (Math.abs(p - pZiel) < .00004 && Math.abs(pv) < .0004) { p = pZiel; pv = 0; } } neu = true; API.beiFortschritt?.(p); }
  const f = RUHIG ? 1e9 : 1;
  for (const k of KL) if (stand[k] !== ziel[k] && B[k + '_tag']) { stand[k] = geh(stand[k], ziel[k], f * dt / G_[k] * (ziel[k] ? 1 : 2.4)); neu = true; }
  for (const [a, b, d] of [['riss', 'rissZiel', 1300], ['schild', 'schildZiel', 600], ['abend', 'aZiel', 3000]]) if (Z[a] !== Z[b] && (a !== 'abend' || B.roh_abend)) { Z[a] = geh(Z[a], Z[b], f * dt / d * (Z[b] ? 1 : 3)); neu = true; }
  if (Z.moebel !== Z.mZiel && B[`m${Z.branche}_tag`]) { Z.moebel = geh(Z.moebel, Z.mZiel, f * dt / 900); neu = true; }
  if (neu && sichtbar) { schmutzig = false; zeichne(p); vorwaermen(); if (nochmal) { nochmal = false; schmutzig = true; } }
  requestAnimationFrame(takt);
}
const API = window.Raum = {
  RUHIG, seg, weich, sanft, stand, Z, get p() { return p; },
  fortschritt(v) { pZiel = v; },
  branche(i) { if (i === Z.branche) return; Z.branche = i; Z.riss = 0; Z.rissZiel = 1; if (Z.mZiel) Z.moebel = 0; bild(`m${i}_tag`); schmutzig = true; },
  gewerk(k, an) { ziel[k] = an ? 1 : 0; if (Z.aZiel && an) bild(k + '_abend'); },
  moebel(an) { Z.mZiel = an ? 1 : 0; if (an) ladeAbend(); },
  name(t, an = true) { Z.name = t; Z.schildZiel = an ? 1 : 0; schmutzig = true; },
  licht(an) { if (an) ladeAbend(); Z.aZiel = an ? 1 : 0; },
  leer() { KL.forEach(k => ziel[k] = 0); Object.assign(Z, { mZiel: 0, rissZiel: 0, name: '', schildZiel: 0, aZiel: 0 }); },
  sofort() { schmutzig = true; zeichne(p = pZiel); }
};
baueB(); mass(); addEventListener('resize', mass);
new IntersectionObserver(e => { sichtbar = e[0].isIntersecting; schmutzig = true; }).observe(flaeche.parentElement);
document.fonts?.ready.then(() => { schriftDa = true; schmutzig = true; });
requestAnimationFrame(takt);
})();

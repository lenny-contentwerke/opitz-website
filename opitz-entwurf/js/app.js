(() => {
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const R = window.Raum, { seg, RUHIG } = R, DATEN = JSON.parse($('#daten').textContent), { branchen, projekte, gewerke } = DATEN;
const nachsehen = (el, f, o) => new IntersectionObserver(e => e.forEach(x => f(x.isIntersecting, x.target)), o).observe(el);

/* ---- Scroll-Teil: Startzeile, Glaskarte mit der laufenden Bauphase ---- */
const konf = $('#konf'), ausbau = $('#ausbau'), start = $('#start'), karte = $('#phase'), inhalt = $('.inhalt', karte), balken = $$('.balken b', karte), dunkel = $('#abdunkeln');
let phase = -1;
function text(p) {
  const s = RUHIG ? (p < 1 ? 1 : 0) : 1 - seg(p, .045, .085); start.style.opacity = s; start.style.visibility = s > .01 ? 'visible' : 'hidden'; start.style.transform = `translateY(${(s - 1) * 40}px)`;
  const o = Math.min(seg(p, .09, .11), 1 - seg(p, .885, .9)); karte.style.opacity = o; karte.style.transform = `scale(${.94 + .06 * R.weich(o)})`;
  dunkel.style.opacity = 1 - seg(p, .89, .95);
  const fo = R.sanft(seg(p, .962, .998)); konf.style.opacity = fo; konf.style.visibility = fo > .01 ? 'visible' : 'hidden';
  let i = PHASEN.findIndex(([a, b]) => p < b + .006); if (i < 0) i = PHASEN.length - 1;
  balken.forEach((b, k) => b.style.transform = `scaleX(${seg(p, PHASEN[k][0], PHASEN[k][1])})`);
  if (i !== phase) { // Die Karte wächst in die neue Höhe
    phase = i; const k = inhalt.firstElementChild, vor = inhalt.offsetHeight; $('h2', k).textContent = PHASEN[i][2]; $('p', k).textContent = PHASEN[i][3];
    if (vor && !RUHIG) { inhalt.style.height = vor + 'px'; inhalt.offsetHeight; inhalt.style.height = k.offsetHeight + 'px'; k.animate([{ opacity: 0, transform: 'translateY(12px)' }, { opacity: 1, transform: 'none' }], { duration: 500, easing: 'cubic-bezier(.22,1,.36,1)' }); }
  }
}
R.beiFortschritt = text;
function rolle() { const b = ausbau.getBoundingClientRect(), weg = b.height - 0; R.fortschritt(RUHIG ? (b.bottom < innerHeight * .6 ? 1 : .88) : Math.min(1, Math.max(0, -b.top / weg))); }
addEventListener('scroll', rolle, { passive: true }); let breiteAlt = innerWidth, imFormular = false; // beim Drehen des Geräts im Formular bleiben
addEventListener('scroll', () => { if (innerWidth === breiteAlt) { const r = $('#anfrage').getBoundingClientRect(); imFormular = r.top < innerHeight * .2 && r.bottom > innerHeight * .5; } }, { passive: true });
addEventListener('resize', () => { inhalt.style.height = ''; if (innerWidth !== breiteAlt) { breiteAlt = innerWidth; if (imFormular) $('#anfrage').scrollIntoView({ behavior: 'instant' }); } rolle(); }); rolle(); text(R.p);

/* ---- Gleiten: Das Mausrad liefert Rucke, hier wird daraus eine durchgehende Bewegung. Wer mitten in einem Bauschritt anhält, sieht ihn zu Ende laufen ---- */
const g = { y: 0, v: 0, ziel: 0, w: 11, art: '', t: 0, ist: 0, dir: 1, eingabe: -1e9, bahn: null };
const ENDE = [0, .24, .366, .522, .649, .75, .878, 1], ANFANG = [.045, .25, .375, .535, .655, .755, .885]; // Ruhepunkte und Beginn der Bauschritte
const hoechst = () => document.documentElement.scrollHeight - innerHeight, stop_ = () => { g.art = ''; g.v = 0; };
function los(art) { if (!g.art) { g.y = g.ist = scrollY; g.v = 0; g.t = 0; requestAnimationFrame(gleite); } g.art = art; }
function gleite(jetzt) {
  if (!g.art) return; if (Math.abs(scrollY - g.ist) > 2) return stop_(); // jemand anderes scrollt: Tastatur, Leiste, Suche
  const dt = g.t ? Math.min(.05, (jetzt - g.t) / 1000) : 1 / 60; g.t = jetzt; let fertig;
  if (g.bahn) { const b = g.bahn, u = Math.min(1, (jetzt - (b.t ||= jetzt)) / b.ms), y = b.von + (b.zu() - b.von) * R.sanft(u); g.v = (y - g.y) / dt; g.y = y; fertig = u >= 1; }
  else { const d = g.y - g.ziel, k = g.v + g.w * d, e = Math.exp(-g.w * dt); g.y = g.ziel + (d + k * dt) * e; g.v = (g.v - g.w * k * dt) * e; fertig = Math.abs(g.y - g.ziel) < .4 && Math.abs(g.v) < 6; if (fertig) g.y = g.ziel; }
  scrollTo({ top: g.y, behavior: 'instant' }); g.ist = scrollY;
  if (fertig) { const b = g.bahn; g.bahn = null; stop_(); b?.danach?.(); } else requestAnimationFrame(gleite);
}
function ausklingen() { // nach der letzten Eingabe den angefangenen Bauschritt fertig laufen lassen
  if (g.bahn || g.art === 'schritt' || performance.now() - g.eingabe > 2600 || finger) return;
  const A = ausbau.offsetHeight, p = (g.art ? Math.max(0, Math.min(hoechst(), g.ziel)) : scrollY) / A, i = ANFANG.findIndex((a, k) => p > a && p < ENDE[k + 1] - .002); if (i < 0) return;
  los('schritt'); g.w = i === 6 ? 4.2 : 5; g.ziel = Math.round((g.dir > 0 ? ENDE[i + 1] : ENDE[i]) * A);
}
let warten = 0, finger = false, yAlt = scrollY; const gleich = ms => { clearTimeout(warten); warten = setTimeout(ausklingen, ms); };
if (!RUHIG) {
  addEventListener('wheel', e => {
    if ($('#galerie').open) return e.ctrlKey || e.preventDefault(); // hinter der Galerie bleibt die Seite stehen
    if (e.ctrlKey || e.metaKey || e.shiftKey || Math.abs(e.deltaX) > Math.abs(e.deltaY) || e.target.closest?.('textarea')) return;
    e.preventDefault(); const d = e.deltaY * (e.deltaMode === 1 ? 34 : e.deltaMode === 2 ? innerHeight : 1); if (!d) return;
    const frei = g.art !== 'rad'; g.bahn = null; los('rad'); if (frei || d * (g.ziel - g.y) < 0) g.ziel = g.y + g.v * .1;
    g.ziel = Math.max(0, Math.min(hoechst(), g.ziel + d)); g.w = Math.abs(d) < 50 ? 22 : 10; g.dir = Math.sign(d); g.eingabe = performance.now(); gleich(150); // feine Schritte vom Touchpad folgen enger
  }, { passive: false });
  addEventListener('touchstart', () => { finger = true; g.bahn = null; stop_(); }, { passive: true });
  for (const n of ['touchend', 'touchcancel']) addEventListener(n, () => { finger = false; g.eingabe = performance.now(); gleich(220); }, { passive: true });
  addEventListener('keydown', e => { if (/^(Arrow|Page|Home|End| )/.test(e.key) && !e.target.closest?.('input,textarea,select,[role=tablist],[role=slider]')) { g.bahn = null; stop_(); g.eingabe = performance.now(); } });
  addEventListener('pointerdown', e => { if (e.pointerType === 'mouse' && g.art) { g.bahn = null; stop_(); } });
  addEventListener('scroll', () => { const y = scrollY; if (y !== yAlt && g.art !== 'schritt') g.dir = Math.sign(y - yAlt); yAlt = y; if (!g.art) gleich(220); }, { passive: true });
  addEventListener('click', e => { // Sprünge im Menü fahren hin, statt hart umzuschalten; mit der Tastatur bleibt es beim direkten Sprung
    const a = e.target.closest?.('a[href^="#"]'), z = a && (a.hash === '#top' ? document.body : $(a.hash)); if (!z || !e.detail || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault(); const zu = () => Math.min(hoechst(), Math.max(0, z === document.body ? 0 : z.getBoundingClientRect().top + scrollY - (parseFloat(getComputedStyle(z).scrollMarginTop) || 0))), weg = Math.abs(zu() - scrollY);
    if (weg < 2) return; stop_(); los('bahn'); g.bahn = { von: scrollY, zu, ms: Math.min(2200, 500 + weg * .3), danach: () => { if (location.hash !== a.hash) history.pushState(null, '', a.hash); z.focus?.({ preventScroll: true }); } };
  });
}

/* ---- Vorwärmen: Glaskarte und Wasserwaage in der Ruhe nach dem Laden einmal unsichtbar (und ohne Text) zeigen, damit die Grafikkarte ihre Programme schon kennt, wenn man scrollt ---- */
if (!RUHIG) addEventListener('load', () => setTimeout(() => {
  if (scrollY > 0) return; const k = konf.cloneNode(true); k.inert = true; k.setAttribute('aria-hidden', 'true'); $$('*', k).forEach(e => { if (!e.children.length) e.textContent = ''; });
  k.style.cssText = 'position:fixed;left:20px;top:20px;width:min(440px,90vw);opacity:.0015;visibility:visible;pointer-events:none;z-index:99'; document.body.append(k); setTimeout(() => k.remove(), 450);
}, 1500));

/* ---- Navigation: die Kapsel wächst zum Menü ---- */
const kopf = $('#kopf'), mehr = $('.mehr', kopf), auf = $('#menue');
const menue = an => { mehr.setAttribute('aria-expanded', an); auf.classList.toggle('offen', an); };
mehr.onclick = () => menue(mehr.getAttribute('aria-expanded') !== 'true'); auf.onclick = e => e.target.closest('a') && menue(false);
addEventListener('keydown', e => { if (e.key === 'Escape' && mehr.getAttribute('aria-expanded') === 'true') { menue(false); mehr.focus(); } });
addEventListener('pointerdown', e => { if (!kopf.contains(e.target)) menue(false); });
const grund = () => { const y = kopf.offsetTop + 28, s = [...$$('main > *'), $('footer')].find(e => { const r = e.getBoundingClientRect(); return r.top <= y && r.bottom > y; }); kopf.classList.toggle('tag', !!s && !s.matches('#buehne,.dunkel,footer')); };
addEventListener('scroll', grund, { passive: true }); grund();
$$('nav a', kopf).forEach(a => nachsehen($(a.hash), an => a.classList.toggle('da', an), { rootMargin: '-45% 0px -50% 0px' }));

/* ---- Wasserwaage: Neigung und Blase hängen an einer Feder, jeder Schritt richtet sie weiter aus ---- */
const waage = $('#waage'), NEIGUNG = [-3.4, -2.3, -1.3, -.55, 0], f = { n: NEIGUNG[0], vn: 0, b: 50, vb: 0, z: 0, an: false, t: 0 };
function feder(jetzt) {
  const ziel = NEIGUNG[f.z], bz = -ziel * 14.5, dt = Math.min(1 / 40, f.t ? (jetzt - f.t) / 1000 : 1 / 60); f.t = jetzt;
  f.vn += ((ziel - f.n) * 120 - f.vn * 9) * dt; f.n += f.vn * dt; f.vb += ((bz - f.b) * 46 - f.vb * 4.4) * dt; f.b = Math.max(-52, Math.min(52, f.b + f.vb * dt)); if (Math.abs(f.b) === 52) f.vb *= -.35;
  waage.style.setProperty('--neigung', f.n.toFixed(3) + 'deg'); waage.style.setProperty('--blase', f.b.toFixed(2) + 'px'); waage.style.setProperty('--dehnung', (1 + Math.min(.22, Math.abs(f.vb) / 900)).toFixed(3));
  if (Math.abs(f.vn) + Math.abs(f.vb) + Math.abs(ziel - f.n) + Math.abs(bz - f.b) > .05) requestAnimationFrame(feder); else f.an = false;
}
function stoss(v = 0) { if (RUHIG) { f.n = NEIGUNG[f.z]; f.b = -f.n * 14.5; waage.style.setProperty('--neigung', f.n + 'deg'); waage.style.setProperty('--blase', f.b + 'px'); return; } f.vb += v; if (!f.an) { f.an = true; f.t = 0; requestAnimationFrame(feder); } }
stoss();

/* ---- Formular ---- */
const huelle = $('#schritte'), bknopf = $$('#branchen button'), zknopf = $$('#zeiten button'), kisten = $$('#gewerke input[data-g]'), alles = $('#g-alles'), name = $('#f-name'), bsp = $('#beispiel');
let nun = 0, br = -1, bilder = [], gezeigt = '';
function schritt(n) {
  if (n === nun) return; const alt = huelle.offsetHeight; nun = n; $('.meldung', konf).textContent = '';
  $$('.schritt', huelle).forEach(s => s.hidden = +s.dataset.s !== n); f.z = n; stoss(n * 30); waage.setAttribute('aria-label', n < 4 ? `Schritt ${n + 1} von 4` : 'Fertig, alles im Lot');
  if (n === 4) { waage.classList.remove('lot'); void waage.offsetWidth; waage.classList.add('lot'); navigator.vibrate?.(18); }
  if (!RUHIG) { huelle.style.height = 'auto'; const neu = huelle.offsetHeight; huelle.classList.add('laeuft'); huelle.style.height = alt + 'px'; huelle.offsetHeight; huelle.style.height = neu + 'px'; clearTimeout(huelle.t); huelle.t = setTimeout(() => { huelle.style.height = ''; huelle.classList.remove('laeuft'); }, 620); }
  $(`.schritt[data-s="${n}"] :is(legend,h2)`).focus({ preventScroll: true });
  R.moebel(n >= 3); R.name(name.value, n >= 3); const o = $('#anfrage').getBoundingClientRect().top; if (Math.abs(o) > 40 && (innerWidth < 900 || innerHeight < 620)) scrollTo({ top: scrollY + o, behavior: RUHIG ? 'auto' : 'smooth' });
}
function beispiel(g) {
  const i = Math.max(0, g ? bilder.findIndex(b => b.g.includes(g)) : 0), b = bilder[i]; if (!b || b.d === gezeigt) return; gezeigt = b.d; bsp.dataset.p = b.n;
  const neu = new Image(), alt = $$('img', bsp); neu.src = `img/${b.d}.webp`; neu.alt = ''; neu.style.opacity = alt.length ? 0 : 1; $('.foto', bsp).append(neu); const an = () => { neu.style.opacity = 1; setTimeout(() => alt.forEach(a => a.remove()), 520); }; neu.decode().then(an, an);
  $('b', bsp).textContent = b.n; $('.t span', bsp).textContent = projekte[b.n][0]; bsp.setAttribute('aria-label', `Beispiel ansehen: ${b.n}`);
}
bknopf.forEach((b, i) => b.onclick = () => {
  if (br !== i) { br = i; bilder = branchen[i][1].flatMap(n => projekte[n][1].map(([d, g]) => ({ d, g, n }))); gezeigt = ''; beispiel(); }
  bknopf.forEach((x, k) => x.setAttribute('aria-pressed', k === i)); $('#f-branche').value = branchen[i][0]; R.branche(i); schritt(1);
});
kisten.forEach(c => c.onchange = () => { R.gewerk(c.dataset.g, c.checked); if (c.checked) beispiel(c.dataset.g); alles.checked = kisten.every(k => k.checked); stoss(c.checked ? -60 : 60); });
alles.onchange = () => kisten.forEach((c, i) => { c.checked = alles.checked; setTimeout(() => R.gewerk(c.dataset.g, c.checked), RUHIG ? 0 : i * 260); });
zknopf.forEach((b, i) => b.onclick = () => { zknopf.forEach((x, k) => x.setAttribute('aria-pressed', k === i)); $('#f-zeit').value = b.textContent; schritt(3); });
$$('[data-go]').forEach(b => b.onclick = () => schritt(+b.dataset.go));
name.oninput = () => { R.name(name.value); stoss(14); };
bsp.onclick = () => galerie(bsp.dataset.p, $('img:last-child', bsp), gezeigt);
$('#nochmal').onclick = () => { konf.reset(); [...bknopf, ...zknopf].forEach(b => b.setAttribute('aria-pressed', false)); $('#f-branche').value = $('#f-zeit').value = ''; br = -1; R.leer(); schritt(0); };

/* Netlify Forms, ohne Cookies und ohne Captcha */
const LOKAL = location.protocol === 'file:' || /^(localhost$|127\.)|\.github\.io$/.test(location.hostname); // GitHub Pages verschickt keine Formulare: dort gilt die Seite als Entwurf
$$('form').forEach(fo => fo.addEventListener('submit', async e => {
  e.preventDefault(); const m = $('.meldung', fo), anfrage = fo === konf, k = $('.btn:not([type=button])', fo);
  const leer = $$('[required]', fo).find(i => !i.value.trim()); if (leer) { m.textContent = anfrage ? 'Bitte noch Name und Telefonnummer eintragen, damit wir zurückrufen können.' : 'Bitte noch Name und Telefonnummer eintragen.'; leer.focus(); return; }
  if (!LOKAL) { k.disabled = true; try { const r = await fetch('/', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams(new FormData(fo)) }); if (!r.ok) throw 0; } catch { m.textContent = 'Das Senden hat nicht geklappt. Bitte rufen Sie uns an: 034491 208699.'; return; } finally { k.disabled = false; } }
  if (anfrage) { $('#danke').textContent = `Danke, ${name.value.trim()}.`; $('#danke-text').textContent = LOKAL ? 'Das ist ein Entwurf, deshalb wurde nichts verschickt. Auf der fertigen Seite steht hier: Wir rufen Sie an.' : `Wir rufen Sie unter ${$('#f-tel').value.trim()} an.`; schritt(4); R.licht(true); }
  else { m.textContent = LOKAL ? 'Entwurf: Es wurde nichts verschickt.' : 'Danke, deine Bewerbung ist da. Wir melden uns innerhalb von 2 Werktagen.'; if (!LOKAL) fo.reset(); }
}));

/* ---- Galerie: das Foto wächst aus der Kachel ---- */
const dlg = $('#galerie'), gross = $('.gross', dlg), minis = $('.minis', dlg); let quelle = null;
function foto(d) { const i = new Image(); i.src = `img/${d}.webp`; i.alt = $('#g-name').textContent; gross.replaceChildren(i); $$('button', minis).forEach(b => b.setAttribute('aria-pressed', b.dataset.d === d)); return i; }
function wandel(tun) { return document.startViewTransition && !RUHIG ? document.startViewTransition(tun) : (tun(), null); }
function galerie(n, bild, d) {
  const [t, F] = projekte[n]; quelle = bild; $('#g-name').textContent = n; $('p', dlg).textContent = t;
  minis.innerHTML = F.length > 1 ? F.map(([x], i) => `<button type="button" data-d="${x}" aria-label="Foto ${i + 1}"><img src="img/${x}.webp" alt=""></button>`).join('') : ''; $$('button', minis).forEach(b => b.onclick = () => foto(b.dataset.d));
  if (bild) bild.style.viewTransitionName = 'foto';
  const v = wandel(async () => { if (bild) bild.style.viewTransitionName = ''; const i = foto(d || F[0][0]); i.style.viewTransitionName = 'foto'; await i.decode().catch(() => {}); dlg.showModal(); }); v?.finished.then(() => { const i = $('img', gross); if (i) i.style.viewTransitionName = ''; });
}
function zu() { const i = $('img', gross), q = quelle; if (i) i.style.viewTransitionName = 'foto'; const v = wandel(() => { if (i) i.style.viewTransitionName = ''; if (q) q.style.viewTransitionName = 'foto'; dlg.close(); }); const weg = () => { if (q) q.style.viewTransitionName = ''; }; v ? v.finished.then(weg) : weg(); }
$('.zu', dlg).onclick = zu; dlg.addEventListener('cancel', e => { e.preventDefault(); zu(); }); dlg.onclick = e => { if (e.target === dlg) zu(); };
$$('.projekt').forEach(b => b.onclick = () => galerie(b.dataset.p, $('img', b)));
$('#alle').onclick = e => { $('#weitere').hidden = false; e.currentTarget.remove(); $('#weitere button').focus({ preventScroll: true }); $$('#weitere li').forEach((l, i) => RUHIG || l.animate([{ opacity: 0, transform: 'translateY(40px) scale(.97)' }, { opacity: 1, transform: 'none' }], { duration: 700, delay: i * 60, easing: 'cubic-bezier(.22,1,.36,1)', fill: 'backwards' })); };

/* ---- Gewerke im Raum: Kamera fährt zur Fläche, der Rest wird dunkel ---- */
const modell = $('#modell'), mbild = $('.bild', modell), gk = $('#gk'), tabs = $$('.reiter button'), punkte = $$('.punkt'), flaechen = {};
function zeige(k, vonHand) {
  const [n, d, t, [px, py]] = gewerke[k], fx = px / 1920, fy = py / 1200, z = 1.32, fe = $('.fenster', modell).getBoundingClientRect(), bw = Math.max(fe.width, fe.height * 1.6), bh = bw / 1.6, gx = Math.max(0, (bw * z - fe.width) / 2 / bw), gy = Math.max(0, (bh * z - fe.height) / 2 / bh), c = (v, g) => Math.min(g, Math.max(-g, v)) * 100;
  const rechts = innerWidth >= 900 ? .1 : 0; mbild.style.setProperty('--vs', z); mbild.style.setProperty('--vx', c((.5 - fx) * z + rechts, gx) + '%'); mbild.style.setProperty('--vy', c((.5 - fy) * z - rechts * .5, gy) + '%');
  if (!flaechen[k]) { const [x0, y0, x1, y1] = GEO.lage[k], i = new Image(); i.src = `raum/${k}_tag.webp`; i.alt = ''; i.className = 'flaeche'; i.style.cssText = `left:${x0 / 19.2}%;top:${y0 / 12}%;width:${(x1 - x0) / 19.2}%;height:${(y1 - y0) / 12}%`; punkte[0].before(i); flaechen[k] = i; i.offsetWidth; }
  const gr = gk.getBoundingClientRect(), lage = e => parseFloat(mbild.style.getPropertyValue(e)) / 100; // Punkte unter der Textkarte ausblenden
  punkte.forEach(b => { const [, , , [qx, qy]] = gewerke[b.dataset.g], X = fe.left + fe.width / 2 + (lage('--vx') + (qx / 1920 - .5) * z) * bw, Y = fe.top + fe.height / 2 + (lage('--vy') + (qy / 1200 - .5) * z) * bh; b.classList.toggle('weg', X < fe.left + 26 || X > fe.right - 26 || Y < fe.top + 26 || Y > fe.bottom - 26 || X > gr.left - 26 && X < gr.right + 26 && Y > gr.top - 26 && Y < gr.bottom + 26); });
  modell.classList.add('an'); for (const j in flaechen) flaechen[j].classList.toggle('an', j === k); punkte.forEach(b => b.classList.toggle('an', b.dataset.g === k));
  tabs.forEach(b => { const an = b.dataset.g === k; b.setAttribute('aria-selected', an); b.tabIndex = an ? 0 : -1; if (an) { gk.setAttribute('aria-labelledby', b.id); if (vonHand) b.parentElement.scrollTo({ left: b.offsetLeft - (b.parentElement.clientWidth - b.offsetWidth) / 2, behavior: RUHIG ? 'auto' : 'smooth' }); } });
  $('h3', gk).textContent = n; $('p', gk).textContent = t; $('img', gk).src = `img/${d}.webp`; if (vonHand && !RUHIG) [...gk.children].forEach(e => e.animate([{ opacity: 0, transform: 'translateY(12px)' }, { opacity: 1, transform: 'none' }], { duration: 500, easing: 'cubic-bezier(.22,1,.36,1)' }));
}
[...tabs, ...punkte].forEach(b => b.onclick = () => zeige(b.dataset.g, true));
$('.reiter').onkeydown = e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!d) return; e.preventDefault(); const i = (tabs.indexOf(document.activeElement) + d + tabs.length) % tabs.length; tabs[i].focus({ preventScroll: true }); zeige(tabs[i].dataset.g, true); };
zeige('t'); let gesehen = false; nachsehen(modell, an => { if (an && !gesehen) { gesehen = true; zeige('t'); } }, { rootMargin: '200px' });

/* ---- Vergleich, Karte, Licht auf dem Glas ---- */
$('#vn-regler').oninput = e => $('#vn').style.setProperty('--x', e.target.value + '%');
const strecke = $('#strecke'), kmText = $('#km'), orte = $$('.ort');
function ort(o) { orte.forEach(x => x.classList.toggle('an', x === o)); kmText.textContent = `${o.dataset.n}: ${o.dataset.km} Kilometer Luftlinie`; const a = [+strecke.getAttribute('x2'), +strecke.getAttribute('y2')], z = [+o.dataset.x, +o.dataset.y], t0 = performance.now(); ort.l = t0; const l = t => { if (ort.l !== t0) return; const e = RUHIG ? 1 : 1 - (1 - Math.min(1, (t - t0) / 450)) ** 3; strecke.setAttribute('x2', a[0] + (z[0] - a[0]) * e); strecke.setAttribute('y2', a[1] + (z[1] - a[1]) * e); if (e < 1) requestAnimationFrame(l); }; requestAnimationFrame(l); }
orte.forEach(o => { o.onpointerenter = o.onclick = o.onfocus = () => { if (!o.classList.contains('an')) ort(o); }; });
$$('.lichter').forEach(l => nachsehen(l, an => l.classList.toggle('da', an)));
if (matchMedia('(hover:hover)').matches) addEventListener('pointermove', e => { const g = e.target.closest?.('.glas'); if (!g) return; const r = g.getBoundingClientRect(); g.style.setProperty('--mx', e.clientX - r.left + 'px'); g.style.setProperty('--my', e.clientY - r.top + 'px'); }, { passive: true });

/* ---- Echte Lichtbrechung am Glasrand. Nur Chromium kann SVG-Filter auf den Hintergrund anwenden, sonst bleibt die Unschärfe ---- */
function linse(el, staerke, rest) {
  const b = el.offsetWidth, h = el.offsetHeight, r = h / 2, c = document.createElement('canvas'); c.width = b; c.height = h; const x = c.getContext('2d'), d = x.createImageData(b, h);
  for (let j = 0; j < h; j++) for (let i = 0; i < b; i++) { const qx = Math.max(Math.abs(i - b / 2) - (b / 2 - r), 0) * Math.sign(i - b / 2), qy = j - h / 2, l = Math.hypot(qx, qy) || 1, k = Math.max(0, Math.min(1, (l - r * .35) / (r * .65))) ** 2.2, o = (j * b + i) * 4; d.data[o] = 128 - qx / l * k * 127; d.data[o + 1] = 128 - qy / l * k * 127; d.data[o + 2] = 128; d.data[o + 3] = 255; }
  x.putImageData(d, 0, 0); const id = 'linse' + linse.n++; document.body.insertAdjacentHTML('beforeend', `<svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="${id}" x="0" y="0" width="${b}" height="${h}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB"><feImage href="${c.toDataURL()}" x="0" y="0" width="${b}" height="${h}" result="k"/><feDisplacementMap in="SourceGraphic" in2="k" scale="${staerke}" xChannelSelector="R" yChannelSelector="G"/></filter></svg>`);
  el.style.backdropFilter = `url(#${id}) ${rest}`;
}
linse.n = 0;
if (navigator.userAgentData?.brands.some(b => b.brand === 'Chromium') && !matchMedia('(prefers-reduced-transparency:reduce)').matches) linse($('.griff .glas'), 70, 'saturate(150%) brightness(1.1)');
})();

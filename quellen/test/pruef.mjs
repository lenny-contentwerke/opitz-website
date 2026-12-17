// Prüft viele Breiten: waagerechtes Überlaufen, überlappende Texte/Knöpfe, abgeschnittener Text
import p from 'puppeteer-core';
const b = await p.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const G = process.argv[2] ? process.argv.slice(2).map(x => x.split('x').map(Number)) : [[320, 568], [360, 740], [390, 844], [430, 932], [600, 960], [768, 1024], [820, 1180], [900, 700], [1024, 768], [1180, 820], [1280, 720], [1440, 900], [1920, 1080], [2560, 1300]];
for (const [w, h] of G) {
  const s = await b.newPage(); await s.setViewport({ width: w, height: h }); await s.goto('http://localhost:4173/', { waitUntil: 'load' });
  const r = await s.evaluate(async () => {
    const W = ms => new Promise(r => setTimeout(r, ms)), D = document.documentElement, out = []; await W(700);
    document.querySelector('#alle').click(); document.querySelectorAll('img[loading]').forEach(i => i.loading = 'eager'); await W(900);
    if (D.scrollWidth > D.clientWidth) out.push('ÜBERLAUF ' + D.scrollWidth + '>' + D.clientWidth);
    const sicht = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 2 && r.height > 2 && e.checkVisibility({ opacityProperty: true, visibilityProperty: true, contentVisibilityAuto: true }) && !(e.closest('details:not([open])') && !e.closest('summary')) && c.opacity > .05 && !e.closest('[hidden],.nur-vorlesen,.honig,.auf:not(.offen),dialog:not([open])'); };
    const test = (wurzel, n) => {
      const E = [...wurzel.querySelectorAll('h1,h2,h3,p,legend,label.feld,button:not(.punkt),a,summary,li,input:not([type=hidden]):not([type=range]):not([type=checkbox]),textarea,select,figcaption,address,.waage,.beispiel')].filter(sicht);
      for (let i = 0; i < E.length; i++) for (let j = i + 1; j < E.length; j++) {
        const a = E[i], c = E[j]; if (a.contains(c) || c.contains(a) || a.closest('.reiter')) continue;
        const A = a.getBoundingClientRect(), B = c.getBoundingClientRect(), x = Math.min(A.right, B.right) - Math.max(A.left, B.left), y = Math.min(A.bottom, B.bottom) - Math.max(A.top, B.top);
        if (x > 2 && y > 2) out.push(`${n}: "${(a.innerText || a.className || a.id).slice(0, 24)}" x "${(c.innerText || c.className || c.id).slice(0, 24)}" ${x | 0}x${y | 0}`);
      }
      for (const e of E) if (e.scrollWidth > e.clientWidth + 2 && e.clientWidth && getComputedStyle(e).display !== 'inline' && !/INPUT|TEXTAREA|SELECT/.test(e.tagName)) out.push(`${n}: abgeschnitten "${(e.innerText || '').slice(0, 30)}" ${e.scrollWidth}>${e.clientWidth}`);
      for (const e of E) { const r = e.getBoundingClientRect(); if ((r.right > innerWidth + 1 || r.left < -1) && !e.closest('.reiter')) out.push(`${n}: aus dem Bild "${(e.innerText || '').slice(0, 24)}"`); }
    };
    for (const q of ['#kopf', '#projekte', '#leistungen', '#fortschritt', '#unternehmen', '#karriere', '#fragen', 'footer']) test(document.querySelector(q), q);
    const T = [...document.querySelectorAll('.karte text')].map(t => [t.textContent, t.getBoundingClientRect()]); for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) { const [a, A] = T[i], [c, B] = T[j]; if (Math.min(A.right, B.right) - Math.max(A.left, B.left) > 1 && Math.min(A.bottom, B.bottom) - Math.max(A.top, B.top) > 2) out.push(`Karte: ${a} x ${c}`); }
    scrollTo(0, 0); await W(500); test(document.querySelector('.stage'), 'start');
    const st = document.querySelector('#start').getBoundingClientRect(), ko = document.querySelector('#kopf').getBoundingClientRect(); if (st.top < ko.bottom) out.push('Startzeile unter Navigation ' + (st.top | 0));
    const A = document.querySelector('#ausbau');
    for (const p of [.17, .31, .44, .83]) { scrollTo(0, p * A.offsetHeight); await W(700); const r = document.querySelector('#phase').getBoundingClientRect(); if (r.bottom > innerHeight || r.top < ko.bottom || r.left < 0 || r.right > innerWidth) out.push('Phasenkarte ' + p + ' ' + [r.top | 0, r.bottom | 0]); }
    scrollTo(0, A.offsetHeight); await W(1500);
    const F = document.querySelector('#konf'), mass = n => { const r = F.getBoundingClientRect(); test(F, 'Schritt ' + n); out.push('i ' + n + ': ' + (r.top | 0) + '-' + (r.bottom | 0) + (r.bottom > innerHeight ? ' LANG' : '')); if (r.top < ko.bottom - 1) out.push('Formular unter Navigation'); };
    mass(0); document.querySelectorAll('#branchen button')[4].click(); await W(1100); mass(1); document.querySelector('[data-go="2"]').click(); await W(1100); mass(2); document.querySelector('#zeiten button').click(); await W(1100); mass(3); return out;
  });
  const f = r.filter(x => !x.startsWith('i ')); console.log(`${w}x${h}`, f.length ? '\n  ' + [...new Set(f)].slice(0, 14).join('\n  ') : 'ok', '|', r.filter(x => x.startsWith('i ')).map(x => x.slice(2)).join(' ; ')); await s.close();
}
await b.close();

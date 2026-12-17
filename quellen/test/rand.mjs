import p from 'puppeteer-core';
const b=await p.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--use-angle=d3d11','--ignore-gpu-blocklist']});
const W=ms=>new Promise(r=>setTimeout(r,ms)); let i=0;
const neu=async(w,h,ruhig)=>{const s=await b.newPage();s.on('pageerror',e=>console.log('FEHLER',e.message));s.on('response',r=>r.status()>=400&&console.log(r.status(),r.url()));if(ruhig)await s.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);await s.setViewport({width:w,height:h});await s.goto('http://localhost:4173/',{waitUntil:'networkidle0'});await W(800);return s};
const bild=async(s)=>s.screenshot({path:`../shots/r${i++}.png`});
let s=await neu(1440,900);
await s.evaluate(()=>scrollTo(0,document.querySelector('#ausbau').offsetHeight));await W(2500);
// alle Branchen: komplett fertig
for(let k=0;k<7;k++){await s.evaluate(k=>{document.querySelectorAll('#branchen button')[k].click()},k);await W(900);if(!await s.evaluate(()=>document.querySelector('#g-alles').checked))await s.evaluate(()=>document.querySelector('#g-alles').click());await W(k?600:4000);await s.evaluate(()=>document.querySelector('[data-go="2"]').click());await W(900);await s.evaluate(k=>document.querySelectorAll('#zeiten button')[k%3].click(),k);await W(2800);await s.evaluate(k=>{const n=document.querySelector('#f-name');n.value=['Physiotherapie Müller-Lüdenscheidt und Partner GbR','Haus am See','Reifen Schulze','GOLDBECK Ost GmbH','Stadtverwaltung Altenburg, Fachdienst Hochbau','Ahorn','X'][k];n.oninput()},k);await W(900);await bild(s);for(const g of [2,1,0]){await s.evaluate(g=>[...document.querySelectorAll(`[data-go="${g}"]`)].find(e=>e.offsetParent&&e.matches('.rund')).click(),g);await W(900)}}
// Alles abwählen, einzelne abwählen
console.log('zurück auf Schritt 0:',await s.evaluate(()=>[...document.querySelectorAll('.schritt')].filter(e=>e.offsetParent).map(e=>e.dataset.s)));
await s.evaluate(()=>document.querySelectorAll('#branchen button')[0].click());await W(900);await s.evaluate(()=>document.querySelector('#g-alles').click());await W(2500);console.log('Alles aus:',await s.evaluate(()=>document.querySelectorAll('#gewerke input:checked').length));await bild(s);
// leer absenden
await s.evaluate(()=>document.querySelector('[data-go="2"]').click());await W(900);await s.evaluate(()=>document.querySelector('#zeiten button').click());await W(1200);await s.evaluate(()=>{document.querySelector('#f-name').value='';document.querySelector('#konf .schritt[data-s="3"] .btn').click()});await W(500);console.log('leer gesendet -> Schritt',await s.evaluate(()=>[...document.querySelectorAll('.schritt')].filter(e=>e.offsetParent).map(e=>e.dataset.s)+' Fokus '+document.activeElement.id));
// Fenster ändern mitten im Formular
await s.setViewport({width:820,height:1100});await W(1500);await bild(s);await s.setViewport({width:1440,height:900});await W(1500);await bild(s);await s.close();
// Tastatur
s=await neu(1440,900);const F=[];for(let k=0;k<12;k++){await s.keyboard.press('Tab');F.push(await s.evaluate(()=>{const e=document.activeElement,r=e.getBoundingClientRect();return (e.innerText||e.value||e.id||e.className).trim().slice(0,16)+(r.width&&r.top>=0&&r.bottom<=innerHeight?'':' (nicht sichtbar)')}))}console.log('Tab:',F.join(' > '));
await s.evaluate(()=>document.querySelector('a[href="#anfrage"]').click());await W(3500);console.log('Anfragen-Knopf -> y',await s.evaluate(()=>[scrollY,document.querySelector('#ausbau').offsetHeight,document.querySelector('#konf').getBoundingClientRect().top|0,getComputedStyle(document.querySelector('#konf')).opacity]));await bild(s);await s.close();
// reduzierte Bewegung
s=await neu(1440,900,true);await bild(s);await s.evaluate(()=>document.querySelector('#anfrage').scrollIntoView());await W(900);await s.evaluate(()=>document.querySelectorAll('#branchen button')[3].click());await W(500);await s.evaluate(()=>document.querySelector('#g-alles').click());await W(900);await bild(s);await s.close();
await b.close();

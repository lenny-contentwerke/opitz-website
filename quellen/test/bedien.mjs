// Prüft das Gleiten mit Rad, Touchpad, Finger, Tastatur und Menü
import p from 'puppeteer-core';
const b=await p.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist']});
const W=ms=>new Promise(r=>setTimeout(r,ms));
async function seite(w,h,mob){const s=await b.newPage();s.on('pageerror',e=>console.log('FEHLER',e.message));s.on('console',m=>['error','warn'].includes(m.type())&&console.log('KONSOLE',m.text()));await s.setViewport({width:w,height:h,isMobile:!!mob,hasTouch:!!mob,deviceScaleFactor:mob?2:1});await s.goto('http://localhost:4173/',{waitUntil:'networkidle0'});await W(3500);
 s.st=()=>s.evaluate(()=>({p:+Raum.p.toFixed(3),y:Math.round(scrollY)}));
 s.mess=async f=>{await s.evaluate(()=>{window.F=[];window.lauf=true;let v=performance.now();const l=n=>{F.push(n-v);v=n;lauf&&requestAnimationFrame(l)};requestAnimationFrame(l)});await f();return s.evaluate(()=>{lauf=false;F.shift();const T=F.sort((a,b)=>a-b);return {fps:Math.round(1000/(T.reduce((a,b)=>a+b)/T.length)),max:Math.round(T.at(-1))}})};return s}
const s=await seite(1440,900);await s.mouse.move(1000,500);const A=5580,rad=async(n,d=100,ms=70)=>{for(let i=0;i<n;i++){await s.mouse.wheel({deltaY:d});await W(ms)}};
await rad(2);await W(1500);console.log('2 Rasten vom Start (bleibt in der Startansicht):',await s.st());
await rad(2);await W(2500);console.log('2 weitere -> Ständerwerk läuft fertig (.24):',await s.st());
await rad(1);await W(2500);console.log('1 Raste -> Dämmung fertig (.366):',await s.st());
await rad(1,-100);await W(2500);console.log('1 Raste zurück -> Beginn Dämmung (.24):',await s.st());
await s.evaluate(A=>scrollTo(0,.878*A),A);await W(1200);console.log('gesetzt ohne Eingabe (bleibt .878):',await s.st());
await rad(1);await W(3000);console.log('1 Raste -> durch die Tür ins Formular (1, y=5580):',await s.st());
await rad(1,-100);await W(3000);console.log('1 Raste zurück -> Übergabe (.878):',await s.st());
await rad(40,6,12);await W(2600);console.log('Touchpad fein:',await s.st());
await s.keyboard.press('PageDown');await W(2500);console.log('Bild ab:',await s.st());await s.keyboard.press('End');await W(1500);console.log('Ende:',await s.st());await s.keyboard.press('Home');await W(1500);console.log('Pos1:',await s.st());
console.log('Klick Anfrage stellen:',await s.mess(async()=>{await s.click('#start a[href="#anfrage"]');await W(3200)}),await s.st(),await s.evaluate(()=>location.hash));
for(const h of ['projekte','leistungen','karriere']){const f=await s.mess(async()=>{await s.click(`#kopf nav a[href="#${h}"]`);await W(2900)});console.log(h,f,await s.st(),'oben bei',await s.evaluate(h=>Math.round(document.querySelector('#'+h).getBoundingClientRect().top),h))}
await s.click('#kopf .logo');await W(600);await s.mouse.wheel({deltaY:100});await W(1800);console.log('Fahrt mit Rad abgebrochen:',await s.st());
await s.evaluate(()=>document.querySelector('.projekt').scrollIntoView({block:'center'}));await W(600);await s.evaluate(()=>document.querySelector('.projekt').click());await W(900);const v=await s.st();await rad(4);await W(700);console.log('Galerie offen, Seite bleibt stehen:',v.y,(await s.st()).y);
await s.close();
const m=await seite(390,844,true),c=await m.createCDPSession();const wisch=async(d,v=1500)=>{await c.send('Input.synthesizeScrollGesture',{x:190,y:600,yDistance:-d,speed:v,gestureSourceType:'touch',preventFling:false})};
console.log('Handy:',await m.mess(async()=>{for(let i=0;i<5;i++){await wisch(420);await W(1900);console.log('  gewischt',await m.st())}for(let i=0;i<5;i++){await wisch(420);await W(1900);console.log('  gewischt',await m.st())}}));
await b.close();

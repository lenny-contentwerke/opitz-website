import p from 'puppeteer-core'; import fs from 'fs';
// node lauf.mjs breite hoehe name "js; js" ...  -> je Schritt ein Bild
const [w,h,name,...S]=process.argv.slice(2);
const b=await p.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist'],defaultViewport:{width:+w,height:+h,isMobile:+w<800,hasTouch:+w<800,deviceScaleFactor:1}});
const s=await b.newPage(); s.on('console',m=>['error','warn'].includes(m.type())&&console.log('KONSOLE',m.text())); s.on('pageerror',e=>console.log('FEHLER',e.message)); s.on('requestfailed',r=>console.log('FEHLT',r.url())); s.on('response',r=>r.status()>=400&&console.log(r.status(),r.url()));
await s.goto('http://localhost:4173/',{waitUntil:'networkidle0'}); await new Promise(r=>setTimeout(r,1500));
await s.evaluate(()=>{window.warte=ms=>new Promise(r=>setTimeout(r,ms));window.zu=async(p,ms=1500)=>{scrollTo(0,p*document.querySelector('#ausbau').offsetHeight);await warte(ms);return +Raum.p.toFixed(3)};window.hin=async(q,ms=1200)=>{document.querySelector(q).scrollIntoView();await warte(ms)};window.k=q=>document.querySelector(q).click()});
let i=0; for(const j of S){const r=await s.evaluate(`(async()=>{${j}})()`);if(r!==undefined)console.log(JSON.stringify(r)); await s.screenshot({path:`../shots/${name}${i++}.png`});}
await b.close();

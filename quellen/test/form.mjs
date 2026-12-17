import p from 'puppeteer-core';
const [w,h,name,d]=process.argv.slice(2);
const b=await p.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist'],defaultViewport:{width:+w,height:+h,isMobile:+w<800,hasTouch:+w<800,deviceScaleFactor:+d||1}});
const namen=['Physiotherapie Sonnenhof','Pflegeheim Am Park','Hofladen Linde','Kanzlei Berger','Rathaus Schmölln','Hotel Goldener Löwe','Familie Richter'];let n=0;
for(let i=0;i<7;i++){const s=await b.newPage();s.on('pageerror',e=>console.log('FEHLER',e.message));s.on('console',m=>['error','warn'].includes(m.type())&&console.log('KONSOLE',m.text()));
 await s.goto('http://localhost:4173/',{waitUntil:'networkidle0'});
 await s.evaluate(async(i,nm)=>{const W=ms=>new Promise(r=>setTimeout(r,ms));scrollTo(0,document.querySelector('#ausbau').offsetHeight);await W(1800);document.querySelectorAll('#branchen button')[i].click();await W(900);document.querySelector('#g-alles').click();await W(3200);document.querySelector('[data-go="2"]').click();await W(700);document.querySelectorAll('#zeiten button')[i%3].click();await W(1800);const f=document.querySelector('#f-name');f.value=nm;f.oninput();await W(900)},i,namen[i]);
 await s.screenshot({path:`../shots/${name}${n++}.png`});
 await s.evaluate(async()=>{document.querySelector('#f-tel').value='034491 1';document.querySelector('#konf').requestSubmit();await new Promise(r=>setTimeout(r,4800))});
 await s.screenshot({path:`../shots/${name}${n++}.png`});await s.close()}
await b.close();

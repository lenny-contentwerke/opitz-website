// Scrollt mit echten Mausrad-Rasten und misst je Bild, wie gleichmäßig die Bewegung ist
import p from 'puppeteer-core'; import fs from 'fs';
const [w,h,name]=[+process.argv[2]||1440,+process.argv[3]||900,process.argv[4]||'rad'];
const b=await p.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist','--enable-smooth-scrolling']});
const s=await b.newPage();s.on('pageerror',e=>console.log('FEHLER',e.message));await s.setViewport({width:w,height:h});await s.goto('http://localhost:4173/',{waitUntil:'load'});await new Promise(r=>setTimeout(r,4000));
await s.mouse.move(w*.7,h*.6);
await s.evaluate(()=>{window.M=[];const l=n=>{M.push([n,Raum.p,scrollY]);requestAnimationFrame(l)};requestAnimationFrame(l)});
const W=ms=>new Promise(r=>setTimeout(r,ms));
for(let k=0;k<16;k++){for(let i=0;i<4;i++){s.mouse.wheel({deltaY:100});await W(70)}await W(650)} // Schübe von vier Rasten, wie man wirklich scrollt
await W(1800);const M=await s.evaluate(()=>M);await b.close();fs.writeFileSync(`../shots/${name}.json`,JSON.stringify(M));
const V=[];for(let i=1;i<M.length;i++){const dt=M[i][0]-M[i-1][0];V.push([(M[i][1]-M[i-1][1])/dt*1e3,M[i][1],dt])}
let ruck=0,stopp=0,max=0;for(let i=1;i<V.length;i++){const a=Math.abs(V[i][0]-V[i-1][0])/Math.max(V[i][2],1)*1e3;ruck+=a*a;max=Math.max(max,a)}
const still=V.filter(v=>Math.abs(v[0])<1e-4).length;
console.log(`${name}: Beschleunigung RMS ${(Math.sqrt(ruck/V.length)).toFixed(3)}  max ${max.toFixed(2)}  Standbilder ${(still/V.length*100).toFixed(0)}%  Ende p=${M.at(-1)[1].toFixed(3)} y=${M.at(-1)[2]}  Bildzeit p95 ${V.map(v=>v[2]).sort((a,b)=>a-b)[V.length*.95|0].toFixed(1)}`);

// Vergleicht Nachbarbilder über den ganzen Ablauf: Ausreißer sind sichtbare Sprünge
import p from 'puppeteer-core';
const b=await p.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist']});
for(const [w,h] of [[1440,900],[390,844]]){const s=await b.newPage();await s.setViewport({width:w,height:h});await s.goto('http://localhost:4173/',{waitUntil:'networkidle0'});await new Promise(r=>setTimeout(r,3500));
const D=await s.evaluate(async()=>{const c=document.createElement('canvas');c.width=192;c.height=120;const x=c.getContext('2d',{willReadFrequently:true}),q=document.querySelector('#szene');let alt=null;const D=[];
 for(let i=0;i<=1000;i++){Raum.fortschritt(i/1000);Raum.sofort();x.drawImage(q,0,0,192,120);const d=x.getImageData(0,0,192,120).data;if(alt){let m=0;for(let k=0;k<d.length;k+=4)m+=Math.abs(d[k]-alt[k])+Math.abs(d[k+1]-alt[k+1])+Math.abs(d[k+2]-alt[k+2]);D.push(+(m/(192*120*3)).toFixed(2))}alt=d;if(i%50===0)await new Promise(r=>setTimeout(r))}return D});
 const R=D.map((v,i)=>{const n=D.slice(Math.max(0,i-5),i+6).sort((a,b)=>a-b),m=n[n.length>>1];return [((i+1)/1000).toFixed(3),v,+(v-m).toFixed(2)]}).filter(v=>v[2]>1.2).sort((a,b)=>b[2]-a[2]).slice(0,14).sort((a,b)=>a[0]-b[0]);
 console.log(w+'x'+h,'max',Math.max(...D),'Sprünge (p, Unterschied, über Nachbarn):',JSON.stringify(R));await s.close()}
await b.close();

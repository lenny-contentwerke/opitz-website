// sucht schwarze Ränder in der Tür und prüft, ob der hintere Raum ohne Knick wächst
import p from 'puppeteer-core';
const b=await p.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist']});
for(const [w,h] of [[1440,900],[1920,1080],[1280,720],[1024,768],[2560,1080],[820,1180],[390,844],[844,390]]){const s=await b.newPage();await s.setViewport({width:w,height:h});await s.goto('http://localhost:4173/',{waitUntil:'networkidle0'});await new Promise(r=>setTimeout(r,2500));
const D=await s.evaluate(async()=>{const q=document.querySelector('#szene'),c=document.createElement('canvas');c.width=q.width;c.height=q.height;const x=c.getContext('2d',{willReadFrequently:true}),D=[];for(let i=890;i<=1000;i+=2){Raum.fortschritt(i/1000);Raum.sofort();x.drawImage(q,0,0);const H=innerWidth<900&&innerWidth<=innerHeight?.4:1,d=x.getImageData(0,0,c.width,c.height*H).data;let n=0;for(let k=0;k<d.length;k+=4)if(d[k]===10&&d[k+1]===10&&d[k+2]===12)n++;if(n>c.width*.5)D.push([i/1000,n])}return D});
console.log(w+'x'+h,D.length?'schwarz: '+JSON.stringify(D):'keine schwarzen Ränder');await s.close()}
await b.close();

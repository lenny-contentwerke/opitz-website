import p from 'puppeteer-core';
for(let i=0;i<3;i++){const b=await p.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist']});
 const s=await b.newPage();await s.setViewport({width:1440,height:900});
 await s.evaluateOnNewDocument(()=>{window.LF=[];window.LT=[];let v=performance.now();const l=n=>{if(n-v>45)LF.push([Math.round(v),Math.round(n-v),+(window.Raum?.p??0).toFixed(3),Math.round(scrollY)]);v=n;requestAnimationFrame(l)};requestAnimationFrame(l);
  new PerformanceObserver(e=>e.getEntries().forEach(x=>LT.push([Math.round(x.startTime),Math.round(x.duration),x.scripts?.map(q=>q.sourceFunctionName+':'+Math.round(q.duration)).join(',')]))).observe({type:'long-animation-frame',buffered:true})});
 await s.goto('http://localhost:4173/',{waitUntil:'load'});await new Promise(r=>setTimeout(r,2500));
 const r=await s.evaluate(async()=>{const A=document.querySelector('#ausbau').offsetHeight,H=document.body.scrollHeight,f=(ms,a,b)=>new Promise(r=>{const s=performance.now(),l=n=>{const q=Math.min(1,(n-s)/ms);scrollTo(0,a+q*(b-a));q<1?requestAnimationFrame(l):r()};requestAnimationFrame(l)});const t0=performance.now();await f(8000,0,A);const t1=performance.now();await f(4000,A,H);return {t0,t1,LF,LT,A}});
 console.log(JSON.stringify(r));await b.close()}

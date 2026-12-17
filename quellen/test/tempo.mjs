import p from 'puppeteer-core';
const b=await p.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist']});
for(const [w,h,d,dros] of [[1920,1080,1,1],[1440,900,1,1],[1440,900,1,1],[390,844,3,4],[390,844,3,4]]){
 const s=await b.newPage();let B=0,bilder=0;s.on('response',async r=>{try{const n=+r.headers()['content-length']||0;B+=n;if(/raum\//.test(r.url()))bilder+=n}catch{}});
 await s.setViewport({width:w,height:h,deviceScaleFactor:d});if(dros>1)await s.emulateCPUThrottling(dros);
 await s.evaluateOnNewDocument(()=>{window.cls=0;window.lcp=0;new PerformanceObserver(l=>l.getEntries().forEach(e=>{if(!e.hadRecentInput)cls+=e.value})).observe({type:'layout-shift',buffered:true});new PerformanceObserver(l=>l.getEntries().forEach(e=>lcp=e.startTime)).observe({type:'largest-contentful-paint',buffered:true})});
 await s.goto('http://localhost:4173/',{waitUntil:'load'});const beiLoad=B;await new Promise(r=>setTimeout(r,3000));
 const t=await s.evaluate(async()=>{const mess=async(ms,f)=>{const T=[];let v=performance.now(),s=v;await new Promise(r=>{const l=n=>{T.push(n-v);v=n;f((n-s)/ms);n-s<ms?requestAnimationFrame(l):r()};requestAnimationFrame(l)});T.sort((a,b)=>a-b);return {fps:Math.round(1000/(T.reduce((a,b)=>a+b)/T.length)),p95:+T[T.length*.95|0].toFixed(1),max:+T.at(-1).toFixed(0)}};
  const lcp0=lcp,A=document.querySelector("#ausbau").offsetHeight,H=document.body.scrollHeight;const bau=await mess(8000,q=>scrollTo(0,q*A)),W=ms=>new Promise(r=>setTimeout(r,ms));await W(800);
  document.querySelectorAll('#branchen button')[0].click();await W(1200);document.querySelector('#g-alles').click();const gewerke=await mess(4000,()=>{});const rest=await mess(4000,q=>scrollTo(0,A+q*(H-A)));return {bau,gewerke,rest,cls:+cls.toFixed(4),lcp:Math.round(lcp0)}});
 console.log(`${w}x${h}@${d}${dros>1?' CPU/'+dros:''}`,JSON.stringify(t),'bis load',Math.round(beiLoad/1024)+'KB','gesamt',Math.round(B/1024)+'KB'); await s.close()}
await b.close();

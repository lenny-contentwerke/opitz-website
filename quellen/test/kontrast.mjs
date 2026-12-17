// Misst den echten Kontrast: Text ausblenden, Hintergrund hinter jedem Text abfotografieren, schlechtesten Wert nehmen (5-%-Quantil)
import p from 'puppeteer-core'; import { execFileSync } from 'child_process'; import fs from 'fs';
const b = await p.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const jobs = [];
for (const [w, h] of [[1440, 900], [390, 844]]) {
  const s = await b.newPage(); await s.setViewport({ width: w, height: h }); await s.goto('http://localhost:4173/', { waitUntil: 'networkidle0' });
  await s.evaluate(() => { window.W = ms => new Promise(r => setTimeout(r, ms)); window.zu = async p => { scrollTo(0, p * document.querySelector('#ausbau').offsetHeight); await W(1400); }; window.hin = async q => { document.querySelector(q).scrollIntoView(); await W(1300); }; });
  const S = [['start', 'scrollTo(0,0);await W(1200)'], ['staender', 'await zu(.17)'], ['platten', 'await zu(.44)'], ['farbe', 'await zu(.59)'], ['boden', 'await zu(.7)'], ['uebergabe', 'await zu(.84)'], ['form0', 'await zu(1);await W(1200)'], ['form1', "document.querySelectorAll('#branchen button')[0].click();await W(1800)"], ['form1b', "for(const k of 'mbf')document.querySelector(`#gewerke [data-g=${k}]`).click();await W(3000)"], ['form2', "document.querySelector('[data-go=\"2\"]').click();await W(1300)"], ['form3', "document.querySelector('#zeiten button').click();await W(2500)"], ['danke', "const n=document.querySelector('#f-name');n.value='Praxis Sonnenhof';n.oninput();document.querySelector('#f-tel').value='1';document.querySelector('#konf').requestSubmit();await W(5000)"], ['projekte', "await hin('#projekte')"], ['projekte2', 'scrollBy(0,innerHeight*.75);await W(1200)'], ['leistungen', "await hin('#leistungen')"], ['leistungen2', 'scrollBy(0,250);await W(900)'], ['akustik', "document.querySelector('#tab-a').click();await W(1500)"], ['fort', "await hin('#fortschritt')"], ['firma', "await hin('#unternehmen')"], ['firma2', 'scrollBy(0,innerHeight*.75);await W(1200)'], ['karriere', "await hin('#karriere')"], ['karriere2', 'scrollBy(0,innerHeight*.75);await W(1000)'], ['fuss', "scrollTo(0,9e9);await W(1200)"]];
  for (const [n, j] of S) {
    const T = await s.evaluate(`(async()=>{${j};
      const out=[],wk=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let t;
      while(t=wk.nextNode()){const x=t.textContent.trim(),e=t.parentElement;if(!x||!e.checkVisibility({opacityProperty:true,visibilityProperty:true,contentVisibilityAuto:true})||e.closest('.nur-vorlesen,.honig,script,style,noscript,.auf:not(.offen)'))continue;
        if(e.closest('details:not([open])')&&!e.closest('summary'))continue;
        const r=document.createRange();r.selectNodeContents(t);const q=r.getBoundingClientRect(),c=getComputedStyle(e);if(q.width<3||q.top<0||q.bottom>innerHeight||q.left<0||q.right>innerWidth)continue;
        const m=document.elementFromPoint(q.left+q.width/2,q.top+q.height/2);if(m&&!e.contains(m)&&!m.contains(e)&&e.tagName!=='text'&&!m.closest('label'))continue;
        let o=1;for(let a=e;a;a=a.parentElement)o*=+getComputedStyle(a).opacity;if(o<.9)continue;
        out.push([x.slice(0,34),q.left,q.top,q.width,q.height,e.tagName==='text'?c.fill:c.color,parseFloat(c.fontSize),+c.fontWeight])}
      const st=document.createElement('style');st.id='aus';st.textContent='*{color:transparent!important;caret-color:transparent!important;text-shadow:none!important;transition:none!important}text{fill:transparent!important}svg:not(.karte){opacity:0!important}::placeholder{color:transparent!important}';document.head.append(st);await W(150);return out})()`);
    const f = `../shots/k_${w}_${n}.png`; await s.screenshot({ path: f }); await s.evaluate(() => document.querySelector('#aus').remove()); jobs.push({ n: `${w} ${n}`, f, T });
  }
  await s.close();
}
await b.close(); fs.writeFileSync('kontrast.json', JSON.stringify(jobs)); process.stdout.write(execFileSync('python', ['kontrast.py'], { encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf8' } }));

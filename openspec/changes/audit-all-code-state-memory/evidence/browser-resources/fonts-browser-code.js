async (page) => {
 const results=[];
 for(const path of ["prototype/research/index.html", "prototype/wide-map/index.html", "prototype/features/index.html", "prototype/features/review.html", "prototype/features/sheet.html", "prototype/features/bounds-probe.html", "prototype/rocket-models/index.html", "prototype/composition/index.html", "prototype/composition/review.html", "prototype/composition/recheck.html", "prototype/focus/index.html", "prototype/countdown-status/index.html", "prototype/relay/index.html", "prototype/relay/header.html", "prototype/marker/compare.html", "prototype/marker/index.html", "prototype/qualification/index.html", "prototype/qualification/review.html"]){
  await page.goto('http://127.0.0.1:58386/'+path);
  await page.waitForFunction(()=>['loaded','error'].includes(document.documentElement.dataset.fonts));
  const state=await page.evaluate(()=>({fonts:document.documentElement.dataset.fonts,status:document.querySelector('#status,#run-status')?.textContent,loaded:[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family)}));
  if(state.fonts!=='loaded')throw Error('Nominal font acquisition failed '+path+' '+JSON.stringify(state));
  results.push({path,nominal:state});
 }
 for(const path of ['prototype/relay/header.html','prototype/composition/index.html','prototype/research/index.html']){
  await page.route('**/prototype/fonts/fonts.css',r=>r.abort());
  await page.goto('http://127.0.0.1:58386/'+path);
  await page.waitForFunction(()=>document.documentElement.dataset.fonts==='error');
  const failed=await page.evaluate(()=>({fonts:document.fonts.size,status:document.querySelector('#status,#run-status')?.textContent,allDisabled:[...document.querySelectorAll('button,select,input,textarea')].every(e=>e.disabled),handlers:[...document.querySelectorAll('button')].filter(e=>e.onclick).length,faces:document.querySelectorAll('.face').length}));
  if(!failed.allDisabled||failed.handlers!==0||failed.faces!==0||!failed.status.includes('Ошибка загрузки шрифтов'))throw Error('False ready '+path+' '+JSON.stringify(failed));
  await page.unroute('**/prototype/fonts/fonts.css');
  await page.reload();
  await page.waitForFunction(()=>document.documentElement.dataset.fonts==='loaded');
  await page.waitForFunction(()=>document.querySelectorAll('.face').length>0);
  const recovered=await page.evaluate(()=>({status:document.querySelector('#status,#run-status')?.textContent,enabled:[...document.querySelectorAll('button')].filter(e=>!e.disabled).length,faces:document.querySelectorAll('.face').length}));
  if(!recovered.enabled||recovered.status.includes('Ошибка'))throw Error('Recovery failed '+path);
  results.push({path,failed,recovered});
 }
 await page.evaluate(results=>window.__spacefoxFontsResult=results,results);
 console.log(JSON.stringify({status:'PASS',results}));
}
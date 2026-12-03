/* SPDX-License-Identifier: MIT. Browser research controls and real export. */
(async()=>{
  'use strict';
  await window.SpaceFoxFonts.require(["600 80px 'Roboto Condensed'", "600 80px 'Barlow Semi Condensed'", "600 80px 'Saira Condensed'", "500 21px 'Noto Sans'"].map(font => [font, 'Россия USA']));
const $=s=>document.querySelector(s),C=SpaceFoxC,R=SpaceFoxCR,M=SpaceFoxCM;
  const query=new URLSearchParams(location.search),sceneFile=query.get('bank')==='additional'?'additional-scenes.json':'scenes.json';
  const [policy,scenes,selection]=await Promise.all(['policy.json',sceneFile,'../marker/final-selection.json'].map(async p=>(await fetch(p,{cache:'no-store'})).json()));
  const controls=[...SpaceFoxM.controls(),...selection.candidates].map(c=>({id:c.control?c.base.id:c.id,control:true,marker:c,reference:c.control?c.base.id:c.id}));let candidates=[],result=null,page=0,sceneIndex=0,native=false;
  async function load(){const file=$('#generation').value,r=await fetch(file+'.json',{cache:'no-store'});candidates=r.ok?await r.json():[];result=null;$('#exportMetrics').disabled=true;$('#run').disabled=false;page=0;paint();$('#status').textContent=file+' · загружено '+candidates.length+' вариантов; результаты этого набора ещё не измерены.';}
  const render=(c,s)=>c.control?SpaceFoxMR.render(c.marker,s):R.render(c,s,selection.candidates[0]);
  function paint(){const size=native?390:195,amount=native?3:8;$('#gallery').style.gridTemplateColumns=`repeat(${native?3:4},${size+14}px)`;$('#gallery').replaceChildren(...candidates.slice(page*amount,page*amount+amount).map(c=>{const card=document.createElement('article');card.className='card';const h=document.createElement('h2');h.textContent=c.id+' · '+(c.control?SpaceFoxMarkerData.names[c.id]||selection.names[selection.candidates.findIndex(k=>k.id===c.id)]:R.layouts[c.layout].name);const preview=document.createElement('div');preview.className='preview';Object.assign(preview.style,{width:size+'px',height:size+'px'});const face=render(c,scenes[sceneIndex]);face.style.transform=`scale(${size/390})`;preview.append(face);card.append(h,preview);return card;}));$('#page').textContent=(page+1)+' / '+Math.max(1,Math.ceil(candidates.length/amount));}
  async function run(){const requested=candidates.slice(),generation=$('#generation').value;document.querySelectorAll('.toolbar button,.toolbar select').forEach(e=>e.disabled=true);const rows=[],baseRows=[];try{const sourceSHA256={};
  const fontBytes=await(await fetch('../fonts/required.js',{cache:'no-store'})).arrayBuffer();
  sourceSHA256['prototype/fonts/required.js']=[...new Uint8Array(await crypto.subtle.digest('SHA-256',fontBytes))].map(value=>value.toString(16).padStart(2,'0')).join('');
  for(const file of ['policy.json','core.js','renderer.js','metrics.js','lab.js','index.html',sceneFile,generation+'.json']){const bytes=await(await fetch(file,{cache:'no-store'})).arrayBuffer();sourceSHA256['prototype/composition/'+file]=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(b=>b.toString(16).padStart(2,'0')).join('');}for(const c of [...controls,...requested])for(const s of scenes){$('#status').textContent=`Измерение ${c.id} · ${s.id} (${rows.length+baseRows.length+1}/${(10+requested.length)*scenes.length})`;const face=render(c,s);$('#bed').replaceChildren(face);const o=await M.measure(face,c,s,policy);if(c.control)baseRows.push(o);else{const baseline=baseRows.find(r=>r.candidate===c.reference&&r.scene===s.id);rows.push({...o,verdict:C.evaluate(o,policy,baseline)});}await new Promise(requestAnimationFrame);}result={schemaVersion:1,sourceSHA256,policy,scenes,candidates:requested,controls:controls.map(c=>({id:c.id,marker:c.marker})),baselineObservations:baseRows,observations:rows,method:'Native390 DOM and live SVG-only map raster; actual browser screenshot review is separate.',completedAt:new Date().toISOString()};$('#status').textContent=`Готово: ${rows.length} наблюдений, ${rows.filter(r=>r.verdict.passed).length} проходят все метрики. Это не оценка красоты или скорости чтения.`;$('#exportMetrics').disabled=false;}catch(e){$('#status').textContent='ОШИБКА: '+e.message;throw e;}finally{$('#bed').replaceChildren();document.querySelectorAll('.toolbar button,.toolbar select').forEach(e=>e.disabled=false);$('#exportMetrics').disabled=!result;}}
  $('#run').onclick=run;$('#generation').onchange=load;$('#scene').onchange=()=>{sceneIndex=+$('#scene').value;paint();};$('#size').onclick=()=>{native=!native;page=0;paint();};$('#previous').onclick=()=>{page=Math.max(0,page-1);paint();};$('#next').onclick=()=>{page=Math.min(Math.ceil(candidates.length/(native?3:8))-1,page+1);paint();};$('#controls').onclick=()=>{candidates=controls;page=0;paint();$('#run').disabled=true;$('#exportMetrics').disabled=true;$('#status').textContent='Десять точных прежних контролей; выберите поколение для измерения новых вариантов.';};
  $('#exportMetrics').onclick=()=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify(result)],{type:'application/json'}));
    try{
      const link=document.createElement('a');
      link.href=url;
      link.download='composition-'+$('#generation').value+'.json';
      link.click();
      // Keep the download URL alive until the browser has consumed the click.
      setTimeout(()=>URL.revokeObjectURL(url),5000);
    }catch(error){
      URL.revokeObjectURL(url);
      throw error;
    }
  };
  $('#scene').replaceChildren(...scenes.map((s,i)=>{const o=document.createElement('option');o.value=i;o.textContent=s.id;return o;}));if(['G1','G2','G3','final'].includes(query.get('generation')))$('#generation').value=query.get('generation');await load();$('#status').textContent='Готово. Выберите поколение; данные условные. 195 px — обзор, 390 px — исходный размер макета.';
})();

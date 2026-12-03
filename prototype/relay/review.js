/* SPDX-License-Identifier: MIT. Exact layout, two map-lightness choices and bounded browser checks. */
(async()=>{
  'use strict';
  await window.SpaceFoxFonts.require(["600 80px 'Barlow Semi Condensed'", "600 80px 'Roboto Condensed'", "500 21px 'Noto Sans'"].map(font => [font, 'Россия USA']));
const $=s=>document.querySelector(s);
const [config,selection,author,additional,policy]=await Promise.all(['variants.json','../marker/final-selection.json','../composition/scenes.json','../composition/additional-scenes.json','../composition/policy.json'].map(async file=>(await fetch(file,{cache:'no-store'})).json()));
const parent=selection.candidates.find(c=>c.id===config.baseId),scenes=[...author,...additional];let sceneIndex=0,native=true,solo=false,selected=config.selected,result=null;
function face(v,s){return SpaceFoxRelay.render(v,s,parent);}
function paint(){document.body.className=native?'native':'compact';const variants=solo?config.variants.filter(v=>v.id===selected):config.variants;$('#gallery').replaceChildren(...variants.map(v=>{const card=document.createElement('article');card.className='card';const h=document.createElement('h2');h.textContent=v.name+(v.id===selected?' · выбран':'');const preview=document.createElement('div');preview.className='preview';preview.append(face(v,scenes[sceneIndex]));card.append(h,preview);return card;}));$('#gallery').querySelectorAll('.face').forEach(SpaceFoxRelay.protectText);$('#status').textContent=(native?'390×390':'222×222')+' · одинаковые данные и компоновка; меняется только оформление карты.';}
function snapshot(face){const f=face.getBoundingClientRect(),rect=e=>{const r=e.getBoundingClientRect();return[r.x-f.x,r.y-f.y,r.width,r.height];};return{labels:[...face.querySelectorAll('.label')].map(e=>{const s=getComputedStyle(e);return{role:e.dataset.role,value:e.textContent,box:rect(e),style:[s.fontFamily,s.fontSize,s.fontWeight,s.lineHeight,s.letterSpacing,s.textAlign,s.color,s.backgroundColor]};}),art:[...face.querySelectorAll('.geography,.rocket-image,.field-row,.badge,.count-group')].map(e=>({role:e.className.baseVal||e.className,box:rect(e)})),sourcePoint:face.querySelector('.geography').dataset.sourcePoint,pin:[face.querySelector('.geography').dataset.pinX,face.querySelector('.geography').dataset.pinY],paths:[...face.querySelectorAll('.geography path,.geography circle,.geography ellipse')].map(e=>[e.tagName,...['d','cx','cy','r','rx','ry','transform'].map(k=>e.getAttribute(k))])};}
$('#scene').replaceChildren(...scenes.map((s,i)=>{const o=document.createElement('option');o.value=i;o.textContent=s.id;return o;}));$('#variant').value=selected;
$('#scene').onchange=()=>{sceneIndex=+$('#scene').value;paint();};$('#variant').onchange=()=>{selected=$('#variant').value;paint();};$('#size').onclick=()=>{native=!native;paint();};$('#view').onclick=()=>{solo=!solo;$('#view').textContent=solo?'Показать сравнение':'Только выбранный';paint();};
$('#measure').onclick=async()=>{document.querySelectorAll('.toolbar button,.toolbar select').forEach(e=>e.disabled=true);$('#download').disabled=true;const rows=[];try{for(const s of scenes){let baseline,baselineSnapshot;for(const v of config.variants){$('#status').textContent='Проверка '+s.id+' · '+v.name;const f=face(v,s);$('#bed').replaceChildren(f);SpaceFoxRelay.protectText(f);const current=snapshot(f),observation=await SpaceFoxCM.measure(f,{id:v.id,control:true},s,policy);if(v.id==='original'){baseline=observation;baselineSnapshot=current;}rows.push({variant:v.id,scene:s.id,layoutIdentical:JSON.stringify(current)===JSON.stringify(baselineSnapshot),snapshot:current,observation,meanLuminanceRatio:s.fixture.point?observation.map.meanLuminance/baseline.map.meanLuminance:null,mapEnergyRatio:s.fixture.point?observation.map.energy/baseline.map.energy:null});await new Promise(requestAnimationFrame);}}const sourceSHA256={};
  const fontBytes=await(await fetch('../fonts/required.js',{cache:'no-store'})).arrayBuffer();
  sourceSHA256['prototype/fonts/required.js']=[...new Uint8Array(await crypto.subtle.digest('SHA-256',fontBytes))].map(value=>value.toString(16).padStart(2,'0')).join('');
  for(const name of ['variants.json','renderer.js','review.js','index.html']){const bytes=await(await fetch(name,{cache:'no-store'})).arrayBuffer();sourceSHA256['prototype/relay/'+name]=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(v=>v.toString(16).padStart(2,'0')).join('');}result={baseId:config.baseId,config,scenes,sourceSHA256,rows,method:'Actual native390 DOM comparison and existing SVG-only map diagnostic; physical brightness/human reading not measured.',observedAt:new Date().toISOString()};$('#status').textContent='Проверено '+rows.length+' состояний. Геометрия и стили текста совпадают: '+rows.filter(r=>r.layoutIdentical).length+'/'+rows.length+'.';}catch(e){result=null;$('#status').textContent='Ошибка: '+e.message;throw e;}finally{$('#bed').replaceChildren();document.querySelectorAll('.toolbar button,.toolbar select').forEach(e=>e.disabled=false);$('#download').disabled=!result;}};
$('#download').onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(result)],{type:'application/json'}));
  try{
    const link=document.createElement('a');
    link.href=url;
    link.download='spacefox-relay-refinement.json';
    link.click();
    // Keep the download URL alive until the browser has consumed the click.
    setTimeout(()=>URL.revokeObjectURL(url),5000);
  }catch(error){
    URL.revokeObjectURL(url);
    throw error;
  }
};
paint();
})();

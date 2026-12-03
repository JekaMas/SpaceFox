/* SPDX-License-Identifier: MIT. Compare two metadata groups using retained clear-map controls. */
(async()=>{
  'use strict';
  await window.SpaceFoxFonts.require(["600 80px 'Barlow Semi Condensed'", "600 80px 'Roboto Condensed'", "500 21px 'Noto Sans'"].map(font => [font, 'Россия USA']));
const $=s=>document.querySelector(s),cacheURL='../../openspec/changes/compose-brighter-geography/evidence/relay-refinement/browser.json';
const [config,paintConfig,selection,author,extra,policy,cache]=await Promise.all(['header-variants.json','variants.json','../marker/final-selection.json','../composition/scenes.json','../composition/additional-scenes.json','../composition/policy.json',cacheURL].map(async p=>(await fetch(p,{cache:'no-store'})).json()));
const parent=selection.candidates.find(c=>c.id===paintConfig.baseId),paint=paintConfig.variants.find(c=>c.id==='clear'),scenes=[...author,...extra];let sceneIndex=0,native=true,solo=false,selected=config.selected,result=null;
const draw=(v,s)=>SpaceFoxRelayHeader.render(v,s,parent,paint),hash=async bytes=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(v=>v.toString(16).padStart(2,'0')).join('');
function snapshot(face){const f=face.getBoundingClientRect(),rect=e=>{const r=e.getBoundingClientRect();return[r.x-f.x,r.y-f.y,r.width,r.height];};return{labels:[...face.querySelectorAll('.label')].map(e=>{const s=getComputedStyle(e);return{role:e.dataset.role,value:e.textContent,box:rect(e),style:[s.fontFamily,s.fontSize,s.fontWeight,s.lineHeight,s.letterSpacing,s.textAlign,s.color,s.backgroundColor]};}),art:[...face.querySelectorAll('.geography,.rocket-image,.field-row,.badge,.count-group')].map(e=>({role:e.className.baseVal||e.className,box:rect(e)})),sourcePoint:face.querySelector('.geography').dataset.sourcePoint,pin:[face.querySelector('.geography').dataset.pinX,face.querySelector('.geography').dataset.pinY],paths:[...face.querySelectorAll('.geography path,.geography circle,.geography ellipse')].map(e=>[e.tagName,...['d','cx','cy','r','rx','ry','transform'].map(k=>e.getAttribute(k))])};}
function paintGallery(){document.body.className=native?'native':'compact';$('#gallery').replaceChildren(...(solo?config.variants.filter(v=>v.id===selected):config.variants).map(v=>{const c=document.createElement('article');c.className='card';const h=document.createElement('h2');h.textContent=v.name+(v.id===selected?' · рекомендованный':'');const p=document.createElement('div');p.className='preview';p.append(draw(v,scenes[sceneIndex]));c.append(h,p);return c;}));$('#gallery').querySelectorAll('.face').forEach(SpaceFoxRelayHeader.finish);$('#status').textContent=(native?'390×390':'222×222')+' · время, карта и нижние поля сохраняют положение; сравнивается верхний блок.';}
const sceneLabel=(s,i)=>i===2||i===3?'Длинные подписи · '+s.language.toUpperCase():s.fixture.site.displayLabel+' · '+s.language.toUpperCase();
$('#scene').replaceChildren(...scenes.map((s,i)=>{const o=document.createElement('option');o.value=i;o.textContent=sceneLabel(s,i);return o;}));$('#variant').value=selected;
$('#scene').onchange=()=>{sceneIndex=+$('#scene').value;paintGallery();};$('#variant').onchange=()=>{selected=$('#variant').value;paintGallery();};$('#size').onclick=()=>{native=!native;paintGallery();};$('#view').onclick=()=>{solo=!solo;$('#view').textContent=solo?'Показать сравнение':'Только выбранный';paintGallery();};
$('#measure').onclick=async()=>{document.querySelectorAll('.toolbar button,.toolbar select').forEach(e=>e.disabled=true);result=null;const rows=[];try{
  if(JSON.stringify(cache.scenes)!==JSON.stringify(scenes))throw Error('Сцены сохранённого контроля изменились');
  const sourceQualifications=[];
  for(const[path,expected]of Object.entries(cache.sourceSHA256)){
    const actual=await hash(await(await fetch('../../'+path,{cache:'no-store'})).arrayBuffer());
    if(actual===expected)continue;
    const compatibility=await(await fetch('control-source-compatibility.json',{cache:'no-store'})).json();
    const reviewed=compatibility.sources[path];
    if(!reviewed||reviewed.originalSHA256!==expected||reviewed.currentSHA256!==actual)throw Error('Исходник контроля изменился: '+path);
    const retained=await hash(await(await fetch('../../'+reviewed.originalSource,{cache:'no-store'})).arrayBuffer());
    if(retained!==expected)throw Error('Исторический исходник контроля изменился: '+path);
    sourceQualifications.push({path,originalSHA256:expected,currentSHA256:actual,scope:reviewed.scope});
  }
  for(const s of scenes){const baseline=cache.rows.find(r=>r.variant==='clear'&&r.scene===s.id);for(const v of config.variants.filter(v=>v.id!=='baseline')){$('#status').textContent='Проверка '+s.id+' · '+v.name;const f=draw(v,s);$('#bed').replaceChildren(f);SpaceFoxRelayHeader.finish(f);const actual=snapshot(f),old=baseline.snapshot,byRole=Object.fromEntries(old.labels.map(l=>[l.role,l])),typographyEqual=actual.labels.every(l=>JSON.stringify(l.style)===JSON.stringify(byRole[l.role].style)),unchangedLabels=actual.labels.filter(l=>!['rocket','operator','purpose'].includes(l.role)).every(l=>JSON.stringify(l)===JSON.stringify(byRole[l.role])),artEqual=JSON.stringify(actual.art)===JSON.stringify(old.art),geographyEqual=JSON.stringify([actual.sourcePoint,actual.pin,actual.paths])===JSON.stringify([old.sourcePoint,old.pin,old.paths]);const observation=await SpaceFoxCM.measure(f,{id:v.id,control:true},s,policy);rows.push({variant:v.id,scene:s.id,typographyEqual,unchangedLabels,artEqual,geographyEqual,inline:f.querySelector('.relay-header-row').dataset.inline,snapshot:actual,observation,mapEnergyRatio:s.fixture.point?observation.map.energy/baseline.observation.map.energy:null});await new Promise(requestAnimationFrame);}}
  const sourceSHA256={};
  const fontBytes=await(await fetch('../fonts/required.js',{cache:'no-store'})).arrayBuffer();
  sourceSHA256['prototype/fonts/required.js']=[...new Uint8Array(await crypto.subtle.digest('SHA-256',fontBytes))].map(value=>value.toString(16).padStart(2,'0')).join('');
  for(const file of ['header-variants.json','header-renderer.js','header-review.js','header.html'])sourceSHA256['prototype/relay/'+file]=await hash(await(await fetch(file,{cache:'no-store'})).arrayBuffer());
  result={baseId:paintConfig.baseId,paintId:'clear',config,scenes,sourceSHA256,retainedControls:{url:cacheURL,sha256:await hash(await(await fetch(cacheURL,{cache:'no-store'})).arrayBuffer()),sceneCount:14,sourceQualifications,method:'Historical clear-map observations reused after scene and original-source verification, with separately qualified current download-resource changes. No new control measurement is claimed.'},rows,observedAt:new Date().toISOString(),scope:'Actual browser DOM/SVG evidence; own visual review, no human/native acceptance.'};$('#status').textContent='Готово: '+rows.length+' новых наблюдений; 14 исходных контролей сохранены без повтора.';
}catch(e){$('#status').textContent='Ошибка: '+e.message;throw e;}finally{$('#bed').replaceChildren();document.querySelectorAll('.toolbar button,.toolbar select').forEach(e=>e.disabled=false);$('#download').disabled=!result;}};
$('#download').onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(result)],{type:'application/json'}));
  try{
    const link=document.createElement('a');
    link.href=url;
    link.download='spacefox-relay-header.json';
    link.click();
    // Keep the download URL alive until the browser has consumed the click.
    setTimeout(()=>URL.revokeObjectURL(url),5000);
  }catch(error){
    URL.revokeObjectURL(url);
    throw error;
  }
};
paintGallery();
})();

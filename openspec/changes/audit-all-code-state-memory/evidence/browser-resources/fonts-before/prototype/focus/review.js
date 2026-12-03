/* SPDX-License-Identifier: MIT. Actual browser diagnostics; no native or human acceptance claims. */
(async()=>{'use strict';const $=s=>document.querySelector(s),load=async p=>(await fetch(p,{cache:'no-store'})).json();
const [config,paints,selection,author,extra,oldPolicy]=await Promise.all(['variants.json','../relay/variants.json','../marker/final-selection.json','../composition/scenes.json','../composition/additional-scenes.json','../composition/policy.json'].map(load));
const parent=selection.candidates.find(c=>c.id===paints.baseId),paint=paints.variants.find(p=>p.id==='clear'),scenes=[...author,...extra],policy={...oldPolicy,fontMin:{...oldPolicy.fontMin,field:28}},roles={source:'Исходное',steps:'Шаги',energy:'Body Battery',heart:'Пульс',stress:'Стресс',calories:'Калории',battery:'Заряд'};let index=0,native=true,solo=false,selected=config.selected,result;
const configure=(source,chosen=['source','source','source','source'])=>{const s=structuredClone(source);s.deviceBattery=source.fields.find(f=>f.role==='battery')?.value??null;s.fields=chosen.map((r,i)=>r==='source'?structuredClone(source.fields[i]):structuredClone(source.fields.find(f=>f.role===r)||{role:r,value:null,displayLabel:'—'}));return s;};
function draw(v,s,bg){return SpaceFoxFocus.render(v,s,parent,paint,bg);}
function gallery(){document.body.className=native?'native':'compact';const chosen=[...$('#slots').querySelectorAll('select')].map(e=>e.value),s=configure(scenes[index],chosen);$('#gallery').replaceChildren(...config.variants.filter(v=>!solo||v.id===selected).map(v=>{const a=document.createElement('article');a.className='card';a.innerHTML='<h2>'+v.name+'</h2>';const p=document.createElement('div');p.className='preview';p.append(draw(v,s,config.backgrounds[$('#background').value]));a.append(p);return a;}));$('#gallery').querySelectorAll('.face').forEach(SpaceFoxFocus.finish);$('#status').textContent=(native?'390×390':'222×222')+' · четыре независимых поля, без уменьшения длинных значений.';}
for(let i=0;i<4;i++){const l=document.createElement('label');l.textContent='Поле '+(i+1)+' ';const select=document.createElement('select');select.id='slot'+i;select.setAttribute('aria-label','Поле '+(i+1));for(const [value,label]of Object.entries(roles)){const o=document.createElement('option');o.value=value;o.textContent=label;select.append(o);}select.onchange=gallery;l.append(select);$('#slots').append(l);}
$('#scene').replaceChildren(...scenes.map((s,i)=>{const o=document.createElement('option');o.value=i;o.textContent=(i===2||i===3?'Длинные подписи':s.fixture.site.displayLabel)+' · '+s.language.toUpperCase();return o;}));
$('#variant').replaceChildren(...config.variants.map(v=>{const o=document.createElement('option');o.value=v.id;o.textContent=v.name;return o;}));$('#variant').value=selected;
$('#scene').onchange=()=>{index=+$('#scene').value;gallery();};$('#variant').onchange=()=>{selected=$('#variant').value;gallery();};$('#background').onchange=gallery;$('#size').onclick=()=>{native=!native;gallery();};$('#view').onclick=()=>{solo=!solo;$('#view').textContent=solo?'Показать сравнение':'Только выбранный';gallery();};
const rect=(e,face)=>{const r=e.getBoundingClientRect(),b=face.getBoundingClientRect(),k=390/b.width;return{x:(r.x-b.x)*k,y:(r.y-b.y)*k,w:r.width*k,h:r.height*k};},overlap=(a,b,g=4)=>a.x<b.x+b.w+g&&b.x<a.x+a.w+g&&a.y<b.y+b.h+g&&b.y<a.y+a.h+g,inside=b=>[[b.x,b.y],[b.x+b.w,b.y],[b.x,b.y+b.h],[b.x+b.w,b.y+b.h]].every(([x,y])=>Math.hypot(x-195,y-195)<=191),hash=async bytes=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(v=>v.toString(16).padStart(2,'0')).join('');
async function observe(v,s,bg,kind){const f=draw(v,s,bg);$('#bed').replaceChildren(f);SpaceFoxFocus.finish(f);const o=await SpaceFoxCM.measure(f,{id:v.id,control:true},s,policy),battery=f.querySelector('.device-battery'),b=rect(battery,f),geo=f.querySelector('.geography'),marker=geo.querySelector('[data-marker-root]'),time=o.boxes.filter(b=>b.role==='time'),count=o.boxes.filter(b=>b.role==='countdown'),fields=o.boxes.filter(b=>/^field[0-3]$/.test(b.role)),errors=[];
 if(!inside(b))errors.push('battery:circle');if(o.boxes.some(q=>overlap(b,q)))errors.push('battery:overlap');
 const clockBottom=Math.max(...time.map(b=>b.y+b.h)),countTop=Math.min(...count.map(b=>b.y)),countBottom=Math.max(...count.map(b=>b.y+b.h)),fieldsTop=Math.min(...fields.map(b=>b.y));if(countTop-clockBottom<4||fieldsTop-countBottom<4)errors.push('time-count-fields:order');
 const projected=s.fixture.point?[Number(geo.dataset.projectedX),Number(geo.dataset.projectedY)]:null,transform=marker?.transform.baseVal.consolidate()?.matrix,actual=transform?[transform.e+parseFloat(geo.style.left),transform.f+parseFloat(geo.style.top)]:null;
 const status={rescheduled:Boolean(f.querySelector('[data-role=rescheduled]')),stale:Boolean(f.querySelector('[data-role=stale]'))};
 const row={variant:v.id,scene:s.id,kind,background:bg,fixture:s,observation:o,extraErrors:errors,battery:{value:s.deviceBattery,display:battery.textContent,box:b},fields:[...f.querySelectorAll('.field')].map((e,i)=>({slot:i,role:e.querySelector('svg').dataset.configuredRole,value:e.querySelector('.label').textContent})),timeGrouping:{clockBottom,countTop,countBottom,fieldsTop},geography:{source:s.fixture.point,projected,actual,markerCount:f.querySelectorAll('[data-marker-root]').length,markerUnfaded:!marker||!marker.closest('[mask]'),visible:geo.dataset.pinVisible==='true'},status};await new Promise(requestAnimationFrame);return row;}
$('#measure').onclick=async()=>{document.querySelectorAll('button,select').forEach(e=>e.disabled=true);const rows=[];result=null;try{for(const [name,bg]of Object.entries(config.backgrounds))for(const source of scenes)for(const v of config.variants){$('#status').textContent='Проверка '+name+' · '+source.id+' · '+v.name;rows.push(await observe(v,configure(source),bg,'source'));}
 // Exercise actual configuration paths, including an unsupported-by-fixture value.
 for(const role of ['stress','calories','heart','steps'])for(const v of config.variants)rows.push(await observe(v,configure(scenes[0],['source','source','source',role]),config.backgrounds.black,'configured-'+role));
 const sourceSHA256={},paths=[...new Set([...document.scripts].map(e=>e.getAttribute('src')).filter(Boolean).concat(['index.html','style.css','variants.json','../relay/variants.json','../marker/final-selection.json','../composition/scenes.json','../composition/additional-scenes.json','../composition/policy.json','../features/style.css','../qualification/style.css','../fonts/fonts.css']))];
 for(const p of paths){const path=new URL(p,location.href).pathname.slice(1);sourceSHA256[path]=await hash(await(await fetch(p,{cache:'no-store'})).arrayBuffer());}
 result={config,policy,sourceScenes:scenes,sourceSHA256,rows,observedAt:new Date().toISOString(),scope:'Actual browser DOM/SVG measurements. Existing metric v3 uses navy reference backdrop for transparent raster diagnostics; black-background contrast is conservatively modeled with this brighter navy reference. Feathered map masks protect text. Not human/native/power evidence.'};$('#status').textContent='Готово: '+rows.length+' наблюдений. Ошибки сохранены в экспорте.';
}catch(e){$('#status').textContent='Ошибка: '+e.message;throw e;}finally{$('#bed').replaceChildren();document.querySelectorAll('button,select').forEach(e=>e.disabled=false);$('#download').disabled=!result;}};
$('#download').onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(result)],{type:'application/json'}));
  try{
    const link=document.createElement('a');
    link.href=url;
    link.download='spacefox-focus.json';
    link.click();
    // Keep the download URL alive until the browser has consumed the click.
    setTimeout(()=>URL.revokeObjectURL(url),5000);
  }catch(error){
    URL.revokeObjectURL(url);
    throw error;
  }
};
await Promise.all(["600 80px 'Barlow Condensed'","600 80px 'Roboto Condensed'","500 21px 'Noto Sans'"].map(f=>document.fonts.load(f,'Россия USA')));await document.fonts.ready;gallery();
})();

/* SPDX-License-Identifier: MIT. UI-triggered measurements; synthetic fixtures only. */
(async function(){
  'use strict';
  await window.SpaceFoxFonts.require([["600 80px 'Roboto Condensed'"], ["500 21px 'Noto Sans'", 'Россия USA']]);


  const Q=window.SpaceFoxQ,R=window.SpaceFoxQR,$=s=>document.querySelector(s),bed=$('#bed');
  const labels=(full)=>({full,displayLabel:full});
  const examples=[
    ['Falcon 9','SpaceX','Navigation satellites','USA · Cape Canaveral',[-80.6,28.6],'falcon'],
    ['Electron','Rocket Lab','Earth observation','NZ · Māhia',[177.86,-39.26],'electron'],
    ['Ariane 64','Arianespace','Deep-space science','France · Kourou',[-52.77,5.24],'ariane'],
    ['Vulcan Centaur','United Launch Alliance','Orbital spacecraft delivery','USA · Vandenberg',[-120.6,34.7],'generic'],
    ['New Glenn','Blue Origin','Space telescope demonstrator','USA · Cape Canaveral',[-80.6,28.6],'generic'],
    ['Союз-2.1б','Космический оператор','Исследование дальнего космоса','Россия · Восточный',[128.3,51.9],'generic'],
    ['Long March 5B','Synthetic orbital research team','Wideband communications payload','China · Synthetic point',[110.9,19.6],'generic'],
    ['—','—','—','—',null,'generic']
  ];
  const training=examples.flatMap((a,i)=>['ru','en'].map(language=>({id:`author-${i+1}-${language}`,language,status:['both','scheduled','stale','changed','tbd'][i%5],clock:i%2?'23:58':'08:08',flags:{rescheduled:i%2===0,stale:i%3===0,timeKnown:i%5!==4},fixture:{rocket:labels(a[0]),operator:labels(a[1]),purpose:labels(a[2]),site:labels(a[3]),point:a[4],model:a[5]},countdown:{seconds:i%5===4?null:172840,displayLabel:i%5===4?(language==='ru'?'Время уточняется':'Time pending'):i%3===0?(language==='ru'?'T−12д 23ч':'T−12d 23h'):(language==='ru'?'T−2ч 34м':'T−2h 34m')},fields:[{role:'steps',value:99999,displayLabel:'99 999'},{role:i%2?'stress':'energy',value:100,displayLabel:'100'},{role:i%3?'heart':'calories',value:199,displayLabel:'199'},{role:'battery',value:i===7?null:100,displayLabel:i===7?'—':'100%'}]})));
  let campaign={schemaVersion:1,protocol:'semantic-round2-v1',synthetic:true,training,objective:'48/24/12; complete labels; 4px gaps; contrast; frozen independent24; three structural proposals',generations:[],finalIds:[],holdouts:[]};let visible=[],sceneIndex=0,busy=false;
  const output=()=>{$('#export').value=JSON.stringify(campaign);};
  function paint(cs){visible=cs;const gallery=$('#gallery');gallery.replaceChildren();const s=(campaign.reviewScenes||training)[sceneIndex]||training[0];for(const [i,c] of cs.entries()){const card=document.createElement('article');card.className='card';const title=document.createElement('h2');title.textContent=document.body.classList.contains('blind')?['A','B','C'][i]||String(i+1):`${c.id} · ${c.family}`;const preview=document.createElement('div');preview.className='preview';preview.append(R.render(c,s));const aod=R.aod(c,s);card.append(title,preview);const result=campaign.generations.flatMap(g=>g.results).find(r=>r.id===c.id),p=document.createElement('p');p.textContent=`${result?result.failedScenes+'/'+result.trials+' сцен с ошибками':'Контрольная сцена'} · AOD ${(JSON.parse(aod.dataset.pixels).ratio*100).toFixed(2)}% · ${s.fixture.rocket.displayLabel}`;card.append(p,aod);gallery.append(card);}}
  async function run(cs,scenes){
    if(busy)throw Error('measurement already running');
    busy=true;
    const results=[],records=[];
    try{
      for(const c of cs){
        const trials=[];
        for(const s of scenes){
          const face=R.render(c,s);bed.replaceChildren(face);
          const observation=R.measure(face,c,s),result=Q.evaluate(observation,s);
          trials.push(result);records.push({candidate:c.id,...result,observation});
        }
        results.push(Q.summarize(c.id,trials));
        $('#status').textContent=`Измерено ${results.length}/${cs.length} · ${scenes.length} сцен на вариант`;
        await new Promise(resolve=>setTimeout(resolve,0));
      }
      return {results,records};
    }catch(error){
      campaign.interrupted ||= [];
      campaign.interrupted.push({error:String(error.stack),candidates:cs,scenes,completedResults:results,records});
      $('#status').textContent='Измерение остановлено: '+error.message;
      output();
      throw error;
    }finally{busy=false;bed.replaceChildren();}
  }
  async function generation(){
    if(busy)return;
    const n=campaign.generations.length+1;if(n>3)return;
    $('#start').disabled=$('#next').disabled=true;
    try{
      const prev=campaign.generations.at(-1),cs=n===1?Q.initial():Q.evolve(prev.candidates,prev.results,n);
      Q.validateCatalog(cs,campaign.generations.flatMap(g=>g.candidates));
      const measured=await run(cs,training);
      campaign.generations.push({generation:n,candidates:cs,...measured});output();paint(cs);
      $('#status').textContent=`Поколение ${n}: ${cs.length} вариантов, ${measured.results.filter(r=>r.failures===0).length} прошли все авторские сцены.`;
    }finally{
      const completed=campaign.generations.length;
      $('#start').disabled=completed>0;
      $('#next').disabled=completed===0||completed>=3;
      $('#final').disabled=completed!==3;
    }
  }
  function finals(){const all=campaign.generations.flatMap(g=>g.candidates);if(!campaign.finalIds.length){const g=campaign.generations.at(-1);campaign.finalIds=['control','atlas','earthrise'].map(f=>g.candidates.filter(c=>c.family===f).sort((a,b)=>g.results.find(r=>r.id===a.id).failures-g.results.find(r=>r.id===b.id).failures||g.results.find(r=>r.id===b.id).geoArea-g.results.find(r=>r.id===a.id).geoArea)[0]?.id).filter(Boolean);}output();paint(campaign.finalIds.map(id=>all.find(c=>c.id===id)));}
  $('#start').onclick=generation;$('#next').onclick=generation;$('#final').onclick=finals;
  $('#load').onclick=async()=>{if(busy)return;busy=true;try{const response=await fetch('../../openspec/changes/independently-qualify-layouts/evidence/campaign-with-holdout.json');if(!response.ok)throw Error('No saved campaign');campaign=await response.json();$('#next').disabled=campaign.generations.length>=3;$('#final').disabled=false;$('#status').textContent='Открыты сохранённые результаты';if(campaign.reviewScenes)setScenes(campaign.reviewScenes);finals();}catch(e){$('#status').textContent=e.message;}finally{busy=false;}};
  $('#repair').onclick=()=>{try{if(campaign.pendingRepair||campaign.generations.length!==3)throw Error('Разрешён один ремонтный цикл');campaign.pendingRepair=Q.repair(campaign.generations,campaign.holdouts[0]);output();paint(campaign.pendingRepair);$('#status').textContent='Шесть ремонтных вариантов подготовлены; сначала зафиксировать исходники и параметры.';}catch(e){$('#status').textContent=e.message;}};
  $('#repairRun').onclick=async()=>{try{if(!campaign.pendingRepair||campaign.generations.length!==3)throw Error('Сначала подготовить ремонт');const cs=campaign.pendingRepair,scenes=[...training,...campaign.holdouts[0].scenes],measured=await run(cs,scenes);Q.validateCatalog(cs,campaign.generations.flatMap(g=>g.candidates));campaign.generations.push({generation:4,repair:true,candidates:cs,scenes,...measured});campaign.finalIds=['control','atlas','earthrise'].map(f=>cs.filter(c=>c.family===f).sort((a,b)=>measured.results.find(r=>r.id===a.id).failures-measured.results.find(r=>r.id===b.id).failures||measured.results.find(r=>r.id===b.id).geoArea-measured.results.find(r=>r.id===a.id).geoArea)[0].id);const holdScenes=campaign.holdouts[0].scenes,ids=new Set(holdScenes.map(s=>s.id)),records=measured.records.filter(r=>ids.has(r.scene));campaign.holdouts.push({attempt:2,kind:'post-repair regression; inputs already seen',scenes:holdScenes,records,results:cs.map(c=>Q.summarize(c.id,records.filter(r=>r.candidate===c.id))),qualification:cs.map(c=>({id:c.id,...Q.qualifyTrials(c.id,holdScenes,records.filter(r=>r.candidate===c.id))}))});delete campaign.pendingRepair;output();finals();$('#status').textContent=`Ремонт: ${measured.results.filter(r=>!r.failures).length}/6 прошли 40 регрессионных сцен; первый провал сохранён.`;}catch(e){$('#status').textContent=e.message;}};
  $('#holdout').onclick=async()=>{try{const payload=JSON.parse($('#inputs').value);if(!Array.isArray(payload.scenes)||!payload.scenes.length||!campaign.finalIds.length)throw Error('Нужны сцены и замороженные финалисты');const all=campaign.generations.flatMap(g=>g.candidates),cs=campaign.finalIds.map(id=>all.find(c=>c.id===id)),measured=await run(cs,payload.scenes);campaign.holdouts.push({attempt:campaign.holdouts.length+1,scenes:payload.scenes,...measured,qualification:cs.map(c=>({id:c.id,...Q.qualifyTrials(c.id,payload.scenes,measured.records.filter(r=>r.candidate===c.id))}))});campaign.reviewScenes=payload.scenes;setScenes(payload.scenes);output();paint(cs);$('#status').textContent=`Контроль: ${measured.results.map(r=>r.id+' '+r.failedScenes+'/'+r.trials).join(' · ')}`;}catch(e){$('#status').textContent=e.message;}};
  const prepareFirstRepair=$('#repair').onclick,measureFirstRepair=$('#repairRun').onclick;
  $('#repair').onclick=()=>{if(campaign.generations.length!==4)return prepareFirstRepair();try{campaign.pendingLimb=Q.limbRepair(campaign.generations);output();paint(campaign.pendingLimb);$('#status').textContent='Последние два места ремонтного поколения: дуга Земли и две пары полей. Зафиксировать перед замером.';}catch(e){$('#status').textContent=e.message;}};
  $('#repairRun').onclick=async()=>{if(!campaign.pendingLimb)return measureFirstRepair();const cs=campaign.pendingLimb,g=campaign.generations[3],scenes=g.scenes,measured=await run(cs,scenes);Q.validateCatalog([...g.candidates,...cs],campaign.generations.slice(0,3).flatMap(g=>g.candidates));g.candidates.push(...cs);g.results.push(...measured.results);g.records.push(...measured.records);g.visualFollowup=true;const best=cs.slice().sort((a,b)=>measured.results.find(r=>r.id===a.id).failures-measured.results.find(r=>r.id===b.id).failures||measured.results.find(r=>r.id===b.id).geoArea-measured.results.find(r=>r.id===a.id).geoArea)[0];campaign.finalIds[2]=best.id;const previous=campaign.holdouts.at(-1),ids=new Set(previous.scenes.map(s=>s.id)),records=[...previous.records,...measured.records.filter(r=>ids.has(r.scene))];campaign.holdouts.push({attempt:3,kind:'last two slots in the same capped repair generation; regression',scenes:previous.scenes,records,results:g.candidates.map(c=>Q.summarize(c.id,records.filter(r=>r.candidate===c.id))),qualification:g.candidates.map(c=>({id:c.id,...Q.qualifyTrials(c.id,previous.scenes,records.filter(r=>r.candidate===c.id))}))});delete campaign.pendingLimb;output();finals();$('#status').textContent=`Ремонтный лимит исчерпан: ${g.candidates.length}/8 вариантов; ${measured.results.filter(r=>!r.failures).length}/2 новых прошли 40 сцен.`;};
  $('#blind').onclick=()=>{document.body.classList.toggle('blind');paint(visible);};
  $('#animate').onclick=()=>{for(const el of document.querySelectorAll('.face')){el.classList.remove('launch-demo');void el.offsetWidth;el.classList.add('launch-demo');}$('#status').textContent='Иллюстративная анимация, не сообщение о реальном старте';};
  function setScenes(scenes){$('#scene').replaceChildren(...scenes.map((s,i)=>{const o=document.createElement('option');o.value=i;o.textContent=`${i+1} · ${s.language} · ${s.fixture.rocket.displayLabel} · ${s.status}`;return o;}));sceneIndex=0;}
  $('#scene').onchange=()=>{sceneIndex=Number($('#scene').value);paint(visible);};
  setScenes(training);$('#status').textContent='Готово. Авторские сцены заморожены в исходном коде; независимый контроль ещё не открыт.';paint(Q.initial().filter((c,i)=>i%8===0));output();
})();

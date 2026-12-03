async (page) => {
  const observations=[];
  for(const [kind,label] of [['rocket-models','Проверить размеры'],['wide-map','Проверить варианты']]) {
    const url='http://127.0.0.1:58387/prototype/'+kind+'/index.html';
    const ready=async()=>await page.waitForFunction(()=>typeof document.querySelector('#measure')?.onclick==='function'&&document.documentElement.dataset.fonts==='loaded');
    const install=async()=>await page.evaluate(()=>{
      window.__currentAudit={calls:0,completed:0};
      const original=window.SpaceFoxCM.measure;
      window.SpaceFoxCM.measure=async(...args)=>{
        window.__currentAudit.calls++;
        const row=await original(...args);
        window.__currentAudit.completed++;
        window.__currentAudit.scene=row.scene;
        throw Error('Bounded current measurement completed');
      };
    });
    await page.goto(url);await ready();await install();
    await page.getByRole('button',{name:label,exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('Bounded current measurement completed'));
    observations.push(await page.evaluate(kind=>({kind,stage:'current-measurement',...window.__currentAudit,status:document.querySelector('#status').textContent,downloadDisabled:document.querySelector('#download').disabled,bedChildren:document.querySelector('#bed').children.length}),kind));
    await page.route('**/browser-resources/historical-layout-data.js.txt',route=>route.fulfill({status:200,body:'changed historical witness'}));
    await page.reload();await ready();await install();
    await page.getByRole('button',{name:label,exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('Historical source changed'));
    observations.push(await page.evaluate(kind=>({kind,stage:'historical-witness-refusal',...window.__currentAudit,status:document.querySelector('#status').textContent,downloadDisabled:document.querySelector('#download').disabled}),kind));
    await page.unroute('**/browser-resources/historical-layout-data.js.txt');
    await page.reload();await ready();await install();
    await page.getByRole('button',{name:label,exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('Bounded current measurement completed'));
    observations.push(await page.evaluate(kind=>({kind,stage:'recovered-current-measurement',...window.__currentAudit,status:document.querySelector('#status').textContent,downloadDisabled:document.querySelector('#download').disabled}),kind));
  }
  for(const row of observations) {
    const expected=row.stage==='historical-witness-refusal'?0:1;
    if(row.calls!==expected||row.completed!==expected||!row.downloadDisabled)throw Error('Incorrect actual button boundary '+JSON.stringify(row));
  }
  console.log(JSON.stringify({scope:'Actual Chromium normal-page/button source admission, one actual current CM raster/measurement per positive phase, intentional completion exception prevents full generation and ready/export claims. Original-witness mutation refused before measure, reload recovery.',observations}));
}

"""SPDX-License-Identifier: MIT. Exercise current export callbacks and raster ownership."""
import json
import hashlib
import subprocess
import unittest

from tools.composition_audit import ROOT


def run_node(script):
    result = subprocess.run(
        ['node', '-e', script], cwd=ROOT, text=True, capture_output=True, check=True,
    )
    return json.loads(result.stdout)


class BrowserResourceTest(unittest.TestCase):
    def test_raster_resource_changes_preserve_the_measurement_arithmetic(self):
        retained = ROOT / 'openspec/changes/audit-all-code-state-memory/evidence/browser-resources/before/prototype/composition/metrics.js'
        original = retained.read_text()
        expected = original.replace(
            'const memo=new Map();',
            '// Each live face owns only its latest raster. Detached faces can be collected.\n  const memo=new WeakMap();',
        ).replace(
            'if(memo.has(text))return memo.get(text);',
            'const cached=memo.get(face);if(cached?.text===text)return cached.bytes;',
        ).replace('memo.set(text,bytes);', 'memo.set(face,{text,bytes});').replace(
            "const url=URL.createObjectURL(new Blob([text],{type:'image/svg+xml'})),im=new Image();try{await",
            "const url=URL.createObjectURL(new Blob([text],{type:'image/svg+xml'}));try{const im=new Image();await",
        )
        self.assertEqual((ROOT / 'prototype/composition/metrics.js').read_text(), expected)

    def test_export_callbacks_release_every_owned_url(self):
        result = run_node(r"""
const fs = require('fs'), vm = require('vm');
const handlers = [
  ['prototype/relay/header-review.js', '#download'],
  ['prototype/relay/review.js', '#download'],
  ['prototype/countdown-status/status-review.js', '#download'],
  ['prototype/focus/review.js', '#download'],
  ['prototype/rocket-models/review.js', '#download'],
  ['prototype/wide-map/review.js', '#download'],
  ['prototype/marker/compare.js', '#exportCompare'],
  ['prototype/marker/lab.js', '#export'],
  ['prototype/composition/recheck.js', '#exportControlAudit'],
  ['prototype/composition/lab.js', '#exportMetrics'],
  ['prototype/features/lab.js', '#exportButton'],
];
function callback(path, selector, context) {
  const source = fs.readFileSync(path, 'utf8');
  const start = source.indexOf(`$('${selector}').onclick=`);
  if (start < 0) throw Error('Missing callback ' + path);
  const tail = source.slice(start + `$('${selector}').onclick=`.length);
  // Compile successive statement boundaries to retain the complete real callback.
  for (let end = tail.indexOf(';'); end >= 0; end = tail.indexOf(';', end + 1)) {
    let script;
    try { script = new vm.Script('(' + tail.slice(0, end) + ')'); }
    catch { continue; }
    return script.runInNewContext(context);
  }
  throw Error('Unclosed callback ' + path);
}
(async () => {
  const results = [];
  for (const [path, selector] of handlers) {
    for (const failure of [null, 'createElement', 'href', 'download', 'click', 'timer']) {
      const live = new Set(), revoked = [], timers = [], clicked = [];
      let next = 0;
      const fail = where => { if (failure === where) throw Error(where); };
      const context = {
        result: {kind: 'result'}, stats: {kind: 'stats'},
        campaign: {kind: 'campaign'}, output: {kind: 'output'},
        $: () => ({value: 'G3'}), guard: fn => fn,
        Blob: class { stream() { return {pipeThrough() { return {}; }}; } },
        CompressionStream: class {}, Response: class { async blob() { return {}; } },
        URL: {
          createObjectURL() { const url = 'blob:' + (++next); live.add(url); return url; },
          revokeObjectURL(url) {
            if (!live.delete(url)) throw Error('Invalid/double release ' + url);
            revoked.push(url);
          },
        },
        setTimeout(fn, delay) {
          fail('timer');
          if (!(delay > 0)) throw Error('Download revoked before delivery');
          timers.push(fn);
        },
        document: {createElement() {
          fail('createElement');
          let href;
          return {
            set href(value) { fail('href'); href = value; }, get href() { return href; },
            set download(value) { fail('download'); },
            click() { fail('click'); if (!live.has(href)) throw Error('Early release'); clicked.push(href); },
          };
        }},
      };
      const handler = callback(path, selector, context);
      let errors = 0;
      for (let i = 0; i < 25; i++) {
        try { await handler(); } catch { errors++; }
      }
      const pending = live.size;
      for (const timer of timers) timer();
      results.push({path, failure, live: live.size, pending, created: next,
        revoked: revoked.length, clicked: clicked.length, errors});
    }
  }
  process.stdout.write(JSON.stringify(results));
})();
""")
        self.assertEqual(len(result), 66)
        for case in result:
            with self.subTest(path=case['path'], failure=case['failure']):
                self.assertEqual(case['live'], 0)
                self.assertEqual(case['created'], case['revoked'])
                self.assertEqual(case['errors'], 25 if case['failure'] else 0)
                if case['failure'] is None:
                    self.assertEqual(case['pending'], 25)
                    self.assertEqual(case['clicked'], 25)

    def test_raster_cache_follows_face_lifetime_and_replaces_its_last_image(self):
        result = run_node(r"""
const fs = require('fs'), vm = require('vm');
const stores = [], urls = new Set();
let reads = 0, currentVersion = '', imageFailure = false, drawFailure = false, imageConstructionFailure = false;
class TrackedWeakMap extends WeakMap {
  constructor() { super(); stores.push(this); }
  set(key, value) { this.lastKey = key; this.lastValue = value; return super.set(key, value); }
}
function element() {
  return {style: {}, setAttribute() {}, append() {}, remove() {},
    querySelectorAll() { return []; }, cloneNode() { return element(); }};
}
function face() {
  const source = element(), geo = element();
  source.querySelector = () => ({});
  geo.querySelector = selector => selector === 'svg' ? source : null;
  geo.getBoundingClientRect = () => ({x: 0, y: 0, width: 390, height: 390});
  return {dataset: {}, querySelectorAll() { return []; },
    querySelector: () => geo,
    getBoundingClientRect: () => ({x: 0, y: 0, width: 390, height: 390})};
}
const context = {window: {}, WeakMap: TrackedWeakMap, Blob,
  getComputedStyle: () => new Proxy({}, {get: () => ''}),
  XMLSerializer: class { serializeToString() { return currentVersion; } },
  URL: {createObjectURL() { const url = 'blob:' + (reads + urls.size); urls.add(url); return url; },
    revokeObjectURL(url) { if (!urls.delete(url)) throw Error('Double release'); }},
  Image: class {
    constructor() { if (imageConstructionFailure) throw Error('Image construction'); }
    set src(value) { queueMicrotask(() => imageFailure ? this.onerror() : this.onload()); }
  },
  document: {createElementNS: element, createElement() { return {getContext() { return {
    drawImage() { if (drawFailure) throw Error('draw'); },
    getImageData() { reads++; return {data: new Uint8ClampedArray(390 * 390 * 4)}; },
    measureText() { return {actualBoundingBoxAscent: 60, actualBoundingBoxDescent: 0}; },
  }; }}; }},
};
vm.runInNewContext(fs.readFileSync('prototype/composition/metrics.js', 'utf8'), context);
const measure = context.window.SpaceFoxCM.measure;
const scene = {clock: '', fixture: {rocket: {}, operator: {}, purpose: {}, site: {}},
  countdown: {}, fields: [], flags: {}};
const candidate = {id: 'test', control: true}, policy = {fontMin: {timeInk: 0}};
// Invoke the public measurement owner with controlled DOM, image and canvas ports.
async function rasterViaMeasure(target, version) {
  currentVersion = version;
  try { await measure(target, candidate, scene, policy); }
  catch (error) { if (imageFailure || drawFailure || imageConstructionFailure) return; throw error; }
}
(async () => {
  const first = face(), second = face();
  await rasterViaMeasure(first, 'A');
  await rasterViaMeasure(first, 'A');
  const afterReuse = reads;
  await rasterViaMeasure(first, 'B');
  await rasterViaMeasure(first, 'A');
  const afterReplacement = reads;
  await rasterViaMeasure(second, 'A');
  const afterOtherFace = reads;
  imageFailure = true; await rasterViaMeasure(first, 'C'); imageFailure = false;
  drawFailure = true; await rasterViaMeasure(first, 'C'); drawFailure = false;
  imageConstructionFailure = true; await rasterViaMeasure(first, 'C'); imageConstructionFailure = false;
  await rasterViaMeasure(first, 'C');
  process.stdout.write(JSON.stringify({stores: stores.length, afterReuse, afterReplacement,
    afterOtherFace, finalReads: reads, liveURLs: urls.size,
    firstVersion: stores[0]?.get(first)?.text, secondVersion: stores[0]?.get(second)?.text}));
})();
""")
        self.assertEqual(result, {
            'stores': 1, 'afterReuse': 1, 'afterReplacement': 3,
            'afterOtherFace': 4, 'finalReads': 5, 'liveURLs': 0,
            'firstVersion': 'C', 'secondVersion': 'A',
        })

    def test_wide_map_exposure_releases_urls_on_each_raster_exit(self):
        result = run_node(r"""
const fs = require('fs'), vm = require('vm');
async function probe(failure, fullClock = false) {
  const urls = new Set(); let created = 0, revoked = 0;
  function element() { return {style: {}, setAttribute() {}, append() {}, remove() {},
    querySelectorAll() { return []; }, cloneNode() { return element(); },
    getBoundingClientRect() { return {x: 0, y: 0, width: 390, height: 390}; }}; }
  const source = element(), geo = element(), clock = element();
  if (!fullClock) clock.getBoundingClientRect = () => ({x: 150, y: 150, width: 90, height: 50});
  geo.querySelector = () => source;
  const face = element(); face.querySelector = selector => selector === '.geography' ? geo : clock;
  const context = {window: {}, Blob, getComputedStyle: () => new Proxy({}, {get: () => ''}),
    XMLSerializer: class { serializeToString() { return '<svg/>'; } },
    URL: {createObjectURL() { const u = 'blob:' + (++created); urls.add(u); return u; },
      revokeObjectURL(u) { if (!urls.delete(u)) throw Error('Double release'); revoked++; }},
    Image: class {
      constructor() { if (failure === 'construct') throw Error('construct'); }
      set src(value) { if (failure === 'src') throw Error('src');
        queueMicrotask(() => failure === 'decode' ? this.onerror() : this.onload()); }
    },
    document: {createElementNS: element, createElement() {
      if (failure === 'canvas') throw Error('canvas');
      return {getContext() { return {
        drawImage() { if (failure === 'draw') throw Error('draw'); },
        getImageData() { if (failure === 'pixels') throw Error('pixels');
          const bytes = new Uint8ClampedArray(390 * 390 * 4); bytes.fill(255); return {data: bytes}; },
      }; }};
    }},
  };
  vm.runInNewContext(fs.readFileSync('prototype/wide-map/exposure.js', 'utf8'), context);
  let value, error;
  try { value = await context.window.SpaceFoxWideExposure.measure(face, {text: []}); }
  catch (e) { error = e.message; }
  return {failure, live: urls.size, created, revoked, error, value};
}
(async () => process.stdout.write(JSON.stringify(await Promise.all(
  [null, 'construct', 'src', 'decode', 'canvas', 'draw', 'pixels'].map(failure => probe(failure)).concat(probe(null, true))))))();
""")
        for case in result:
            with self.subTest(failure=case['failure']):
                self.assertEqual((case['live'], case['created'], case['revoked']), (0, 1, 1))
                self.assertEqual('error' in case, case['failure'] is not None)
        normal = result[0]['value']
        self.assertAlmostEqual(normal['meanMapY'], normal['visibleAreaFraction'])
        self.assertEqual(normal['clock']['potentialFraction'], 1)
        self.assertEqual(normal['clock']['meanY'], 1)
        self.assertEqual(normal['rawTextMapContrast'], [])

    def test_wide_map_exposure_preserves_the_measurement_arithmetic(self):
        retained = ROOT / 'openspec/changes/audit-all-code-state-memory/evidence/browser-resources/before/prototype/wide-map/exposure.js'
        expected = retained.read_text().replace(
            ",im=new Image();let bytes;\n try{await",
            ";let bytes;\n try{const im=new Image();await",
        ).replace(
            'const clockLuminance=[],luminance=new Float64Array(N*N);',
            'let clockMaxY=0;const luminance=new Float64Array(N*N);',
        ).replace('clockLuminance.push(l);', 'clockMaxY=Math.max(clockMaxY,l);').replace(
            'maxY:clockLuminance.length?Math.max(...clockLuminance):0', 'maxY:clockMaxY',
        )
        self.assertEqual((ROOT / 'prototype/wide-map/exposure.js').read_text(), expected)

    def test_historical_browser_rows_report_their_original_source_epoch(self):
        from tools import focus_audit, rocket_pack_audit, wide_map_audit

        for owner in (focus_audit, rocket_pack_audit, wide_map_audit):
            with self.subTest(owner=owner.__name__):
                data = owner.load_bound()
                applicability = data['sourceApplicability']
                self.assertEqual(applicability['kind'], 'recorded-browser-source-epoch')
                self.assertFalse(applicability['currentRuntimeEvidence'])
                self.assertIn('prototype/layout-data.js', applicability['currentSourceDrift'])
                for name, binding in applicability['sources'].items():
                    self.assertEqual(hashlib.sha256((ROOT / binding['container']).read_bytes()).hexdigest(),
                                     data['sourceSHA256'][name])

    def test_historical_source_qualification_refuses_changed_witnesses(self):
        from pathlib import Path
        from unittest.mock import patch
        from tools import focus_audit

        witness = ROOT / 'openspec/changes/audit-all-code-state-memory/evidence/browser-resources/historical-layout-data.js.txt'
        original = Path.read_bytes
        def changed(path):
            value = original(path)
            return value + b'changed' if path == witness else value

        with patch.object(Path, 'read_bytes', changed), self.assertRaisesRegex(ValueError, 'historical browser source changed'):
            focus_audit.load_bound()

    def test_historical_audit_cli_reports_source_applicability(self):
        for module in ('tools.focus_audit', 'tools.wide_map_audit'):
            with self.subTest(module=module):
                result = subprocess.run(['python3', '-m', module], cwd=ROOT, text=True,
                                        capture_output=True, check=True)
                report = json.loads(result.stdout)
                self.assertEqual(report['sourceApplicability']['kind'], 'recorded-browser-source-epoch')
                self.assertFalse(report['sourceApplicability']['currentRuntimeEvidence'])
                self.assertIn('prototype/layout-data.js', report['sourceApplicability']['currentSourceDrift'])

    def test_new_measurement_buttons_keep_historical_controls_and_current_rows_separate(self):
        result = run_node(r"""
const fs=require('fs'),vm=require('vm'),crypto=require('crypto');
const scenes=JSON.parse(fs.readFileSync('prototype/composition/scenes.json')).concat(JSON.parse(fs.readFileSync('prototype/composition/additional-scenes.json')));
function callback(path,context) {
 const source=fs.readFileSync(path,'utf8'),marker="$('#measure').onclick=",tail=source.slice(source.indexOf(marker)+marker.length);
 for(let end=tail.indexOf(';');end>=0;end=tail.indexOf(';',end+1)) {
  let script;try{script=new vm.Script('('+tail.slice(0,end)+')');}catch{continue;}
  return script.runInNewContext(context);
 }
 throw Error('Missing complete actual measurement callback');
}
async function probe(kind,failure) {
 const directory='prototype/'+kind+'/',wide=kind==='wide-map';
 const controlPath=wide?'openspec/changes/prepare-model-rocket-assets/evidence/browser.json':'openspec/changes/enlarge-relay-fields/evidence/countdown-status/browser.json';
 const control=JSON.parse(fs.readFileSync(controlPath)),config=JSON.parse(fs.readFileSync(directory+(wide?'variants.json':'config.json')));
 const status={textContent:''},download={disabled:true},bed={replaceChildren(){}};
 const controls=[{disabled:false}],context={window:{},control,config,scenes,rows:[],result:null,
  location:{href:'http://localhost/'+directory+'index.html'},URL,Uint8Array,crypto:crypto.webcrypto,
  document:{querySelectorAll(){return controls;},scripts:[{getAttribute(){return 'review.js';}},{getAttribute(){return '../recorded-sources.js';}}]},
  $:selector=>selector==='#status'?status:selector==='#download'?download:bed,
  hash:async b=>crypto.createHash('sha256').update(Buffer.from(b)).digest('hex'),
  input:s=>s,pack:{},size:{},parent:{},paint:{},
  SpaceFoxRocketModels:{render(){return {};},finish(){}},
  SpaceFoxWideExposure:{async measure(){return {currentControlExposure:true};}},
  async fetch(value){const name=new URL(value,context.location.href).pathname.slice(1);
   let bytes=fs.readFileSync(name);if(failure==='witness'&&name.endsWith('historical-layout-data.js.txt'))bytes=Buffer.concat([bytes,Buffer.from('changed')]);
   return {ok:true,async json(){return JSON.parse(bytes);},async arrayBuffer(){return Uint8Array.from(bytes).buffer;}};
  },
 };
 let measured=0;
 context.observe=async()=>{measured++;if(failure==='measurement')throw Error('controlled current measurement failure');return {currentMeasurement:true};};
 if(fs.existsSync('prototype/recorded-sources.js')){
  vm.runInNewContext(fs.readFileSync('prototype/recorded-sources.js','utf8'),context);
  context.SpaceFoxRecordedSources=context.window.SpaceFoxRecordedSources;
 }
 let error;try{await callback(directory+'review.js',context)();}catch(e){error=String(e);}
 return {kind,failure,measured,error,status:status.textContent,downloadDisabled:download.disabled,
  controlsDisabled:controls.some(c=>c.disabled),result:context.result};
}
(async()=>{const out=[];for(const kind of ['rocket-models','wide-map'])for(const failure of [null,'witness','measurement'])out.push(await probe(kind,failure));process.stdout.write(JSON.stringify(out));})();
""")
        for case in result:
            with self.subTest(kind=case['kind'], failure=case['failure']):
                self.assertFalse(case['controlsDisabled'])
                if case['failure']:
                    self.assertIn('error', case)
                    self.assertEqual(case['measured'], 0 if case['failure'] == 'witness' else 1)
                    self.assertIsNone(case['result'])
                    self.assertTrue(case['downloadDisabled'])
                else:
                    self.assertNotIn('error', case)
                    self.assertEqual(case['measured'], 84 if case['kind'] == 'wide-map' else 56)
                    self.assertTrue(all(row['currentMeasurement'] for row in case['result']['rows']))
                    self.assertFalse(case['downloadDisabled'])
                    applicability = case['result']['retainedControl']['sourceApplicability']
                    self.assertFalse(applicability['currentRuntimeEvidence'])
                    self.assertEqual(applicability['kind'], 'recorded-browser-source-epoch')
                    self.assertIn('prototype/layout-data.js', applicability['currentSourceDrift'])

    def test_required_fonts_refuse_empty_failed_and_missing_faces(self):
        result = run_node(r"""
const fs = require('fs'), vm = require('vm');
async function probe(mode) {
  const controls = [{disabled: false}, {disabled: true}], status = {textContent: ''};
  const root = {dataset: {}};
  const context = {window: {}, document: {
    documentElement: root, querySelectorAll() { return controls; },
    querySelector() { return status; },
    fonts: {ready: Promise.resolve(), async load(font, sample) {
      if (mode === 'reject') throw Error('network');
      if (mode === 'empty' && font === 'second') return [];
      if (mode === 'unloaded') return [{status: 'error'}];
      return [{status: 'loaded'}];
    }},
  }};
  vm.runInNewContext(fs.readFileSync('prototype/fonts/required.js', 'utf8'), context);
  let rejected = false;
  try { await context.window.SpaceFoxFonts.require(mode === 'empty-list' ? [] : [['first', 'RU'], ['second']]); }
  catch { rejected = true; }
  return {mode, rejected, state: root.dataset.fonts, disabled: controls.map(c => c.disabled), status: status.textContent};
}
(async () => process.stdout.write(JSON.stringify(await Promise.all(['ok','empty','empty-list','unloaded','reject'].map(probe)))))();
""")
        for case in result:
            with self.subTest(mode=case['mode']):
                self.assertEqual(case['rejected'], case['mode'] != 'ok')
                self.assertEqual(case['state'], 'loaded' if case['mode'] == 'ok' else 'error')
                self.assertEqual(case['disabled'], [False, True] if case['mode'] == 'ok' else [True, True])
                if case['mode'] != 'ok':
                    self.assertIn('шрифт', case['status'])

    def test_every_font_controller_refuses_before_binding_actions(self):
        result = run_node(r"""
const fs = require('fs'), vm = require('vm');
const receipt = JSON.parse(fs.readFileSync('openspec/changes/audit-all-code-state-memory/evidence/peer-font-acquisition-callers.json'));
(async () => {
  const rows = [];
  for (const {path} of receipt.locations.filter(x => x.path !== 'prototype/layouts.js')) {
    let refused = 0, touched = 0;
    const forbidden = new Proxy(function(){}, {get() { touched++; throw Error('controller ran before fonts'); },
      apply() { touched++; throw Error('controller ran before fonts'); }});
    const context = {window: {SpaceFoxFonts: {async require() { refused++; throw Error('expected missing fonts'); }},
      SpaceFoxF: {fonts: {one: 'Face'}}, SpaceFoxRenderer: {fontNames: {one: 'Face'}}},
      SpaceFoxF: {fonts: {one: 'Face'}}, SpaceFoxRenderer: {fontNames: {one: 'Face'}},
      document: forbidden, fetch: forbidden, URLSearchParams: forbidden, location: forbidden};
    let failure;
    try { await vm.runInNewContext(fs.readFileSync(path, 'utf8'), context); }
    catch (error) { failure = error.message; }
    rows.push({path, refused, touched, failure});
  }
  process.stdout.write(JSON.stringify(rows));
})();
""")
        self.assertEqual(len(result), 18)
        for case in result:
            with self.subTest(path=case['path']):
                self.assertEqual(case['refused'], 1)
                self.assertEqual(case['touched'], 0)
                self.assertEqual(case['failure'], 'expected missing fonts')

    def test_font_helper_is_wired_before_every_controller(self):
        from html.parser import HTMLParser
        from urllib.parse import urlsplit

        class Scripts(HTMLParser):
            def __init__(self):
                super().__init__()
                self.items = []

            def handle_starttag(self, tag, attrs):
                if tag == 'script':
                    values = dict(attrs)
                    if values.get('src'):
                        self.items.append(values)

        wiring = json.loads((ROOT / 'openspec/changes/audit-all-code-state-memory/evidence/browser-resources/fonts-wiring.json').read_text())
        found = set()
        for name in wiring['html']:
            parser = Scripts()
            page = ROOT / name
            parser.feed(page.read_text())
            paths = [(page.parent / urlsplit(item['src']).path).resolve() for item in parser.items]
            helper = paths.index(ROOT / 'prototype/fonts/required.js')
            controller = [i for i, path in enumerate(paths) if str(path.relative_to(ROOT)) in wiring['controllers']]
            self.assertEqual(len(controller), 1)
            self.assertLess(helper, controller[0])
            self.assertEqual('defer' in parser.items[helper], 'defer' in parser.items[controller[0]])
            found.add(str(paths[controller[0]].relative_to(ROOT)))
        self.assertEqual(found, set(wiring['controllers']))

    def test_measurement_receipts_bind_the_required_font_owner(self):
        import hashlib

        result = run_node(r"""
const fs = require('fs'), vm = require('vm'), crypto = require('crypto').webcrypto;
(async () => {
  const rows = [];
  for (const path of ['prototype/relay/header-review.js','prototype/relay/review.js',
    'prototype/composition/lab.js','prototype/composition/recheck.js']) {
    const source = fs.readFileSync(path, 'utf8');
    const start = source.indexOf('const fontBytes=');
    const end = source.indexOf(".join('');", start) + ".join('');".length;
    if (start < 0 || end <= start) throw Error('Missing font owner binding ' + path);
    const bindings = {};
    await vm.runInNewContext('(async()=>{' + source.slice(start, end) + '})()', {
      sourceSHA256: bindings, crypto, Uint8Array,
      async fetch(url) {
        if (url !== '../fonts/required.js') throw Error('Wrong font owner path');
        return {async arrayBuffer() { return fs.readFileSync('prototype/fonts/required.js'); }};
      },
    });
    rows.push({path, bindings});
  }
  process.stdout.write(JSON.stringify(rows));
})();
""")
        expected = hashlib.sha256((ROOT / 'prototype/fonts/required.js').read_bytes()).hexdigest()
        for case in result:
            with self.subTest(path=case['path']):
                self.assertEqual(case['bindings'], {'prototype/fonts/required.js': expected})

    def test_interrupted_campaigns_retain_records_release_beds_and_recover(self):
        cases = run_node(r"""
const fs=require('fs'),vm=require('vm'),crypto=require('crypto');
const owners=[
 ['qualification','run','\n  async function generation'],
 ['marker','measure','\nasync function stage'],
 ['research','measureCandidates','\n  async function runGeneration'],
 ['features','run','\n  function refresh'],
];
function actualFunction(path,name,end) {
 const source=fs.readFileSync(path,'utf8'),start=source.indexOf('async function '+name+'('),stop=source.indexOf(end,start);
 if(start<0||stop<0)throw Error('Missing complete actual function '+path+'/'+name);
 return source.slice(start,stop);
}
async function probe(owner,name,end,fault,entry='measure') {
 const candidates=[{id:'A'},{id:'B'}],scenes=[{id:'s1'},{id:'s2'}],elements=new Map();
 const element=key=>{if(!elements.has(key))elements.set(key,{disabled:false,style:{},textContent:'',children:[],replaceChildren(...children){this.children=children;}});return elements.get(key);};
 const bed=element('bed'),status=element('#status');
 let activeFault=fault,yields=0,serialized=null;
 const fail=(where,c)=>{if(activeFault===where&&c==='B')throw Error('controlled '+where+' B');};
 const render=(candidate,scene)=>{fail('render',candidate.id);return {candidate,scene,querySelector(){return this;}};};
 const measure=face=>{fail('measure',face.candidate.id);return {candidate:face.candidate.id,scene:face.scene.id,observation:{candidate:face.candidate.id,scene:face.scene.id,original:123},assets:{candidate:face.candidate.id}};};
 const evaluate=observation=>{fail('evaluate',observation.candidate);return {scene:observation.scene,failures:[]};};
 const summarize=(candidate,trials)=>{const id=typeof candidate==='string'?candidate:candidate.id;fail('summarize',id);return {id,trials:trials.length,failures:0};};
 const context={campaign:{generations:[],assets:{}},busy:false,bed,status,training:scenes,data:{},D:{scenes},
  G:{baselines:()=>[],generationOne:()=>candidates,signature:c=>c.id},chosen:new Map(),
  all:()=>[],allCandidates:()=>[],ranked:cs=>cs,pareto:()=>[],show(){},summary(){},refresh(){},
  document:{getElementById:element},
  R:{render,measure},Q:{evaluate,summarize,initial:()=>candidates,validateCatalog(){}},
  M:{evaluate,summarize,validate(){}},F:{evaluate,summarize,validateCatalog(){}},
  $:element,output(){serialized=JSON.stringify(context.campaign);},emit(){serialized=JSON.stringify(context.campaign);},paint(){},
  crypto:crypto.webcrypto,TextEncoder,Uint8Array,
  setTimeout(resolve){yields++;if(activeFault==='yield'&&yields===2)throw Error('controlled yield B');resolve();},
  waitFrame:async()=>{yields++;if(activeFault==='yield')throw Error('controlled yield');},
 };
 vm.createContext(context);
 vm.runInContext(actualFunction('prototype/'+owner+'/lab.js',name,end),context);
 if(entry==='generation') {
  const entrypoints={qualification:['generation','\n  function finals'],marker:['stage','\nconst guard'],research:['runGeneration','\n  async function validateFinal'],features:['stage',"\n  $('#feature1')"]};
  vm.runInContext(actualFunction('prototype/'+owner+'/lab.js',...entrypoints[owner]),context);
 }
 let invoke=()=>context[name](candidates,scenes,'control');
 if(entry==='generation') {
  const entries={qualification:()=>context.generation(),research:()=>context.runGeneration(1),marker:()=>context.stage(candidates,'control'),features:()=>context.stage(candidates,'control')};
  invoke=entries[owner];
 }
 let error;try{await invoke();}catch(e){error=String(e);}
 const interrupted=context.campaign.interrupted||[],saved=JSON.stringify(interrupted);
 const failed={error,retained:interrupted.length,records:interrupted[0]?.records||[],completed:interrupted[0]?.completedResults||[],
  candidates:interrupted[0]?.candidates,scenes:interrupted[0]?.scenes,bed:bed.children.length,busy:context.busy,
  buttons:{start:element('#start').disabled,next:element('#next').disabled,final:element('#final').disabled},
  published:serialized&&JSON.parse(serialized).interrupted?.length,
  exportedRecords:serialized&&JSON.parse(serialized).interrupted?.[0]?.records,assets:context.campaign.assets};
 activeFault=null;yields=0;
 let recovered,recoveryError;try{recovered=await invoke();}catch(e){recoveryError=String(e);}
 return {owner,fault,entry,failed,recoveryError,
  recoveredRecords:entry==='generation'?(context.campaign.generations[0]?.records||context.campaign.generations[0]?.trials)?.length:(recovered?.records||recovered?.trials)?.length,
  interruptedUnchanged:JSON.stringify(context.campaign.interrupted||[])===saved,
  bed:bed.children.length,busy:context.busy,generations:context.campaign.generations.length,
  buttons:{start:element('#start').disabled,next:element('#next').disabled,final:element('#final').disabled}};
}
(async()=>{const out=[];for(const [owner,name,end]of owners)for(const fault of ['render','measure','evaluate','summarize','yield'])out.push(await probe(owner,name,end,fault));for(const owner of owners)out.push(await probe(...owner,'measure','generation'));process.stdout.write(JSON.stringify(out));})();
""")
        self.assertEqual(len(cases), 24)
        for case in cases:
            with self.subTest(owner=case['owner'], fault=case['fault'], entry=case['entry']):
                failed = case['failed']
                self.assertIn('controlled ' + case['fault'], failed['error'])
                self.assertEqual(failed['retained'], 1)
                self.assertEqual([c['id'] for c in failed['candidates']], ['A', 'B'])
                self.assertEqual([s['id'] for s in failed['scenes']], ['s1', 's2'])
                late_failure = case['fault'] == 'summarize' or (case['fault'] == 'yield' and case['owner'] != 'research')
                self.assertEqual(len(failed['records']), 4 if late_failure else 2)
                self.assertEqual([r['candidate'] for r in failed['records'][:2]], ['A', 'A'])
                self.assertEqual([r['scene'] for r in failed['records'][:2]], ['s1', 's2'])
                first_record = failed['records'][0]
                observation = first_record.get('observation', first_record.get('raw'))
                original = observation if case['owner'] == 'marker' else observation['observation']
                self.assertEqual(original['original'], 123)
                self.assertEqual(len(failed['completed']), 2 if case['fault'] == 'yield' and case['owner'] != 'research' else 1)
                self.assertEqual(failed['bed'], 0)
                self.assertFalse(failed['busy'])
                if case['owner'] != 'marker':
                    self.assertEqual(failed['published'], 1)
                    self.assertEqual(failed['exportedRecords'], failed['records'])
                else:
                    for record in failed['records']:
                        self.assertEqual(failed['assets'][record['assetKey']], {'candidate': record['candidate']})
                self.assertNotIn('recoveryError', case)
                self.assertEqual(case['recoveredRecords'], 4)
                self.assertTrue(case['interruptedUnchanged'])
                self.assertEqual(case['bed'], 0)
                self.assertFalse(case['busy'])
                if case['entry'] == 'generation':
                    self.assertEqual(case['generations'], 1)
                if case['entry'] == 'generation' and case['owner'] == 'qualification':
                    self.assertFalse(failed['buttons']['start'])
                    self.assertTrue(failed['buttons']['next'])
                    self.assertTrue(failed['buttons']['final'])
                    self.assertEqual(case['generations'], 1)
                    self.assertTrue(case['buttons']['start'])
                    self.assertFalse(case['buttons']['next'])
                    self.assertTrue(case['buttons']['final'])

    def test_interrupted_detector_preserves_trials_and_releases_the_bed(self):
        case = run_node(r"""
const fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('prototype/research/lab.js','utf8');
const start=source.indexOf('async function detector()'),end=source.indexOf('\n  for(let n=1;n<=3;n++)',start);
if(start<0||end<0)throw Error('Missing complete actual detector');
function node() {
 const value={style:{},dataset:{},children:[],appendChild(child){this.children.push(child);},
  querySelector(){return node();},remove(){},getBoundingClientRect(){return {width:120};}};
 value.parentElement=value;return value;
}
const bed={children:[],replaceChildren(...children){this.children=children;}};
const status={textContent:''},elements=new Map();
const prefixes=[null,'overlap:','circle:','clipped:','clipped:','missing:','marker:'];
let calls=0,failing=true,serialized;
const context={busy:false,campaign:{},bed,status,
 document:{createElement:node,getElementById(id){if(!elements.has(id))elements.set(id,{});return elements.get(id);}},
 R:{measure(){calls++;if(failing&&calls===2)throw Error('controlled second detector trial');return {index:calls-1,original:321};}},
 M:{evaluate(raw){return {failures:prefixes[raw.index]?[prefixes[raw.index]+'controlled']:[]};}},
 emit(){serialized=JSON.stringify(context.campaign);},
};
vm.createContext(context);vm.runInContext(source.slice(start,end),context);
(async()=>{
 let error;try{await context.detector();}catch(e){error=String(e);}
 const interrupted=context.campaign.interrupted||[],saved=JSON.stringify(interrupted);
 const failed={error,bed:bed.children.length,busy:context.busy,interrupted,serialized};
 failing=false;calls=0;await context.detector();
 process.stdout.write(JSON.stringify({failed,bed:bed.children.length,busy:context.busy,
  recovered:context.campaign.detectorQualification,interruptedUnchanged:JSON.stringify(context.campaign.interrupted||[])===saved}));
})();
""")
        failed = case['failed']
        self.assertIn('controlled second detector trial', failed['error'])
        self.assertEqual(len(failed['interrupted']), 1)
        partial = failed['interrupted'][0]
        self.assertEqual(partial['kind'], 'detector')
        self.assertEqual(len(partial['records']), 1)
        self.assertEqual(partial['records'][0]['name'], 'healthy')
        self.assertEqual(partial['records'][0]['raw']['original'], 321)
        self.assertEqual(json.loads(failed['serialized'])['interrupted'], failed['interrupted'])
        self.assertEqual(failed['bed'], 0)
        self.assertFalse(failed['busy'])
        self.assertEqual(case['bed'], 0)
        self.assertFalse(case['busy'])
        self.assertEqual(len(case['recovered']['tests']), 7)
        self.assertTrue(case['recovered']['passed'])
        self.assertTrue(case['interruptedUnchanged'])

    def test_campaign_loaders_own_the_pending_restore_and_preserve_an_active_measurement(self):
        rows = run_node(r"""
const fs=require('fs'),vm=require('vm');
async function probe(owner) {
 const source=fs.readFileSync('prototype/'+owner+'/lab.js','utf8');
 let callback;
 if(owner==='research') {
  const start=source.indexOf('async function restore()'),end=source.indexOf('\n  async function repair',start);
  if(start<0||end<0)throw Error('Missing complete restore');
  callback=source.slice(start,end)+';restore';
 } else {
  const line=source.split('\n').find(line=>line.includes("$('#load').onclick="));
  if(!line)throw Error('Missing actual load callback');
  callback=line+"\n$('#load').onclick";
 }
 const original={generations:[],activeOwner:'measurement'},elements=new Map();
 const element=key=>{if(!elements.has(key))elements.set(key,{disabled:false,click(){}});return elements.get(key);};
 let calls=0;const deferred=[];
 const response={ok:true,json:async()=>({generations:[],loaded:true}),body:{pipeThrough(){return {};}}};
 const context={campaign:original,busy:true,chosen:new Map(),status:{},
  $:element,document:{getElementById:element},
  fetch(){calls++;return new Promise((resolve,reject)=>{deferred.push({resolve,reject});});},
  Response:class {constructor(){this.text=async()=>JSON.stringify({generations:[],loaded:true});}},
  DecompressionStream:class {},G:{validateCatalog(){}},ranked:()=>[],all:()=>[],allCandidates:()=>[],
  output(){},refresh(){},setScenes(){},currentScenes:()=>[],summary(){},show(){},finals(){},emit(){},
  guard:fn=>async()=>{try{return await fn();}catch(e){element('#status').textContent=String(e);}},
 };
 vm.createContext(context);const load=vm.runInContext(callback,context);
 const activePromise=load();await Promise.resolve();
 const active={calls,same:context.campaign===original,busy:context.busy};
 for(const task of deferred.splice(0))task.resolve(response);await activePromise;
 context.campaign=original;calls=0;context.busy=false;const pending=load();await Promise.resolve();
 const acquired=context.busy;
 const competing=load();await Promise.resolve();const callsAfterCompeting=calls;
 for(const task of deferred.splice(0))task.reject(Error('controlled restore failure'));
 await Promise.allSettled([pending,competing]);
 const failed={busy:context.busy,same:context.campaign===original};
 const retry=load();await Promise.resolve();
 for(const task of deferred.splice(0))task.resolve(response);
 await retry;
 return {owner,active,acquired,callsAfterCompeting,failed,recovered:context.campaign.loaded===true,busy:context.busy};
}
(async()=>{const rows=[];for(const owner of ['qualification','marker','research','features'])rows.push(await probe(owner));process.stdout.write(JSON.stringify(rows));})();
""")
        self.assertEqual(len(rows), 4)
        for row in rows:
            with self.subTest(owner=row['owner']):
                self.assertEqual(row['active'], {'calls': 0, 'same': True, 'busy': True})
                self.assertTrue(row['acquired'])
                self.assertEqual(row['callsAfterCompeting'], 1)
                self.assertEqual(row['failed'], {'busy': False, 'same': True})
                self.assertTrue(row['recovered'])
                self.assertFalse(row['busy'])

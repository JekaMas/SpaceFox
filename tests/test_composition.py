"""SPDX-License-Identifier: MIT. Policy falsifiers and actual saved-browser evidence."""
import copy
import hashlib
import json
import subprocess
import unittest
from pathlib import Path
from tools.composition_audit import ROOT,EVIDENCE,read,observation_errors,final_errors,generation_errors

def node(script):
    return json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT,text=True))

class CompositionTest(unittest.TestCase):
    def test_numeric_policy_rejects_nonfinite_and_non_numeric_metrics(self):
        result=node("""
const C=require('./prototype/composition/core'),p=require('./prototype/composition/policy.json');
const base={coordinate:true,map:{usableFraction:.2,meanLuminance:.15,landWaterContrast:3,landFraction:.3,panelRetention:1,largestComponent:1,energy:.03},marker:{gap:8,inside:true,identity:true},text:[{role:'time',contrast:4,axisResidual:0}]};
const values=[NaN,Infinity,-Infinity,undefined,null,'8',{},[]];
const results=[];
for(const key of ['axisResidual','markerGap','energy','baselineEnergy'])for(const value of values){
 const o=structuredClone(base),baseline={map:{energy:.01}};
 if(key==='axisResidual')o.text[0].axisResidual=value;
 if(key==='markerGap')o.marker.gap=value;
 if(key==='energy')o.map.energy=value;
 if(key==='baselineEnergy')baseline.map.energy=value;
 try{results.push(C.evaluate(o,p,baseline).passed);}catch{results.push('threw');}
}
for(const value of [0,-1]){const baseline={map:{energy:value}};results.push(C.evaluate(base,p,baseline).passed);}
const overflow=structuredClone(base);overflow.map.energy=Number.MAX_VALUE;
results.push(C.evaluate(overflow,p,{map:{energy:Number.MIN_VALUE}}).passed);
process.stdout.write(JSON.stringify(results));
""")
        self.assertEqual(result,[False]*35)

    def test_final_recomputes_metrics_instead_of_trusting_saved_pass(self):
        ids=[c['id'] for c in read(ROOT/'prototype/composition/final.json')]
        for field in ['usableFraction','meanLuminance','energy']:
            data=read(EVIDENCE/'final-browser.json')
            data['observations'][0]['map'][field]=-100
            with self.subTest(field=field):
                self.assertTrue(final_errors(data,ids))
        data=read(EVIDENCE/'final-browser.json')
        data['observations'][0]['marker']={'gap':-100,'inside':False,'identity':False}
        self.assertTrue(final_errors(data,ids))

    def test_final_rejects_broken_scene_candidate_and_baseline_joins(self):
        ids=[c['id'] for c in read(ROOT/'prototype/composition/final.json')]
        changes=[lambda d:d['observations'][0].update(scene='unknown'),
                 lambda d:d['observations'][0].update(coordinate=False),
                 lambda d:d['candidates'][0].update(reference='unknown'),
                 lambda d:d.update(baselineObservations=[]),
                 lambda d:d['baselineObservations'].append(copy.deepcopy(d['baselineObservations'][0])),
                 lambda d:d['policy'].update(energyGainMin=-1)]
        for mutate in changes:
            data=read(EVIDENCE/'final-browser.json');mutate(data)
            with self.subTest(mutation=changes.index(mutate)):
                self.assertTrue(final_errors(data,ids))

    def test_metrics_positive(self):
        result=node("const C=require('./prototype/composition/core'),p=require('./prototype/composition/policy.json');const o={coordinate:true,map:{usableFraction:.2,meanLuminance:.15,landWaterContrast:3,landFraction:.3,panelRetention:1,largestComponent:1,energy:.03},marker:{gap:8,inside:true,identity:true},text:[{role:'time',contrast:4,axisResidual:0}]};process.stdout.write(JSON.stringify(C.evaluate(o,p,{map:{energy:.01}})));")
        self.assertTrue(result['passed'])
        self.assertEqual(result['energyGain'],3)
        # New assertions invalidate the early scalar-only green: actual glyph geometry
        # and RGB opaque-panel handling were subsequently found to need qualification.
        d=read(EVIDENCE/'G1-browser.json')
        o=next(o for o in d['observations'] if o['candidate']=='C1-61' and o['scene']=='compose-falcon-ru')
        self.assertNotIn('circle:time',o['geometryErrors'])
        opaque=node("const fs=require('fs'),vm=require('vm'),s={window:{}};vm.runInNewContext(fs.readFileSync('prototype/composition/metrics.js','utf8'),s);process.stdout.write(JSON.stringify(['rgb(5, 10, 17)','rgba(0, 0, 0, 0)','rgba(5, 10, 17, 0.5)','rgba(5, 10, 17, 1)'].map(s.window.SpaceFoxCM.isOpaqueBackground)));")
        self.assertEqual(opaque,[True,False,False,True])
        controls=read(EVIDENCE/'controls-v3-browser.json')['observations']
        old=next(o for o in controls if o['candidate']=='R4-12' and o['scene']=='compose-falcon-ru')
        self.assertLess(old['map']['panelRetention'],0.9)
        self.assertTrue(old['map']['opaquePanels'])

    def test_metrics_negative(self):
        result=node("const C=require('./prototype/composition/core'),p=require('./prototype/composition/policy.json');const base={coordinate:true,map:{usableFraction:.2,meanLuminance:.15,landWaterContrast:3,landFraction:.3,panelRetention:1,largestComponent:1,energy:.03},marker:{gap:8,inside:true,identity:true},text:[{role:'operator',contrast:7,axisResidual:0}]};const faults=[o=>o.map.landFraction=0,o=>o.map.landWaterContrast=1,o=>o.map.usableFraction=.01,o=>o.map.panelRetention=.5,o=>o.map.meanLuminance=.01,o=>o.map.largestComponent=.4,o=>o.marker.identity=false,o=>o.text[0].contrast=2,o=>o.text[0].axisResidual=13,o=>o.semanticErrors=['value:site']];process.stdout.write(JSON.stringify(faults.map(f=>{const o=structuredClone(base);f(o);return C.evaluate(o,p).passed}))); ")
        self.assertEqual(result,[False]*10)
        old=read(EVIDENCE/'G1-v1-browser.json')
        o=next(o for o in old['observations'] if o['candidate']=='C1-61' and o['scene']=='compose-falcon-ru')
        self.assertIn('circle:time',o['geometryErrors'])
        d=read(EVIDENCE/'G1-browser.json')
        o=next(o for o in d['observations'] if o['candidate']=='C1-31' and o['scene']=='compose-falcon-ru')
        self.assertIn('contrast:purpose',o['verdict']['failures'])

    def test_information_positive(self):
        data=read(EVIDENCE/'final-browser.json')
        for o in data['observations']:
            self.assertEqual(observation_errors(o,next(s for s in data['scenes'] if s['id']==o['scene'])),[])

    def test_information_negative(self):
        data=read(EVIDENCE/'final-browser.json');o=copy.deepcopy(data['observations'][0]);s=next(s for s in data['scenes'] if s['id']==o['scene'])
        o['text']=[t for t in o['text'] if t['role']!='operator']
        self.assertIn('operator',observation_errors(o,s))

    def test_generations_positive(self):
        self.assertEqual(generation_errors([read(ROOT/f'prototype/composition/G{i}.json') for i in [1,2,3]]),[])

    def test_generations_reject_missing_and_extra_banks(self):
        banks = [read(ROOT/f'prototype/composition/G{i}.json') for i in [1,2,3]]
        for candidate in ([], banks[:1], banks[:2], banks + [[]]):
            with self.subTest(bank_count=len(candidate)):
                self.assertIn('bank-count', generation_errors(candidate))

    def test_generations_negative(self):
        banks=[read(ROOT/f'prototype/composition/G{i}.json') for i in [1,2,3]]
        banks[1][0]['parents']=['nonexistent'];self.assertIn('ancestry',generation_errors(banks))
        banks[1][0]=copy.deepcopy(banks[0][0]);self.assertIn('duplicate',generation_errors(banks))

    def test_final_positive(self):
        ids=[c['id'] for c in read(ROOT/'prototype/composition/final.json')]
        self.assertGreater(len(ids),0)
        for name in ['final-browser.json','additional-browser.json']:
            self.assertEqual(final_errors(read(EVIDENCE/name),ids),[])

    def test_final_negative(self):
        data=read(EVIDENCE/'final-browser.json');ids=[c['id'] for c in read(ROOT/'prototype/composition/final.json')]
        data['observations'].pop();self.assertIn('incomplete-observations',final_errors(data,ids))
        data=read(EVIDENCE/'final-browser.json');data['observations'][0]['geometryErrors']=['gap:operator/rocket-art']
        self.assertTrue(final_errors(data,ids))

    def test_historical_boundary_reports_current_source_drift(self):
        freeze=read(ROOT/'openspec/changes/make-launch-site-obvious/evidence/final-freeze.json')
        drift={name for name,expected in freeze['sourceSHA256'].items()
               if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=expected}
        # These retained observations keep their original font/source epoch.
        wiring=read(ROOT/'openspec/changes/audit-all-code-state-memory/evidence/browser-resources/fonts-wiring.json')
        font_changes=set(wiring['controllers'])|set(wiring['html'])
        expected={'prototype/features/lab.js','prototype/marker/lab.js','prototype/layout-data.js'}|set(freeze['sourceSHA256']).intersection(font_changes)
        self.assertEqual(drift,expected)
        font_snapshots=ROOT/wiring['beforeDirectory']
        for name in set(freeze['sourceSHA256']).intersection(font_changes)-{'prototype/features/lab.js','prototype/marker/lab.js'}:
            self.assertEqual(hashlib.sha256((font_snapshots/name).read_bytes()).hexdigest(),freeze['sourceSHA256'][name])
        snapshots=ROOT/'openspec/changes/audit-all-code-state-memory/evidence/browser-resources/before'
        for name in ['prototype/features/lab.js','prototype/marker/lab.js']:
            self.assertEqual(hashlib.sha256((snapshots/name).read_bytes()).hexdigest(),freeze['sourceSHA256'][name])
        self.assertTrue((EVIDENCE/'final-freeze.json').is_file())
        self.assertTrue((EVIDENCE/'visual-review.md').is_file())
        self.assertEqual(read(EVIDENCE/'final-freeze.json')['candidates'],read(ROOT/'prototype/composition/final.json'))

    def test_retained_relay_controls_qualify_export_and_font_acquisition_deltas(self):
        manifest=read(ROOT/'prototype/relay/control-source-compatibility.json')
        controls=read(EVIDENCE/'relay-refinement/browser.json')
        self.assertEqual(set(manifest['sources']),{'prototype/relay/review.js','prototype/relay/index.html'})
        for name,entry in manifest['sources'].items():
            original=(ROOT/entry['originalSource']).read_text()
            current=(ROOT/name).read_text()
            self.assertEqual(hashlib.sha256(original.encode()).hexdigest(),controls['sourceSHA256'][name])
            self.assertEqual(entry['originalSHA256'],controls['sourceSHA256'][name])
            self.assertEqual(hashlib.sha256(current.encode()).hexdigest(),entry['currentSHA256'])
            if name.endswith('.js'):
                def measurement_body(source):
                    body=source[source.index('const $='):source.index("$('#download').onclick=")]
                    font_binding="\n  const fontBytes=await(await fetch('../fonts/required.js',{cache:'no-store'})).arrayBuffer();\n  sourceSHA256['prototype/fonts/required.js']=[...new Uint8Array(await crypto.subtle.digest('SHA-256',fontBytes))].map(value=>value.toString(16).padStart(2,'0')).join('');\n  "
                    return body.replace(font_binding,'')
                self.assertEqual(measurement_body(original),measurement_body(current))
                self.assertIn('await window.SpaceFoxFonts.require(',current)
            else:
                self.assertEqual(current.replace('<script src="../fonts/required.js"></script>',''),original)

    def test_boundary_negative(self):
        data=read(EVIDENCE/'final-browser.json');o=copy.deepcopy(data['observations'][0]);o['verdict']['passed']=False
        data['observations'][0]=o;self.assertTrue(final_errors(data,[c['id'] for c in data['candidates']]))

"""SPDX-License-Identifier: MIT. Saved composition evidence reconciliation."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'openspec/changes/compose-brighter-geography/evidence'

def read(path):
    return json.loads(Path(path).read_text())

def observation_errors(observation, scene):
    expected = {'time': scene['clock'], 'countdown': scene['countdown']['displayLabel']}
    expected.update({k: scene['fixture'][k]['displayLabel'] for k in ['rocket','operator','purpose','site']})
    expected.update({'field'+str(i): f['displayLabel'] for i,f in enumerate(scene['fields'])})
    actual = {t['role']:t['value'] for t in observation['text']}
    errors=[role for role,value in expected.items() if actual.get(role) != value]
    errors.extend('duplicate:'+role for role in expected if sum(t['role']==role for t in observation['text'])!=1)
    return errors

def final_errors(data, final_ids):
    """Re-evaluate retained observations under the current numeric policy.

    This checks the recorded metrics and their joins. A new browser rendering is
    required to establish applicability after a renderer or measurement change.
    """
    errors = []
    try:
        rows = data['observations']
        scenes = {s['id']: s for s in data['scenes']}
        candidates = {c['id']: c for c in data['candidates']}
        controls = {c['id']: c for c in data['controls']}
        baselines = {(o['candidate'], o['scene']): o for o in data['baselineObservations']}
        wanted = {(c, scene) for c in final_ids for scene in scenes}
        wanted_baselines = {(c, scene) for c in controls for scene in scenes}
        if (len(scenes) != len(data['scenes']) or not scenes
                or len(candidates) != len(data['candidates'])
                or set(candidates) != set(final_ids) or len(set(final_ids)) != len(final_ids)
                or len(controls) != len(data['controls'])):
            errors.append('invalid-catalog')
        if ({(o['candidate'], o['scene']) for o in rows} != wanted
                or len(rows) != len(wanted)):
            errors.append('incomplete-observations')
        if set(baselines) != wanted_baselines or len(baselines) != len(data['baselineObservations']):
            errors.append('incomplete-baselines')
        policy = read(ROOT / 'prototype/composition/policy.json')
        if data['policy'] != policy:
            errors.append('policy-mismatch')
        inputs = []
        for observation in rows:
            candidate = candidates[observation['candidate']]
            scene = scenes[observation['scene']]
            baseline = baselines[(candidate['reference'], observation['scene'])]
            coordinate = bool(scene['fixture']['point'])
            if (observation['coordinate'] is not coordinate
                    or baseline['coordinate'] is not coordinate
                    or observation_errors(observation, scene)):
                errors.append(observation['candidate'] + '/' + observation['scene'])
            verdict = observation['verdict']
            if verdict['passed'] is not True or verdict['failures']:
                errors.append(observation['candidate'] + '/' + observation['scene'])
            inputs.append({'observation': observation, 'baseline': baseline})
        # Use the same current evaluator as the browser and distrust saved verdicts.
        script = """
const fs=require('fs'),core=require('./prototype/composition/core.js');
const data=JSON.parse(fs.readFileSync(0,'utf8'));
const verdicts=data.inputs.map(row=>core.evaluate(row.observation,data.policy,row.baseline));
process.stdout.write(JSON.stringify(verdicts));
"""
        result = subprocess.run(
            ['node', '-e', script], cwd=ROOT, input=json.dumps({'policy': policy, 'inputs': inputs}, allow_nan=False),
            text=True, capture_output=True, check=True, timeout=30,
        )
        for observation, verdict in zip(rows, json.loads(result.stdout)):
            if verdict['passed'] is not True or verdict['failures']:
                errors.append(observation['candidate'] + '/' + observation['scene'])
    except (KeyError, TypeError, ValueError, AttributeError):
        errors.append('invalid-observation-data')
    except (OSError, subprocess.SubprocessError):
        errors.append('metric-evaluation-failed')
    return list(dict.fromkeys(errors))

def generation_errors(banks):
    if len(banks) != 3:
        return ['bank-count']
    errors=[];known={'M2-11','M3-21','M2-31','M2-41','M2-51'};seen=set()
    for i,(bank,expected) in enumerate(zip(banks,[18,12,6]),1):
        if len(bank)!=expected:errors.append('count')
        for c in bank:
            signature=json.dumps([c['layout'],c['paint'],c.get('params',{})],sort_keys=True)
            if c['generation']!=i or c['id'] in seen or any(p not in known for p in c['parents']):errors.append('ancestry')
            if signature in seen:errors.append('duplicate')
            seen.update([signature,c['id']])
        known.update(c['id'] for c in bank)
    return errors

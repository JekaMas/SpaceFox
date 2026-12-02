# Read-only composition falsifiers

These probes ran against baseline 341656ee6658d5e363b7521ada3fe74bd6263ae2 through the current pure module entry points. They altered in-memory inputs. The original source and captured JSON remained unchanged. No browser, SDK, network service or paid API was invoked.

## Nonfinite geometry values

Run from the audit worktree.

```sh
node - <<'JS'
const core = require('./prototype/composition/core.js');
const policy = require('./prototype/composition/policy.json');
const observation = {
  coordinate: true,
  map: {
    usableFraction: .2,
    meanLuminance: .15,
    landWaterContrast: 3,
    landFraction: .3,
    panelRetention: 1,
    largestComponent: 1,
    energy: .03
  },
  marker: {gap: 8, inside: true, identity: true},
  text: [{role: 'time', contrast: 4, axisResidual: NaN}]
};
console.log(JSON.stringify({nanAxis: core.evaluate(observation, policy, {map: {energy: .01}})}));
observation.text[0].axisResidual = 0;
observation.marker.gap = NaN;
console.log(JSON.stringify({nanMarkerGap: core.evaluate(observation, policy, {map: {energy: .01}})}));
JS
```

Observed output before repair.

```json
{"nanAxis":{"passed":true,"failures":[],"energyGain":3}}
{"nanMarkerGap":{"passed":true,"failures":[],"energyGain":3}}
```

The archived group51 source bodies are byte-identical to the executed baseline prototype/composition/core.js. JavaScript comparisons against NaN return false, so axisResidual > maximum and marker.gap < minimum both omit their failure. Repair validation must reject nonfinite geometry through the same normal API. Extend the discriminators to positive/negative Infinity, absent values, null, wrong types and finite boundary values according to the actual numeric contract.

## Saved verdict bypasses contradictory recorded metrics

```sh
python3 -B - <<'PY'
import json
from pathlib import Path
from tools.composition_audit import final_errors

path = Path('openspec/changes/compose-brighter-geography/evidence/final-browser.json')
data = json.loads(path.read_bytes())
ids = [candidate['id'] for candidate in json.loads(Path('prototype/composition/final.json').read_bytes())]
print('original_errors', final_errors(data, ids))
for observation in data['observations']:
    observation['map']['usableFraction'] = -100
    observation['map']['meanLuminance'] = -100
    observation['marker'] = {'gap': -100, 'inside': False, 'identity': False}
print('corrupt_metrics_errors', final_errors(data, ids))
print('rows', len(data['observations']))
PY
```

Observed output before repair.

```text
original_errors []
corrupt_metrics_errors []
rows 24
```

The input is the actual captured final-browser.json with 24 observations. The mutation preserves information fields and its saved passed verdict while making the recorded map and marker metrics fail the policy. final_errors checks those saved verdict fields without recomputing the policy. A current proof reader must independently reconcile the recorded metrics, policy, baseline/control identity and complete expected candidate/scene denominator. Original failed and passing browser witnesses retain their original source boundary.

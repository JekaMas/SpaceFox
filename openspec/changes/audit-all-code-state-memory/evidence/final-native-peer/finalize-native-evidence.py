"""Reconcile exact normal selector membership with retained and affected SDK proof."""
from pathlib import Path
import hashlib
import json
from tools.run_runtime_regressions import SELECTORS, PROFILES, validate_runtime_build, parse_runtime_alias_output

root=Path.cwd()
peer=root/'openspec/changes/audit-all-code-state-memory/evidence/final-native-peer'
prior=json.loads((peer/'current-reconciled/reconciled-result.json').read_text())
new=Path('/Users/jekamas/.codex/tmp/spacefox-native-peer-stored-shapes4-023-20261203')
mandatory=Path('/Users/jekamas/.codex/tmp/spacefox-native-peer-mandatory-loads2-023-20261203')
affected=('nativeInputFuzzBatch','countdownAffectedBatch','generatedSourceSwitch','realAppResourceEntryAndRecovery')
font='realFontAndColdLowFailuresRecover'
rows={(r['profile'],r['selector']):r for r in prior['observations']}
assert len(rows)==204 and prior['status']=='GREEN'
for profile in PROFILES:
    folder=new/profile
    build=json.loads((folder/'build.json').read_text())
    validate_runtime_build(root,folder,profile,build)
    observed=json.loads((folder/'result.json').read_text())
    raw=folder/'run/native-tests.log'
    parsed=parse_runtime_alias_output(raw.read_text(),observed['raw_exit_code'],affected)
    assert parsed['status']=='passed' and parsed['observed_count']==4
    for selector in affected:
        rows[profile,selector]={'profile':profile,'selector':selector,'status':'passed',
            'sourceScope':'Current0.2.23/60ab14d1 exact compiled native owner/test inputs, direct affected SDK observation.',
            'packageSha256':build['package_sha256'],'log':str(raw),
            'observation':'final-native-peer/stored-shapes-green/'+profile+'/result.json'}
    folder=mandatory/profile
    build=json.loads((folder/'build.json').read_text())
    observed=json.loads((folder/'result.json').read_text())
    raw=folder/'run/native-tests.log'
    parsed=parse_runtime_alias_output(raw.read_text(),observed['raw_exit_code'],(font,))
    assert parsed['status']=='passed'
    rows[profile,font]={'profile':profile,'selector':font,'status':'passed',
        'sourceScope':'Exact extended resource-test source and unchanged actual renderer/font/resource production dependencies. Subsequent typed snapshot guards preserve its valid fixture inputs.',
        'packageSha256':build['package_sha256'],'log':str(raw),
        'observation':'final-native-peer/mandatory-loads-green/'+profile+'/result.json'}
expected={(p,s) for p in PROFILES for s in SELECTORS}
assert set(rows)==expected
retained=[]
for key,row in rows.items():
    if key[1] not in affected+(font,):
        row['currentApplicability']='Native typed snapshot delta only adds pre-use envelope/numeric/optional-point guards. Recorded valid publisher fixtures retain values/conversions. NativeVersion changes release/log identity. Added shape controls run only inside replaced nativeInputFuzzBatch. Extended resource test changes only replaced font selector. Host finite numeric parser/admission changes are outside compiled native behavior. Original source/program/result remains its authoritative scope.'
        retained.append(key)
report={'schema':1,'status':'GREEN','scope':'Independent final native software acceptance over exact maintained normal selector set and current-source applicability.',
    'version':'0.2.23','nativeId':'60ab14d1','profiles':list(PROFILES),'selectors':list(SELECTORS),
    'selectorCountPerProfile':102,'observationCount':204,'retainedObservations':len(retained),
    'directAffectedCurrentObservations':8,'extendedResourceObservations':2,
    'normalEntry':'tools.run_runtime_regressions exact selector inventory and generated per-selector aliases, maintained build/discover/validate/observe/parser functions. Retained normal whole-batch logs plus direct affected observations preserve SDK test boundaries. No new CLI reuse flag.',
    'sourceApplicability':'Each observation retains actual package/log/source scope. Current reconciliation replaces ten observations and retains194 valid domains. Both historical whole-batch REDs remain RED.',
    'sourceArchive':{'path':'openspec/changes/audit-all-code-state-memory/evidence/final-native-peer/current-native-inputs.tar.gz','sha256':hashlib.sha256((peer/'current-native-inputs.tar.gz').read_bytes()).hexdigest()},
    'repairs':['Partial AOD font acquisition cleanup after renderer failure and OFF/wake/hide/stop.',
               'Controlled null native bitmap refusal before getDc, then healthy allocation recovery.',
               'Current stored snapshot envelope/numeric normalization before typed use and optional point projection for packet/saved queue.',
               'Lossless short per-selector aliases avoid measured SDK selector transport truncation while retaining all102 independent tests.',
               'Compiler/native observer process lifetime uses timeout=None on maintained paths, original failures retained.',
               'Current0.2.23 source identity and reviewed locale/source admission retain exact original observations and current deltas.'],
    'resourceCoverage':{'vectorFontDenials':12,'mandatoryLoadDenials':7,'nativeBitmapFailureControls':10,'realAssetReadFailureControls':45,'storedSnapshotCells':12,'packetPointShapes':6,'savedQueuePointShapes':6,'jsonMutations':4864,'rasterMutations':35},
    'hostAdmission':'11current admission cases PASS, two strengthened affected cases PASS for all six original/delta references exported by exact SHA and every missing original/delta refused. Logs admission-provider-controls.log and admission-six-reference-controls.log.',
    'retainedHostControls':'alias-admission-controls.log, process-controls.log and cohort-compiler-control.log retain their exact prior-source scopes. Compiler injected failure/TimeoutExpired/retry control asserts timeout=None.',
    'longCampaigns':'All19prior source-bound owner campaigns retain their domains. The current storage guard valid-input transitions are rechecked through countdownAffectedBatch. No unchanged long replay.',
    'physicalCorrectedWatchAcceptance':'UNOBSERVED',
    'remainingExternalObligations':['Physical corrected FR165/FR165Music behavior and actual OS/hardware effects','Native-speaker locale review and phone settings rendering'],
    'wholeAudit':'Parent-owned source/requirements/DAG reconciliation and final independent acceptance remain separate pending work.',
    'custodyDisclosure':'Earlier private dictionary diagnostic folder lost old generated source/program during reuse. Surviving old logs remain qualified, see native-diagnostics/testing-resume-20261203/custody-note.json. Current exclusive directories retain compiled inputs/programs/raw logs.',
    'settings':'Parent submitted gpt-6.1-sol/high/fork_turns=none. Effective backend/context unexposed. Tool display limits remain. No local/paid model API calls launched. Billing unknown.',
    'observations':[rows[p,s] for p in PROFILES for s in SELECTORS]}
(peer/'final-native-verdict.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({key:report[key] for key in ('status','version','nativeId','observationCount','retainedObservations','directAffectedCurrentObservations','extendedResourceObservations')},indent=2))

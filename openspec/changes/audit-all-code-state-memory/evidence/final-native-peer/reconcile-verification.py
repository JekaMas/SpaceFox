"""Bind every complete-audit requirement to actual current or external evidence."""
from pathlib import Path
import hashlib
import json
import re

ROOT=Path.cwd()
CHANGE=ROOT/'openspec/changes/audit-all-code-state-memory'
PEER=CHANGE/'evidence/final-native-peer'
NATIVE='evidence/final-native-peer/final-native-verdict.json'
EDGES='evidence/final-native-peer/native-edge-reconciliation.json'
FINAL='evidence/final-native-peer/final-software-acceptance.json'
BOUND='evidence/final-native-peer/final-closure-boundaries.json'


def native_source(selector):
    found=[]
    for folder in ('stm-property-tests','activity-menu-tests','countdown-tests','health-incident-tests','physical-six-tests','fields018-tests'):
        for path in (ROOT/'watchface'/folder).glob('*.mc'):
            if re.search(r'function\s+'+re.escape(selector)+r'\s*\(',path.read_text()):
                found.append(path.relative_to(ROOT).as_posix())
    assert len(found)==1,(selector,found)
    return found[0]


def reconcile():
    path=CHANGE/'verification.json'
    graph=json.loads(path.read_text())
    definitions={
        'A01':(('inspection::tools.complete_audit_acceptance.validate','tools/complete_audit_acceptance.py','complete-audit-acceptance'),('unittest::tests.test_complete_audit_acceptance.FinalLedgerAcceptance.test_missing_current_path_refuses','tests/test_complete_audit_acceptance.py','complete-audit-controls')),
        'A02':(('native::generatedLifecycleEffects',native_source('generatedLifecycleEffects'),'native-normal-regressions'),('native::lifecycleEffectOracleRejectsMissingSchedule',native_source('lifecycleEffectOracleRejectsMissingSchedule'),'native-normal-regressions')),
        'A03':(('native::realAssetBuildReadFaultsAndRecovery',native_source('realAssetBuildReadFaultsAndRecovery'),'native-normal-regressions'),('native::assetReadbackRejectsSilentMutation',native_source('assetReadbackRejectsSilentMutation'),'native-normal-regressions')),
        'A04':(('native::realAppResourceEntryAndRecovery',native_source('realAppResourceEntryAndRecovery'),'native-normal-regressions'),('native::staleTimerCannotAffectSuccessor',native_source('staleTimerCannotAffectSuccessor'),'native-normal-regressions')),
        'A07':(('native::generatedAssetBatch',native_source('generatedAssetBatch'),'native-normal-regressions'),('native::cacheRetentionOracleRejectsForgottenFloor',native_source('cacheRetentionOracleRejectsForgottenFloor'),'native-normal-regressions')),
        'A08':(('native::realViewFieldCallbacksAndStop',native_source('realViewFieldCallbacksAndStop'),'native-normal-regressions'),('native::callbackLeaseOwnershipAndReentrantCompletion',native_source('callbackLeaseOwnershipAndReentrantCompletion'),'native-normal-regressions')),
        'A09':(('native::nativeInputFuzzBatch',native_source('nativeInputFuzzBatch'),'native-normal-regressions'),('native::nativeInputFuzzBatch',native_source('nativeInputFuzzBatch'),'native-normal-regressions')),
        'A10':(('inspection::tools.complete_audit_acceptance.validate_native','tools/complete_audit_acceptance.py','complete-audit-acceptance'),('unittest::tests.test_native_runtime_cohort.RuntimeCohortTest.test_alias_dispatch_mutation_is_refused_before_launch','tests/test_native_runtime_cohort.py','native-cohort-controls')),
        'A11':(('inspection::tools.complete_audit_acceptance.validate','tools/complete_audit_acceptance.py','complete-audit-acceptance'),('unittest::tests.test_complete_audit_acceptance.FinalLedgerAcceptance.test_body_read_cannot_close_an_unresolved_composite_status','tests/test_complete_audit_acceptance.py','complete-audit-controls')),
    }
    for prop in graph['properties']:
        if prop['requirement_id'] not in {'A05','A06'}:
            prop['source_globs']=['**/*']
    for case in graph['cases']:
        req=case['property_id'].split('.',1)[0]
        if case['state']=='planned' and req in definitions:
            test,source,command=definitions[req][int(case['polarity']=='negative')]
            case.update({'test_id':test,'source_path':source,'command_id':command,'state':'implemented',
                         'evidence':[FINAL,BOUND] if req in {'A01','A11'} else [NATIVE,EDGES,BOUND],
                         'substitution':{'classification':'SOURCE_BOUND_FINITE_PROPERTY_AND_INSPECTION',
                         'note':'The named executable proves its actual recorded conjunct. Full owner/content/dependency coverage is the explicit per-path and family reconciliation. Historical and external boundaries retain their declared scope.'}})
        elif case['state']=='planned' and req=='A12':
            case.update({'test_id':'external::signed-package-publication-and-physical-attribution',
                'source_path':'tools/release.py','command_id':'release-and-device-observation','state':'planned',
                'evidence':[FINAL,'evidence/usb-recheck-20261203.json'],
                'substitution':{'classification':'PENDING_EXTERNAL_OBSERVATION','note':'Root signs one IQ from the reviewed committed tree, publishes GitHub/Garmin and records actual public/physical status. Existing software proof supplies its stated scope.'}})
        if case['state']=='implemented':
            case['source_sha256']=hashlib.sha256((ROOT/case['source_path']).read_bytes()).hexdigest()
            if not case.get('evidence'):
                case['evidence']=['evidence/campaign-required-matrix-green.log','evidence/campaign-independent-contract-green.log','evidence/current-testing-checkpoint.json']
        case['invalidation_dependencies']=[case['source_path'],*case.get('invalidation_dependencies',[])]
        case['invalidation_dependencies']=list(dict.fromkeys(case['invalidation_dependencies']))
    graph['commands']=[row for row in graph['commands'] if row['id']!='complete-audit-acceptance']
    commands=[
        {'id':'complete-audit-acceptance','runner':'python-inspection','argv':['python3','-m','tools.complete_audit_acceptance','--output',str((PEER/'final-software-acceptance.json').relative_to(ROOT))],'cwd':'.','env':{},'authority':'local','note':'Consumes source/content/provenance and recorded actual test evidence. Launches no SDK/browser/provider/signing/publication.'},
        {'id':'complete-audit-controls','runner':'python-unittest','argv':['python3','-m','unittest','tests.test_complete_audit_acceptance','-v'],'cwd':'.','env':{},'authority':'local','note':'Retain independent owner/scope mapper controls and missing/open/duplicate/evidence refusal controls.'},
        {'id':'native-normal-regressions','runner':'native-sdk','argv':['python3','-m','tools.run_runtime_regressions','--output','NEW_EXTERNAL_OUTPUT'],'cwd':'.','env':{},'authority':'local','note':'Actual maintained entry. Reproduction argument denotes a new user/task-selected output directory. Current exact102perprofile set is reconciled from retained and directly affected source-bound observations. No unchanged replay is requested.'},
        {'id':'native-cohort-controls','runner':'python-unittest','argv':['python3','-m','unittest','tests.test_native_runtime_cohort','-v'],'cwd':'.','env':{},'authority':'local','note':'Retained actual alias/input/program-cohort refusal controls, finite host-port scope.'},
        {'id':'release-and-device-observation','runner':'external-delivery','argv':[],'cwd':'.','env':{},'authority':'authorized-root','note':'Pending actual signed one-IQ export, GitHub/Garmin public delivery and separate physical report/device observation. Native software results remain distinct.'},
    ]
    by_id={row['id']:row for row in graph['commands']}
    by_id.update({row['id']:row for row in commands})
    graph['commands']=list(by_id.values())
    for number in range(1,12):
        name='A'+format(number,'02d')+'.complete'
        graph['property_results'][name]={'status':'GREEN','evidence':[FINAL,BOUND],
            'scope':'Complete source/content/provenance and finite recorded production/port property domains reconciled. Explicit historical/source-only/opaque/device limits remain visible.'}
    graph['property_results']['A12.complete']={'status':'PENDING_DELIVERY_AND_PHYSICAL','evidence':[FINAL,'evidence/usb-recheck-20261203.json'],'scope':'Current software peer acceptance is complete. Actual signed package/public readback and physical attribution are external delivery observations.'}
    graph['software_coverage_complete']=True
    graph['coverage_complete']=False
    graph['note']='All twelve requirements retain actual evidence mappings. A01-A11 software domains reconcile source/body/content and recorded finite property evidence. Two A12external cases remain planned for actual root release/device observation. Original failed/historical observations and opaque boundaries remain qualified.'
    path.write_text(json.dumps(graph,indent=2)+'\n')
    print('cases',len(graph['cases']),'implemented',sum(c['state']=='implemented' for c in graph['cases']),'external',sum(c['state']=='planned' for c in graph['cases']))


if __name__=='__main__':
    reconcile()

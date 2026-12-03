"""Reconcile the current named native set after one reviewed test assertion delta."""
import hashlib,json,pathlib,re,sys,tarfile
from tools.build_watchface import build,discover,native_build_inputs,retained_compile_inputs
from tools.native_test_cohort import validate_cohort
from tools.run_runtime_regressions import SELECTORS,runtime_aliases,parse_runtime_output,parse_runtime_alias_output,validate_runtime_build
root=pathlib.Path.cwd(); evidence=root/'openspec/changes/audit-all-code-state-memory/evidence/final-native-peer'
prior=pathlib.Path('/Users/jekamas/.codex/tmp/spacefox-native-peer-normal-alias-023-20261203/fr165')
output=pathlib.Path(sys.argv[1]).resolve();output.mkdir(parents=True,exist_ok=False)
old=json.loads((prior/'build.json').read_text());before=native_build_inputs(root,tests=True,test_scope='runtime')
changed={name for name in set(before)|set(old['input_hashes']) if before.get(name)!=old['input_hashes'].get(name)}
assert changed=={'watchface/activity-menu-tests/MenuTests.mc'},changed
impact=json.loads((evidence/'menu-current-recovery-impact.json').read_text());name=next(iter(changed))
assert impact['beforeSha256']==old['input_hashes'][name] and impact['afterSha256']==before[name]
validate_cohort(prior,{'inputHashes':old['input_hashes'],'generatedInputs':old['generated_inputs'],'package':pathlib.Path(old['package']).name,'packageSha256':old['package_sha256']},old['input_hashes'],retained_compile_inputs(prior))
raw=(prior/'runtime-batch-1/native-tests.log').read_text();prefix,table=raw.split('RESULTS');lines=[s.strip() for s in table.splitlines() if s.strip()]
assert len(lines)==len(SELECTORS)+3 and re.fullmatch(r'Test:\s+Status:',lines[0])
rows=[re.fullmatch(r'(sf\d+)\s+(PASS|FAIL|ERROR)',line).groups() for line in lines[1:1+len(SELECTORS)]]
aliases=runtime_aliases();assert [r[0] for r in rows]==list(aliases)
assert lines[-2:]==['Ran 102 tests','FAILED (passed=101, failed=0, errors=1)']
assert [(alias,status) for alias,status in rows if status!='PASS']==[(runtime_aliases(('menuAffectedBatch',))[0],'ERROR')]
blocks=re.split(r'(?m)(?=^Executing test \w+\.\.\.)',prefix)[1:];assert len(blocks)==102
observations=[]
for original,(alias,status),block in zip(SELECTORS,rows,blocks):
 assert block.startswith('Executing test '+alias+'...')
 if status=='PASS':
  single=block+'\nRESULTS\nTest: Status:\n'+alias+' PASS\nRan 1 test\nPASSED (passed=1, failed=0, errors=0)\n'
  assert parse_runtime_output(single,1,(alias,))['status']=='passed',original
  observations.append({'profile':'fr165','selector':original,'status':'passed','sourceScope':'prior exact compiled source, unchanged by reviewed menuRasterCommitFailure assertion','packageSha256':old['package_sha256'],'log':str(prior/'runtime-batch-1/native-tests.log')})
 else:assert 'menuRasterCommitFailure()' in block and 'ERROR' in block
context=discover(root)
for profile,selected in [('fr165',('menuAffectedBatch',)),('fr165m',SELECTORS)]:
 folder=output/profile;receipt=build(folder,root=root,tests=True,test_scope='runtime',profile=profile)
 validate_runtime_build(root,folder,profile,receipt)
 actual=__import__('tools.run_native_tests',fromlist=['observe_program']).observe_program(receipt['package'],folder/'run',context,runtime_aliases(selected),profile)
 verdict=parse_runtime_alias_output(actual['raw'],actual['raw_exit_code'],selected)
 validate_runtime_build(root,folder,profile,receipt)
 (folder/'result.json').write_text(json.dumps({**verdict,'command':actual['command'],'selectedOriginalNames':selected},indent=2)+'\n')
 assert verdict['status']=='passed',(profile,verdict)
 observations.extend({'profile':profile,'selector':selector,'status':'passed','sourceScope':'current exact compiled source','packageSha256':receipt['package_sha256'],'log':str(folder/'run/native-tests.log')} for selector in selected)
assert {(r['profile'],r['selector']) for r in observations}=={(p,n) for p in ('fr165','fr165m') for n in SELECTORS}
assert len(observations)==204 and native_build_inputs(root,tests=True,test_scope='runtime')==before
with tarfile.open(output/'current-inputs.tar.gz','w:gz') as archive:
 for path in before:archive.add(root/path,arcname=path)
result={'schema':1,'status':'GREEN','version':'0.2.23','nativeId':'72115ae2','selectorCountPerProfile':102,'observationCount':204,'observations':observations,'retainedWholeBatchStatus':'RED, preserved unchanged','changedInputs':impact,'currentInputHashes':before,'proofBoundary':'Reconciled current exact SDK set. 101 FR165 individual passes retain original exact compiled bytes under one reviewed nondependent assertion delta. Current affected FR165 selector and all102 FR165Music selectors observed. Physical device acceptance unobserved.'}
(output/'reconciled-result.json').write_text(json.dumps(result,indent=2)+'\n');print('GREEN reconciled204exact native observations',flush=True)

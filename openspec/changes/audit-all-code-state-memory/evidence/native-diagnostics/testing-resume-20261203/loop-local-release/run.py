import json,hashlib,subprocess,sys,time
from pathlib import Path
root=Path('/Users/jekamas/projects/SpaceFox-worktrees/fr165m-store31-complete-audit-20261202');sys.path.insert(0,str(root))
from tools.build_watchface import native_build_inputs
from tools.run_native_tests import parse_output
out=Path(__file__).parent;prior=Path('/Users/jekamas/.codex/tmp/spacefox-store31-fresh-store-isolation')
for name in ['manifest.xml','test.jungle']:(out/name).write_text((prior/name).read_text().replace(str(prior),str(out)))
(out/'test.jungle').write_text((out/'test.jungle').read_text().replace(str(root/'watchface/source'),str(out/'source-copy')))
command=[arg.replace(str(prior),str(out)) for arg in json.loads((prior/'build.json').read_text())['command']]
before=native_build_inputs(root,tests=True,test_scope='runtime');extra={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (out/'Isolate.mc',out/'manifest.xml',out/'test.jungle')}
extra.update({str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (out/'source-copy').rglob('*.mc')})
result=subprocess.run(command,cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120);(out/'compile.log').write_text(result.stdout)
if result.returncode or before!=native_build_inputs(root,tests=True,test_scope='runtime'):raise RuntimeError('compile failed/source changed')
(out/'build.json').write_text(json.dumps({'command':command,'rawExit':result.returncode,'inputs':before,'diagnosticInputs':extra,'programSha256':hashlib.sha256((out/'tests.prg').read_bytes()).hexdigest(),'scope':'Diagnostic watchface asset lifetime isolation, native release admission remains open.'},indent=2)+'\n')
sdk=Path(command[command.index('-jar')+1]).parent.parent
selectors=('assetReadbackRejectsSilentMutation','assetStorageFaultsRecoverRepeatedly','assetBatchMalformedIndexStateRecovers','freshStoredCleared')
launch=[command[0],'-Dfile.encoding=UTF-8','-classpath',str(sdk/'bin/monkeybrains.jar'),'com.garmin.monkeybrains.monkeydodeux.MonkeyDoDeux','-f',str(out/'tests.prg'),'-d','fr165m','-s',str(sdk/'bin/shell'),'-t',*selectors]
print('Compiled temporary loop-local release copy, observing identical ownership and recovery cases',flush=True)
start=time.monotonic()
try:r=subprocess.run(launch,cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
except subprocess.TimeoutExpired as e:
 raw=e.stdout or b'';(out/'native.log').write_bytes(raw.encode() if isinstance(raw,str) else raw);(out/'timeout.json').write_text(json.dumps({'seconds':120,'command':launch})+'\n');raise
(out/'native.log').write_text(r.stdout);d=parse_output(r.stdout,r.returncode,selectors);d.update(elapsedSeconds=time.monotonic()-start,sourceStable=before==native_build_inputs(root,tests=True,test_scope='runtime'));(out/'result.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d))

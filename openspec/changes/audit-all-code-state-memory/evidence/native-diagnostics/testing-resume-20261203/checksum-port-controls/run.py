import concurrent.futures,hashlib,json,subprocess,sys,time,os
from pathlib import Path
root=Path('/Users/jekamas/projects/SpaceFox-worktrees/fr165m-store31-complete-audit-20261202');sys.path.insert(0,str(root))
from tools.build_watchface import native_build_inputs
from tools.run_native_tests import parse_output
out=Path(__file__).parent
original=Path('/Users/jekamas/.codex/tmp/spacefox-store31-fresh-store-isolation')
template=json.loads((original/'build.json').read_text())['command']
before=native_build_inputs(root,tests=True,test_scope='runtime')
def inputs(folder):
 return {str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [folder/'Isolate.mc',folder/'manifest.xml',folder/'test.jungle',*sorted((folder/'source-copy').rglob('*.mc'))]}
def compile_variant(name):
 folder=out/name;bound=inputs(folder);cmd=[s.replace(str(original),str(folder)) for s in template]
 r=subprocess.run(cmd,cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
 (folder/'compile.log').write_text(r.stdout)
 receipt={'command':cmd,'exit':r.returncode,'originalInputs':before,'diagnosticInputs':bound,'scope':'Known-valid ASCII fixture, checksum-service substitution for lifetime diagnosis only. Original full-checksum failure and complete acceptance remain open.'}
 (folder/'build.json').write_text(json.dumps(receipt,indent=2)+'\n')
 if r.returncode or inputs(folder)!=bound or native_build_inputs(root,tests=True,test_scope='runtime')!=before:raise RuntimeError('compile failure or source change '+name)
 receipt['programSha256']=hashlib.sha256((folder/'tests.prg').read_bytes()).hexdigest();(folder/'build.json').write_text(json.dumps(receipt,indent=2)+'\n');return name
names=('read-port','write-port','both-ports')
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 for result in pool.map(compile_variant,names):print('compiled '+result,flush=True)
sdk=Path(template[template.index('-jar')+1]).parent.parent
simulator=sdk/'bin/ConnectIQ.app/Contents/MacOS/simulator'
results=[]
for name in names:
 folder=out/name
 log=(folder/'simulator.log').open('w');sim=subprocess.Popen([str(simulator)],stdout=log,stderr=subprocess.STDOUT)
 (folder/'simulator-owner.json').write_text(json.dumps({'pid':sim.pid,'path':str(simulator)})+'\n')
 # Startup is bounded through the official launcher; a missing result halts the batch.
 time.sleep(2)
 cmd=[template[0],'-Dfile.encoding=UTF-8','-classpath',str(sdk/'bin/monkeybrains.jar'),'com.garmin.monkeybrains.monkeydodeux.MonkeyDoDeux','-f',str(folder/'tests.prg'),'-d','fr165m','-s',str(sdk/'bin/shell'),'-t','freshStoredCleared']
 start=time.monotonic()
 with (folder/'native.log').open('w') as stream:
  process=subprocess.Popen(cmd,cwd=folder,stdout=stream,stderr=subprocess.STDOUT)
  (folder/'active-observation.json').write_text(json.dumps({'pid':process.pid,'command':cmd,'simulatorPid':sim.pid,'timeout':'none; observation remains attached until terminal SDK output'})+'\n')
  print('observing '+name+' pid='+str(process.pid),flush=True)
  code=process.wait()
 raw=(folder/'native.log').read_text();parsed=parse_output(raw,code,('freshStoredCleared',));parsed.update(name=name,elapsedSeconds=time.monotonic()-start,sourceStable=before==native_build_inputs(root,tests=True,test_scope='runtime'),diagnosticSourceStable=inputs(folder)==json.loads((folder/'build.json').read_text())['diagnosticInputs'])
 (folder/'result.json').write_text(json.dumps(parsed,indent=2)+'\n');results.append(parsed);(out/'progress.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(parsed),flush=True)
 if 'RESULTS' not in raw or 'Ran 1 test' not in raw:
  raise RuntimeError('incomplete observation, simulator retained live for diagnosis '+name)
 sim.terminate();sim.wait(timeout=20);log.close()
(out/'summary.json').write_text(json.dumps(results,indent=2)+'\n')

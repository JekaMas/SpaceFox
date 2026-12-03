import hashlib,json,subprocess,sys,time
from pathlib import Path
out=Path(__file__).parent
root=Path("/Users/jekamas/projects/SpaceFox-worktrees/fr165m-store31-complete-audit-20261202")
sys.path.insert(0,str(root))
from tools.build_watchface import native_build_inputs
from tools.run_native_tests import parse_output
config=json.loads((out/"setup.json").read_text());before=native_build_inputs(root,tests=True,test_scope="runtime")
cmd=[s.replace(config["original"],str(out)) for s in config["command"]]
p=subprocess.run(cmd,cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/"compile.log").write_text(p.stdout)
receipt={"command":cmd,"rawExit":p.returncode,"productionInputs":before,"diagnosticInputs":{n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in ["manifest.xml","test.jungle","Isolate.mc"]},"scope":"Exact current native immutable writer, fresh fake storage; prefix cardinality and payload kind isolate accumulation. Diagnostic release admission remains open."}
if p.returncode:raise RuntimeError("compile failed")
receipt["programSha256"]=hashlib.sha256((out/"tests.prg").read_bytes()).hexdigest();(out/"build.json").write_text(json.dumps(receipt,indent=2)+"\n")
sdk=Path(cmd[cmd.index("-jar")+1]).parent.parent;exe=sdk/"bin/ConnectIQ.app/Contents/MacOS/simulator"
stream=(out/"simulator.log").open("w");sim=subprocess.Popen([str(exe)],stdout=stream,stderr=subprocess.STDOUT);time.sleep(2)
selectors=("singleCatalogWriteLifetimes","singleTransferWriteLifetimes","twoObjectWriteLifetimes","stringWeakReferenceKind")
launch=[cmd[0],"-Dfile.encoding=UTF-8","-classpath",str(sdk/"bin/monkeybrains.jar"),"com.garmin.monkeybrains.monkeydodeux.MonkeyDoDeux","-f",str(out/"tests.prg"),"-d","fr165m","-s",str(sdk/"bin/shell"),"-t",*selectors]
start=time.monotonic();p=subprocess.Popen(launch,cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1);(out/"active-observation.json").write_text(json.dumps({"pid":p.pid,"simulatorPid":sim.pid,"command":launch,"timeout":"none"})+"\n");print("compiled; observing write prefixes",flush=True)
lines=[]
with (out/"native.log").open("w") as log:
 for line in p.stdout:log.write(line);log.flush();lines.append(line)
code=p.wait();raw="".join(lines);result=parse_output(raw,code,selectors);result.update(elapsedSeconds=time.monotonic()-start,sourceStable=before==native_build_inputs(root,tests=True,test_scope="runtime"));(out/"result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result),flush=True)
if "RESULTS" not in raw or "Ran 4 test" not in raw:raise RuntimeError("incomplete terminal result; leave simulator live")
sim.terminate();sim.wait();stream.close()

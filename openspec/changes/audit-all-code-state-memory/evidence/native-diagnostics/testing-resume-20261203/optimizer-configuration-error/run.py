import concurrent.futures,hashlib,json,subprocess,sys,time
from pathlib import Path
out=Path(__file__).parent
root=Path("/Users/jekamas/projects/SpaceFox-worktrees/fr165m-store31-complete-audit-20261202")
sys.path.insert(0,str(root))
from tools.build_watchface import native_build_inputs
from tools.run_native_tests import parse_output
config=json.loads((out/"setup.json").read_text());before=native_build_inputs(root,tests=True,test_scope="runtime")
def compile_one(level):
 d=out/("O"+level);cmd=[s.replace(config["original"],str(d)) for s in config["command"]];cmd=["-O"+level if s=="-O2" else s for s in cmd]
 p=subprocess.run(cmd,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(d/"compile.log").write_text(p.stdout)
 receipt={"command":cmd,"rawExit":p.returncode,"productionInputs":before,"diagnosticInputs":{n:hashlib.sha256((d/n).read_bytes()).hexdigest() for n in ["manifest.xml","test.jungle","Isolate.mc"]},"scope":config["scope"]}
 (d/"build.json").write_text(json.dumps(receipt,indent=2)+"\n")
 if p.returncode:raise RuntimeError("compile failed O"+level)
 receipt["programSha256"]=hashlib.sha256((d/"tests.prg").read_bytes()).hexdigest();(d/"build.json").write_text(json.dumps(receipt,indent=2)+"\n");print("compiled O"+level,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(compile_one,["0","1"]))
template=config["command"];sdk=Path(template[template.index("-jar")+1]).parent.parent;exe=sdk/"bin/ConnectIQ.app/Contents/MacOS/simulator"
for level in ["0","1"]:
 d=out/("O"+level);stream=(d/"simulator.log").open("w");sim=subprocess.Popen([str(exe)],stdout=stream,stderr=subprocess.STDOUT);time.sleep(2)
 cmd=[template[0],"-Dfile.encoding=UTF-8","-classpath",str(sdk/"bin/monkeybrains.jar"),"com.garmin.monkeybrains.monkeydodeux.MonkeyDoDeux","-f",str(d/"tests.prg"),"-d","fr165m","-s",str(sdk/"bin/shell"),"-t","freshStoredCleared"]
 start=time.monotonic();p=subprocess.Popen(cmd,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1);(d/"active-observation.json").write_text(json.dumps({"pid":p.pid,"simulatorPid":sim.pid,"command":cmd,"timeout":"none"})+"\n");print("observing O"+level,flush=True)
 lines=[]
 with (d/"native.log").open("w") as log:
  for line in p.stdout:log.write(line);log.flush();lines.append(line)
 code=p.wait();raw="".join(lines);result=parse_output(raw,code,("freshStoredCleared",));result.update(elapsedSeconds=time.monotonic()-start,sourceStable=before==native_build_inputs(root,tests=True,test_scope="runtime"));(d/"result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result),flush=True)
 if "RESULTS" not in raw or "Ran 1 test" not in raw:raise RuntimeError("incomplete terminal result; leave simulator live")
 sim.terminate();sim.wait();stream.close()

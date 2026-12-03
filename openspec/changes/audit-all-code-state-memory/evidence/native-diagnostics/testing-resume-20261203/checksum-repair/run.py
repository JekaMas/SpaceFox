import concurrent.futures,hashlib,json,subprocess,sys,time
from pathlib import Path
out=Path(__file__).parent
root=Path("/Users/jekamas/projects/SpaceFox-worktrees/fr165m-store31-complete-audit-20261202")
sys.path.insert(0,str(root))
from tools.build_watchface import native_build_inputs
from tools.run_native_tests import parse_output
before=native_build_inputs(root,tests=True,test_scope="runtime")
names=["allocation-mutant","fr165","fr165m"]
def compile_one(name):
 d=out/name;config=json.loads((d/"setup.json").read_text());cmd=config["command"]
 p=subprocess.run(cmd,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(d/"compile.log").write_text(p.stdout)
 receipt={"command":cmd,"rawExit":p.returncode,"productionInputs":before,"diagnosticInputs":{str(p.relative_to(d)):hashlib.sha256(p.read_bytes()).hexdigest() for p in d.rglob("*") if p.is_file() and p.suffix in [".mc",".jungle",".xml"] and "gen" not in p.parts and not p.name.endswith(".debug.xml")},"scope":"Current permanent checksum-resource repair tests. Allocation mutant must be rejected. Direct SDK diagnostic source admission remains explicitly open. Temporary copies do not close final source admission."}
 if p.returncode:raise RuntimeError("compile failed "+name)
 receipt["programSha256"]=hashlib.sha256((d/"tests.prg").read_bytes()).hexdigest();(d/"build.json").write_text(json.dumps(receipt,indent=2)+"\n");print("compiled "+name,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(compile_one,names))
print("waiting for sequential simulator slot",flush=True)
while not (out/"START-OBSERVATION").exists():time.sleep(1)
for name in names:
 d=out/name;config=json.loads((d/"setup.json").read_text());template=config["command"];sdk=Path(template[template.index("-jar")+1]).parent.parent;exe=sdk/"bin/ConnectIQ.app/Contents/MacOS/simulator"
 stream=(d/"simulator.log").open("w");sim=subprocess.Popen([str(exe)],stdout=stream,stderr=subprocess.STDOUT);time.sleep(2)
 selectors=tuple(config["selectors"]);cmd=[template[0],"-Dfile.encoding=UTF-8","-classpath",str(sdk/"bin/monkeybrains.jar"),"com.garmin.monkeybrains.monkeydodeux.MonkeyDoDeux","-f",str(d/"tests.prg"),"-d",config["profile"],"-s",str(sdk/"bin/shell"),"-t",*selectors]
 start=time.monotonic();p=subprocess.Popen(cmd,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1);(d/"active-observation.json").write_text(json.dumps({"pid":p.pid,"simulatorPid":sim.pid,"command":cmd,"timeout":"none"})+"\n");print("observing "+name,flush=True)
 lines=[]
 with (d/"native.log").open("w") as log:
  for line in p.stdout:log.write(line);log.flush();lines.append(line)
 code=p.wait();raw="".join(lines);result=parse_output(raw,code,selectors);result.update(elapsedSeconds=time.monotonic()-start,sourceStable=before==native_build_inputs(root,tests=True,test_scope="runtime"));(d/"result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result),flush=True)
 if "RESULTS" not in raw or ("Ran "+str(len(selectors))+" test") not in raw:raise RuntimeError("incomplete terminal result; leave simulator live")
 sim.terminate();sim.wait();stream.close()

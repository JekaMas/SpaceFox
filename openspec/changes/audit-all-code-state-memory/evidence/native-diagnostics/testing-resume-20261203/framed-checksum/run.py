import hashlib,json,re,subprocess,sys,time
from pathlib import Path
out=Path(__file__).parent
root=Path("/Users/jekamas/projects/SpaceFox-worktrees/fr165m-store31-complete-audit-20261202")
sys.path.insert(0,str(root))
from tools.build_watchface import native_build_inputs
config=json.loads((out/"setup.json").read_text());before=native_build_inputs(root,tests=False)
manifest=(out/"manifest.xml").read_text()
if "1db9308900d745f181a7fe73e3617cb4" not in manifest:raise RuntimeError("disposable probe UUID mismatch")
cmd=config["command"]
p=subprocess.run(cmd,cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/"compile.log").write_text(p.stdout)
receipt={"command":cmd,"rawExit":p.returncode,"productionInputs":before,"diagnosticInputs":{n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in ["manifest.xml","budget.jungle","Budget.mc"]},"scope":config["scope"]}
if p.returncode:raise RuntimeError("compile failed")
receipt["programSha256"]=hashlib.sha256((out/"Budget.prg").read_bytes()).hexdigest();(out/"build.json").write_text(json.dumps(receipt,indent=2)+"\n")
sdk=Path(cmd[cmd.index("-jar")+1]).parent.parent;exe=sdk/"bin/ConnectIQ.app/Contents/MacOS/simulator"
stream=(out/"simulator.log").open("w");sim=subprocess.Popen([str(exe)],stdout=stream,stderr=subprocess.STDOUT);time.sleep(2)
launch=[cmd[0],"-Dfile.encoding=UTF-8","-classpath",str(sdk/"bin/monkeybrains.jar"),"com.garmin.monkeybrains.monkeydodeux.MonkeyDoDeux","-f",str(out/"Budget.prg"),"-d","fr165m","-s",str(sdk/"bin/shell")]
start=time.monotonic();p=subprocess.Popen(launch,cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1);(out/"active-observation.json").write_text(json.dumps({"pid":p.pid,"simulatorPid":sim.pid,"command":launch,"timeout":"none"})+"\n");print("compiled; observing ordinary real-Storage frame benchmark",flush=True)
done=None;fatal=False;terminal=False
with (out/"native.log").open("w") as log:
 for line in p.stdout:
  log.write(line);log.flush()
  if "FRAMED_STORAGE_PROGRESS" in line:print(line.strip(),flush=True)
  found=re.search(r"FRAMED_STORAGE_DONE cycles=(\d+) frames=(\d+) peak=(\d+) released=(\d+)",line)
  if found:done=tuple(map(int,found.groups()));terminal=True;break
  if "FRAMED_STORAGE_FAILED" in line or line.strip().startswith("Error:"):fatal=True;terminal=True;break
result={"status":"passed" if done and done[0]==16000 and done[1]>=800 and done[2]<=131072 and not fatal else "failed","completion":done,"fatal":fatal,"scope":config["scope"],"sourceStable":before==native_build_inputs(root,tests=False),"elapsedSeconds":time.monotonic()-start}
if terminal:
 sim.terminate();sim.wait()
 if p.poll() is None:p.terminate()
 p.wait()
result["rawExit"]=p.poll();(out/"result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result),flush=True)
if not terminal:raise RuntimeError("incomplete terminal result; leave simulator live")
stream.close()

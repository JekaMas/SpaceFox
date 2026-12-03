"""Directly invalidated selector on both profiles through maintained native tools."""
import pathlib,json,hashlib,sys
from tools.build_watchface import build,discover,native_build_inputs
from tools.run_runtime_regressions import runtime_aliases,parse_runtime_alias_output,validate_runtime_build
from tools.run_native_tests import observe_program
root=pathlib.Path.cwd();out=pathlib.Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
selected=('realFontAndColdLowFailuresRecover',);before=native_build_inputs(root,tests=True,test_scope='runtime');context=discover(root);rows=[]
for profile in ('fr165','fr165m'):
 folder=out/profile;receipt=build(folder,root=root,tests=True,test_scope='runtime',profile=profile);validate_runtime_build(root,folder,profile,receipt)
 actual=observe_program(receipt['package'],folder/'run',context,runtime_aliases(selected),profile);parsed=parse_runtime_alias_output(actual['raw'],actual['raw_exit_code'],selected);validate_runtime_build(root,folder,profile,receipt)
 row={'profile':profile,**parsed,'build':receipt,'command':actual['command'],'scope':'Current directly affected mandatory/vector/LOW resource acquisition refusal and recovery selector'};(folder/'result.json').write_text(json.dumps(row,indent=2)+'\n');rows.append(row);assert parsed['status']=='passed',profile
assert before==native_build_inputs(root,tests=True,test_scope='runtime');(out/'result.json').write_text(json.dumps({'status':'GREEN','observations':rows,'sourceStable':True},indent=2)+'\n');print('GREEN mandatory resource denial both profiles')

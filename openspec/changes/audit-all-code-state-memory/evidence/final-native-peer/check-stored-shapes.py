"""Finite accidental native stored-cell discriminator through maintained SDK tools."""
import pathlib,json,sys
from tools.build_watchface import build,discover
from tools.run_runtime_regressions import validate_runtime_build,parse_runtime_alias_output,runtime_aliases
from tools.run_native_tests import observe_program
root=pathlib.Path.cwd();out=pathlib.Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
selected=('nativeInputFuzzBatch','countdownAffectedBatch','generatedSourceSwitch','realAppResourceEntryAndRecovery')
results=[]
for profile in ('fr165','fr165m'):
    folder=out/profile
    receipt=build(folder,root=root,tests=True,test_scope='runtime',profile=profile)
    validate_runtime_build(root,folder,profile,receipt)
    actual=observe_program(receipt['package'],folder/'run',discover(root),runtime_aliases(selected),profile)
    parsed=parse_runtime_alias_output(actual['raw'],actual['raw_exit_code'],selected)
    validate_runtime_build(root,folder,profile,receipt)
    result={**parsed,'profile':profile,'build':receipt,'command':actual['command'],'scope':'finite current-format accidental stored-cell mutations plus affected storage/queue/service/source/app owners; disposable test UUID'}
    (folder/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    results.append(result)
    print(profile,parsed['status'],flush=True)
    if parsed['status']!='passed':
        break
(out/'result.json').write_text(json.dumps({'status':'passed' if len(results)==2 and all(r['status']=='passed' for r in results) else 'failed','profiles':results},indent=2)+'\n')

"""Focused SDK counterexamples. Final acceptance uses run_runtime_regressions."""
import json, os, pathlib, subprocess, sys, tarfile, xml.etree.ElementTree as ET
from tools.build_watchface import discover, native_build_inputs, capture_compile_inputs
from tools.run_runtime_regressions import parse_runtime_output
from tools.run_native_tests import observe_program
root=pathlib.Path.cwd(); out=pathlib.Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
context=discover(root); profile='fr165m'; selectors=tuple(sys.argv[2:])
tree=ET.parse(root/'watchface/manifest.xml'); app=tree.getroot().find('{http://www.garmin.com/xml/connectiq}application');app.set('id',context['lock']['test_uuid']);app.set('entry','PbtApp');tree.write(out/'manifest.xml',encoding='utf-8',xml_declaration=True)
from tools.build_watchface import RUNTIME_TEST_DIRECTORIES,RUNTIME_RESOURCE_DIRECTORIES
sources=[root/'watchface/source']+[root/'watchface'/p for p in RUNTIME_TEST_DIRECTORIES]
resources=[root/'watchface/resources']+[root/'watchface'/p/'resources' for p in RUNTIME_RESOURCE_DIRECTORIES]
(out/'monkey.jungle').write_text('project.manifest = '+str(out/'manifest.xml')+'\nbase.sourcePath = '+';'.join(map(str,sources))+'\nbase.resourcePath = '+';'.join(map(str,resources))+'\n')
inputs=native_build_inputs(root,tests=True,test_scope='runtime');(out/'input-hashes.json').write_text(json.dumps(inputs,indent=2)+'\n')
with tarfile.open(out/'inputs.tar.gz','w:gz') as archive:
 for path in inputs:archive.add(root/path,arcname=path)
package=out/'tests.prg';command=[str(context['java']),'-Dfile.encoding=UTF-8','-jar',str(context['compiler']),'-f',str(out/'monkey.jungle'),'-d',profile,'-o',str(package),'-y',str(context['key']),*context['lock']['compiler_options'],'--unit-test']
(out/'command.json').write_text(json.dumps({'compiler':command,'profile':profile,'selectors':selectors,'process_timeout':None,'scope':'focused diagnostic counterexample, current admission deliberately stale; final normal entry still required'},indent=2)+'\n')
result=subprocess.run(command,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(out/'compile.log').write_text(result.stdout)
if result.returncode:print('compile failed',out);sys.exit(result.returncode)
actual=observe_program(str(package),out/'run',context,selectors,profile);parsed=parse_runtime_output(actual['raw'],actual['raw_exit_code'],selectors);(out/'result.json').write_text(json.dumps({**parsed,'command':actual['command']},indent=2)+'\n');print(parsed['status'],out)

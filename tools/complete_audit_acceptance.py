"""Validate complete-audit source/evidence reconciliation without replaying tests."""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile

ROOT=Path(__file__).resolve().parents[1]
CHANGE=Path('openspec/changes/audit-all-code-state-memory')
EVIDENCE=CHANGE/'evidence'


def require(condition,reason):
    if not condition:
        raise ValueError(reason)


def current_paths(root):
    result=subprocess.run(['git','ls-files','--cached','--others','--exclude-standard','-z'],
                          cwd=root,capture_output=True,check=True)
    return {name for name in result.stdout.decode().split('\0') if name and (root/name).is_file()}


def validate_inventory(rows,expected):
    names=[row['path'] for row in rows]
    require(len(names)==len(set(names)),'duplicate ledger path')
    require(expected<=set(names),'current paths missing from ledger: '+str(sorted(expected-set(names))))
    for row in rows:
        require(bool(row.get('acceptance_disposition')),'missing per-path disposition: '+row['path'])
        require(bool(row.get('closure_evidence')),'missing per-path evidence: '+row['path'])
        require('OPEN' not in row['status'] and 'PENDING' not in row['status'],
                'unresolved composite ledger status: '+row['path'])


def native_input_bindings(root):
    """Authenticate current native inputs against the recorded SDK source archive."""
    from tools.build_watchface import native_build_inputs
    verdict=json.loads((root/EVIDENCE/'final-native-peer/final-native-verdict.json').read_text())
    reference=verdict['sourceArchive']
    name=Path(reference['path'])
    require(not name.is_absolute() and '..' not in name.parts,'unsafe native source archive')
    path=root/name
    require(hashlib.sha256(path.read_bytes()).hexdigest()==reference['sha256'],
            'native source archive changed')
    recorded={}
    with tarfile.open(path,'r:gz') as archive:
        for member in archive.getmembers():
            name=Path(member.name)
            require(member.isfile() and not name.is_absolute() and '..' not in name.parts
                    and member.name not in recorded,'invalid native source archive member')
            recorded[member.name]=hashlib.sha256(archive.extractfile(member).read()).hexdigest()
    current=native_build_inputs(root,tests=True,test_scope='runtime')
    require(set(recorded)==set(current),'current native proof inventory incomplete')
    for name,expected in recorded.items():
        require(current[name]==expected,'current integration source changed: '+name)
    return recorded


def validate_native(root):
    from tools.run_runtime_regressions import SELECTORS,PROFILES
    native_input_bindings(root)
    path=root/EVIDENCE/'final-native-peer/final-native-verdict.json'
    verdict=json.loads(path.read_text())
    require(verdict['status']=='GREEN','native verdict is not GREEN')
    expected={(profile,selector) for profile in PROFILES for selector in SELECTORS}
    rows=verdict['observations']
    require(len(rows)==len(expected) and {(r['profile'],r['selector']) for r in rows}==expected,
            'native selector membership differs')
    require(all(row['status']=='passed' and row.get('sourceScope') and row.get('packageSha256')
                for row in rows),'native observation lacks passed source/package scope')
    edge=json.loads((root/EVIDENCE/'final-native-peer/native-edge-reconciliation.json').read_text())
    require(len(edge['rows'])==1508 and {r['id'] for r in edge['rows']}==set(range(1,1509)),
            'native edge denominator differs')
    require(all(r['contract'] in edge['contracts'] and r['sourceDisposition'] and r['proofDisposition']
                for r in edge['rows']),'native edge lacks owner/property disposition')
    require(len(edge['currentChangedFunctions'])==138,'current native function delta denominator differs')
    for name,binding in edge['files'].items():
        require(hashlib.sha256((root/name).read_bytes()).hexdigest()==binding['currentSha256'],
                'native edge source changed: '+name)
    checkpoint=json.loads((root/EVIDENCE/'current-testing-checkpoint.json').read_text())
    long=checkpoint['longOwners']
    require(len(long)==19 and len({row['owner'] for row in long})==19,'long owner denominator differs')
    require(all(row['productive_ms']>=600000 and row['events']>0 and row['assertions']>0
                for row in long),'long owner evidence incomplete')
    return {'nativeSelectors':len(expected),'nativeEdges':1508,'changedNativeFunctions':138,'longOwners':19}


def validate_graph(graph):
    requirements={row['id'] for row in graph['requirements']}
    require(requirements=={'A'+format(i,'02d') for i in range(1,13)},'requirement identities differ')
    properties={row['id']:row for row in graph['properties']}
    commands={row['id']:row for row in graph['commands']}
    require(len(properties)==len(graph['properties']),'duplicate property')
    require(len(commands)==len(graph['commands']),'duplicate command')
    cases=graph['cases']
    require(len({case['id'] for case in cases})==len(cases),'duplicate case')
    for case in cases:
        require(case['property_id'] in properties and case['command_id'] in commands,
                'case has missing property/command: '+case['id'])
        require(case.get('evidence'),'case lacks actual evidence: '+case['id'])
        if properties[case['property_id']]['requirement_id']!='A12':
            require(case['state']=='implemented','software case remains unimplemented: '+case['id'])
            require(case.get('source_path') and case.get('source_sha256'),'software case lacks current source: '+case['id'])
            require(case['test_id']!='audit::'+case['id'],'placeholder case remains')
    for number in range(1,12):
        name='A'+format(number,'02d')+'.complete'
        require(graph['property_results'].get(name,{}).get('status')=='GREEN',
                'software property remains unresolved: '+name)
    require(graph['property_results']['A12.complete']['status']!='GREEN',
            'delivery/physical obligation promoted before observation')


def validate_case_source(root,case):
    if case['state']!='implemented':
        return
    name=case['source_path']
    source=(root/name).read_text()
    identity=case['test_id']
    if identity.startswith('native::'):
        from tools.monkeyc_source import test_function_names
        require(test_function_names(source).count(identity.split('::',1)[1])==1,
                'native case selector missing: '+case['id'])
        return
    body=ast.parse(source).body
    symbol=identity.rsplit('.',1)[-1]
    if identity.startswith('unittest::'):
        owner=identity.rsplit('.',2)[-2]
        classes=[node for node in body if isinstance(node,ast.ClassDef) and node.name==owner]
        require(len(classes)==1,'case class missing: '+case['id'])
        body=classes[0].body
    require(any(isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name==symbol
                for node in body),'case function missing: '+case['id'])


def validate(root=ROOT):
    root=Path(root).resolve()
    ledger=root/EVIDENCE/'file-ledger.tsv'
    with ledger.open(newline='') as stream:
        rows=list(csv.DictReader(stream,delimiter='\t'))
    expected=current_paths(root)
    validate_inventory(rows,expected)
    missing=[]
    stale=[]
    for row in rows:
        name=row['path']
        for ref in json.loads(row['closure_evidence']):
            if not (root/ref.split('#',1)[0]).is_file():
                missing.append({'path':name,'reference':ref})
        if name in expected and row.get('body_review_status'):
            digest=hashlib.sha256((root/name).read_bytes()).hexdigest()
            if digest!=row.get('body_identity_sha256'):
                stale.append(name)
    require(not missing,'missing closure references: '+str(missing))
    require(not stale,'stale source bodies: '+str(stale))
    graph=json.loads((root/CHANGE/'verification.json').read_text())
    validate_graph(graph)
    for case in graph['cases']:
        validate_case_source(root,case)
        if case.get('source_sha256'):
            require(hashlib.sha256((root/case['source_path']).read_bytes()).hexdigest()==case['source_sha256'],
                    'verification case source changed: '+case['id'])
        for ref in case['evidence']:
            require((root/CHANGE/ref.split('#',1)[0]).is_file(),'missing case evidence: '+case['id'])
    native=validate_native(root)
    return {'schema':1,'status':'GREEN_SOFTWARE_RECONCILIATION','ledgerRows':len(rows),
            'currentPaths':len(expected),'retainedRemovedPaths':len(set(r['path'] for r in rows)-expected),
            'requirements':12,'softwareRequirementsGreen':11,'cases':len(graph['cases']),**native,
            'delivery':'PENDING_ROOT_SIGNED_BUILD_PUBLICATION_AND_PHYSICAL_OBSERVATION',
            'proof_boundary':'Per-path source/content/provenance and requirement/evidence reconciliation. Recorded tests retain exact source and finite input domains. This check launches no SDK, browser, provider, signing or publication operation.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=validate(args.root)
    raw=json.dumps(result,indent=2)+'\n'
    if args.output:
        args.output.write_text(raw)
    print(raw,end='')


if __name__=='__main__':
    main()

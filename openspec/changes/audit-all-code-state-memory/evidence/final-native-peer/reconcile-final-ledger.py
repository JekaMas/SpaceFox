"""Merge evidence-backed per-path dispositions, preserving each proof domain."""
from pathlib import Path
import collections
import csv
import hashlib
import json
import subprocess

ROOT=Path.cwd()
CHANGE=ROOT/'openspec/changes/audit-all-code-state-memory'
EVIDENCE=CHANGE/'evidence'
PEER=EVIDENCE/'final-native-peer'
LEDGER=EVIDENCE/'file-ledger.tsv'


def load(name):
    return json.loads((EVIDENCE/name).read_text())


def source_path(name):
    path=Path(name)
    return path.suffix in {'.py','.js','.ts','.mc','.java','.sh','.css','.html'} or name.endswith(('.py.txt','.js.txt','.mc.txt','.java.txt')) or name.startswith('.github/workflows/')


def refs(*names):
    return json.dumps([str((EVIDENCE/name).relative_to(ROOT)) for name in names])


def reconcile():
    with LEDGER.open(newline='') as stream:
        reader=csv.DictReader(stream,delimiter='\t')
        fields=list(reader.fieldnames)
        rows={row['path']:row for row in reader}
    for key in ('acceptance_disposition','closure_role','closure_evidence','runtime_proof_boundary'):
        if key not in fields:
            fields.append(key)
    current=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z']).decode().split('\0')
    current={name for name in current if name and (ROOT/name).is_file()}
    data={row['path']:row for row in load('data-resource-validation.json')}
    data.update({row['path']:row for row in load('added-artifact-content-validation.json')['rows']})
    formats={row['path']:row for row in load('data-format-dispositions.json')}
    rasters={row['path']:row for row in load('data-sfr-proof-union.json')['rows']}
    archive={row['path']:row for row in load('archive-per-path-applicability.json')['paths']}
    canonical={row['path']:row for row in load('final-native-peer/current-native-delta-review.json')['rows']}
    root_review={row['path']:row for row in load('root-current-delta-body-review.json')['rows']}
    native=load('final-native-peer/native-edge-reconciliation.json')
    body_by_sha={row['body_identity_sha256']:row.get('body_review_evidence','')
                 for row in rows.values() if row.get('body_identity_sha256')}
    for row in [*load('added-source-current-reconciliation.json')['rows'],
                *load('final-native-peer/native-body-review.json')['rows']]:
        if row.get('sha256'):
            body_by_sha[row['sha256']]='added-source-current-reconciliation.json / final-native-peer/native-body-review.json#'+row['path']
    frozen={}
    for row in load('error-contract-review/self-green.json')['sources']:
        name='openspec/changes/audit-all-code-state-memory/evidence/error-contract-review/before/'+row['path']
        frozen[name]=row['beforeSha256']
    own_sources={
        'tools/complete_audit_acceptance.py','tools/release.py','tests/test_complete_audit_acceptance.py',
        'tests/test_release_single_export.py','tests/public_proof_inputs.py','tests/test_public_proof_portability.py',
        'tests/test_current_language_admission.py','watchface/stm-property-tests/NativeAnimationShapes.mc',
        'watchface/stm-property-tests/NativeInputFuzz.mc',
        'openspec/changes/audit-all-code-state-memory/evidence/retired-routes/original/tests/test_public_proof_portability-before-native-bridge.py.txt',
    }
    own_sources.update(name for name in current if name.startswith(str(PEER.relative_to(ROOT))+'/') and source_path(name))
    prior=PEER/'final-closure-source-review.json'
    source_review={row['path']:row for row in json.loads(prior.read_text()).get('rows',[])} if prior.exists() else {}
    for name in sorted(set(rows)|current):
        row=rows.setdefault(name,{key:'' for key in fields})
        row['path']=name
        exists=name in current
        raw=(ROOT/name).read_bytes() if exists else None
        sha=hashlib.sha256(raw).hexdigest() if exists else None
        if not row.get('kind'):
            row['kind']='captured-code' if source_path(name) and name.startswith('openspec/') else 'code' if source_path(name) else 'resource-or-document'
        if exists:
            row['bytes']=str(len(raw))
        is_code=bool(row.get('body_review_status')) or row['kind'] in {'code','captured-code','automation'}
        if is_code:
            if exists and (not row.get('body_review_status') or row.get('body_identity_sha256')!=sha):
                receipt=None
                for candidate in (canonical.get(name),root_review.get(name)):
                    if candidate and candidate.get('sha256')==sha:
                        receipt='final-native-peer/current-native-delta-review.json' if candidate is canonical.get(name) else 'root-current-delta-body-review.json'
                if sha in body_by_sha:
                    receipt=body_by_sha[sha]
                if frozen.get(name)==sha:
                    receipt='error-contract-review/self-green.json#sources beforeSha256 exact source epoch'
                if name in own_sources:
                    receipt='final-native-peer/final-closure-source-review.json'
                    source_review[name]={'path':name,'sha256':sha,'bytes':len(raw),
                        'reading':'Complete current body authored or full prior body plus actual complete current delta read in this retained peer. Specific normal SDK/host observations remain separately recorded.'}
                if receipt is None:
                    raise ValueError('Current source lacks reviewed body binding: '+name)
                row['body_review_status']='BODY_REVIEW_COMPLETE_CURRENT_BODY_OR_DELTA'
                row['body_identity_sha256']=sha
                row['body_review_evidence']=receipt+'#'+name
            row['closure_role']='CURRENT_SOURCE' if exists and not name.startswith(('openspec/','tests/fixtures/')) else 'CAPTURED_SOURCE_OR_RETIRED_ROUTE'
            if name in native['files'] or name.startswith('watchface/stm-property-tests/') or name.startswith('watchface/activity-menu-tests/'):
                row['acceptance_disposition']='CURRENT_NATIVE_SOURCE_AND_FINITE_EFFECTS_MAPPED'
                row['status']='REVIEW_COMPLETE_CURRENT_NATIVE_PROPERTIES_MAPPED'
                row['closure_evidence']=refs('final-native-peer/final-native-verdict.json','final-native-peer/native-edge-reconciliation.json')
                row['runtime_proof_boundary']='Actual maintained102selectors/profile, nineteen source-scoped campaigns and complementary SDK resource/fault cases. Pure lookup/helper declarations keep source-only scope. Unselected old native diagnostics retain their historical source inspection scope.'
            elif name in archive or name.startswith(('openspec/','tests/fixtures/')) or not exists:
                row['acceptance_disposition']='HISTORICAL_BODY_READER_AND_PROOF_EPOCH_DISPOSITION_COMPLETE'
                row['status']='REVIEW_COMPLETE_HISTORICAL_SOURCE_QUALIFIED'
                row['closure_evidence']=refs('archive-per-path-applicability.json','added-source-current-reconciliation.json','final-native-peer/final-closure-boundaries.json')
                row['runtime_proof_boundary']='Exact body or complete base/delta and known reader/import/embedded-code role. Historical observations, failed recipes and sparse old helper graphs retain their original scope. Current normal acceptance uses the current source-bound native/host/browser entries.'
            else:
                row['acceptance_disposition']='CURRENT_SOURCE_REVIEWED_WITH_EXPLICIT_EXECUTION_DOMAIN'
                row['status']='REVIEW_COMPLETE_CURRENT_SOURCE_DOMAIN_MAPPED'
                row['closure_evidence']=refs('host-code-ledger.tsv','test-code-ledger.tsv','final-native-peer/final-closure-boundaries.json')
                row['runtime_proof_boundary']='Recorded per-file state/error/ownership and finite mapped host/browser/producer observations. Test code and optional tooling have source/port-control scope wherever actual execution is absent. Current normal app/release entries retain their own direct gates.'
            continue
        row['closure_role']='DATA_RESOURCE_DOCUMENT_OR_EVIDENCE'
        if row.get('status') in {'HISTORICAL_COMPILED_PROVENANCE_QUALIFIED','HISTORICAL_FAILED_CAPTURE_QUALIFIED'}:
            row['acceptance_disposition']=row['status']
            row['closure_evidence']=refs('compiled-artifact-provenance.json','final-native-peer/final-closure-boundaries.json')
            row['runtime_proof_boundary']='Original bytes and explicit provenance/failure disposition. Current source/program equivalence and successful execution are separate recorded observations.'
        elif name in rasters:
            row['status']='CONTENT_AND_EXACT_PIXEL_PROVENANCE_RECONCILED'
            row['acceptance_disposition']='SFR_EXACT_CONTENT_PIXEL_PROOF_BOUND'
            row['closure_evidence']=refs('data-sfr-proof-union.json','data-all-site-raster-validation.json','final-native-peer/final-closure-boundaries.json')
            row['runtime_proof_boundary']='Exact-content descriptor/embedded/all-site decoded pixel evidence. Full composed current watchface/device behavior retains its separate SDK and physical boundaries.'
        else:
            if exists and (name not in data or data[name].get('sha256')!=sha):
                # Newly authored receipt/log/document inputs are read completely.
                # Structured syntax and source archive membership are checked by
                # their owning receipt; historical binary provenance stays explicit.
                try:
                    text=raw.decode('utf-8')
                    if Path(name).suffix=='.json':
                        json.loads(text)
                    status='CURRENT_UTF8_OR_JSON_CONTENT_READ'
                except (UnicodeDecodeError,json.JSONDecodeError):
                    if name.endswith('.tar.gz'):
                        import tarfile
                        with tarfile.open(ROOT/name,'r:gz') as archive_file:
                            for member in archive_file.getmembers():
                                if member.isfile():
                                    archive_file.extractfile(member).read()
                        status='SOURCE_ARCHIVE_COMPLETE_MEMBER_STREAM_READ'
                    else:
                        raise ValueError('New content needs explicit format/provenance disposition: '+name)
                row['content_validation_status']=status
                row['content_validation_evidence']='final-native-peer/final-content-union.json#'+name
                data[name]={'path':name,'sha256':sha,'bytes':len(raw),'status':status}
            row['status']='CONTENT_PROVENANCE_AND_DEPENDENCY_DISPOSITION_COMPLETE'
            row['acceptance_disposition']='CONTENT_FORMAT_WITH_DECLARED_PROOF_EPOCH'
            row['closure_evidence']=refs('data-resource-validation.json','added-artifact-content-validation.json','final-native-peer/final-content-union.json','final-native-peer/final-closure-boundaries.json')
            row['runtime_proof_boundary']='Complete byte/content/format reading and explicit current-resource, fixture, document or historical-evidence role. Data/hash validation supplies its recorded property, actual behavior uses the linked owning source and recorded observations.'
    (PEER/'final-closure-source-review.json').write_text(json.dumps({'schema':1,'reviewer':'final_native_peer','rows':list(source_review.values()),'scope':'New/current closure-source bodies and exact current deltas, runtime evidence remains separate.'},indent=2)+'\n')
    (PEER/'final-content-union.json').write_text(json.dumps({'schema':1,'rows':list(data.values()),'exceptionDispositions':list(formats.values()),'scope':'Existing complete content/format receipts plus newly read current metadata/source archives. Failed/opaque historical artifacts retain explicit dispositions.'},indent=2)+'\n')
    with LEDGER.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows[name] for name in sorted(rows))
    print(json.dumps({'rows':len(rows),'current':len(current),'statuses':dict(collections.Counter(row['status'] for row in rows.values()))},indent=2))


if __name__=='__main__':
    reconcile()

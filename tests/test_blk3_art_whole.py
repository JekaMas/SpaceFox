"""Current BLK3 authoring refusals; dated positive bodies remain retained evidence."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.spacefox.catalog import canonical_bytes, loads_json
from tests.test_current_catalog_art_closure import snapshot as filesystem
from tests.test_global_catalog import temporary_catalog

ROOT = Path(__file__).resolve().parents[1]
CURATION = 'assets/global/curation-20261113-blk3-r1.json'


class Blk3ArtWholeTest(unittest.TestCase):
    maxDiff = None

    def test_wrong_model_rights_digest_source_uncurated_atomic_cli_refusals(self):
        candidate=loads_json((ROOT/CURATION).read_bytes())
        for defect in ('wrong-model','rights','digest','source','uncurated'):
            with self.subTest(defect=defect),tempfile.TemporaryDirectory() as directory:
                root=temporary_catalog(directory);v=copy.deepcopy(candidate);v['id']='blk3-negative-'+defect
                f=v['assets'][0]['facts'];f['id']='blk3-negative-'+defect
                v['updates'][0]['changes']['currentPackAssetId']=f['id']
                if defect=='wrong-model':v['updates'][0]['identity']='ll2:configuration:197';expected='exact configuration'
                elif defect=='rights':f['license']='CC0';expected='MIT'
                elif defect=='digest':f['sourceSha256']='0'*64;expected='digest'
                elif defect=='source':f['sources']=[];expected='source'
                else:v['assets']=[];v['updates'][0]['changes']['currentPackAssetId']='unadmitted-blk3';expected='asset'
                path=root/'assets/global/blk3-negative.json';path.write_bytes(canonical_bytes(v))
                output=root/'build/accepted.json';output.parent.mkdir();output.write_bytes(b'accepted output sentinel')
                accepted=root/'state/accepted.json';accepted.parent.mkdir();accepted.write_bytes(b'accepted state sentinel')
                before=filesystem(root)
                command=[sys.executable,'-B',str(ROOT/'tools/catalog.py'),'--repo',str(root),'--amend',str(path),'--catalog-version','blk3.negative.'+defect,'--output',str(output)]
                p=subprocess.run(command,capture_output=True,text=True,timeout=180);after=filesystem(root)
                print(json.dumps(dict(defect=defect,command=command,exitCode=p.returncode,stdout=p.stdout,stderr=p.stderr,files=len(before),beforeSha256=hashlib.sha256(canonical_bytes(before)).hexdigest(),afterSha256=hashlib.sha256(canonical_bytes(after)).hexdigest(),allBytesUnchanged=before==after)))
                self.assertEqual(p.returncode,1,p.stdout+p.stderr);self.assertIn(expected,p.stderr)
                self.assertEqual(after,before)

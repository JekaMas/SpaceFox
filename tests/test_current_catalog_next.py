"""Current authoring rejections from the retained next-catalog batch.

Historical positive delta oracles retain their exact source under the complete
code audit's retired-routes evidence. Current source/art/flag coverage lives in
test_current_catalog_art_closure.
"""
import copy
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.spacefox.catalog import canonical_bytes, loads_json
from tests.test_current_catalog_art_closure import snapshot as filesystem
from tests.test_global_catalog import temporary_catalog, supplement

ROOT = Path(__file__).resolve().parents[1]
SLS = 'spacefox:configuration:sls-centaur-exploration'


class CurrentCatalogNextTest(unittest.TestCase):
    maxDiff = None

    def test_new_art_wrong_model_rights_digest_and_coordinates_atomic_cli_negative(self):
        candidate = loads_json((ROOT/'assets/global/curation-20261113-current-next-r1.json').read_bytes())
        for defect in ('wrong-model', 'rights', 'digest', 'coordinates'):
            with self.subTest(defect=defect), tempfile.TemporaryDirectory() as tmp:
                root = temporary_catalog(tmp)
                revision = supplement('next-negative-'+defect)
                if defect == 'coordinates':
                    revision['updates'] = [dict(identity='ll2:site:50', changes={'latitude':91}, sources=revision['sources'])]
                    expected = 'latitude'
                else:
                    asset = copy.deepcopy(candidate['assets'][0]); facts = asset['facts']; facts['id'] = 'next-negative-'+defect
                    revision['assets'] = [asset]; revision['sources'] = facts['sources']
                    if defect == 'rights': facts['license'] = 'CC0'; expected = 'MIT'
                    elif defect == 'digest': facts['sourceSha256'] = '0'*64; expected = 'digest'
                    else:
                        revision['updates'] = [dict(identity=SLS, changes={'currentPackAssetId':facts['id'], 'currentPackSpecific':True}, sources=revision['sources'])]
                        expected = 'exact configuration'
                path = root/'assets/global/next-negative.json'; path.write_bytes(canonical_bytes(revision))
                output = root/'build/prior.json'; output.parent.mkdir(); output.write_bytes(b'previous accepted output')
                before = filesystem(root)
                result = subprocess.run([sys.executable, '-B', str(ROOT/'tools/catalog.py'), '--repo', str(root),
                    '--amend', str(path), '--catalog-version', 'next.negative.'+defect, '--output', str(output)],
                    capture_output=True, text=True, timeout=180)
                after = filesystem(root)
                print(canonical_bytes(dict(defect=defect,command=result.args,exitCode=result.returncode,
                    stdout=result.stdout,stderr=result.stderr,filesystemBefore=before,
                    filesystemAfterSha256=hashlib.sha256(canonical_bytes(after)).hexdigest(),
                    filesystemUnchanged=before==after)).decode())
                self.assertEqual(result.returncode, 1, result.stdout+result.stderr)
                self.assertIn(expected, result.stderr)
                self.assertEqual(after, before)

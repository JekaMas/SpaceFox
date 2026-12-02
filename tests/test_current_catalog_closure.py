"""Literal current-closure data oracles and actual atomic admission boundaries."""
import copy
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.spacefox.catalog import canonical_bytes, loads_json
from tests.test_global_catalog import temporary_catalog, supplement

ROOT = Path(__file__).resolve().parents[1]



class CurrentCatalogClosureTest(unittest.TestCase):




    def test_wrong_model_rights_digest_coordinates_atomic_cli_negative(self):
        candidate = loads_json((ROOT/'assets/global/curation-20261112-current-closure-r1.json').read_bytes())
        for defect in ('wrong-model', 'rights', 'digest', 'coordinates'):
            with self.subTest(defect=defect), tempfile.TemporaryDirectory() as tmp:
                root = temporary_catalog(tmp); source = root/'catalog/source.json'; before = source.read_bytes()
                registry_before = sorted(p.name for p in (root/'catalog').glob('current-eligibility-*.json'))
                revision = supplement('literal-closure-'+defect)
                if defect == 'coordinates':
                    revision['updates'] = [{'identity':'ll2:site:50', 'changes':{'latitude':91}, 'sources':revision['sources']}]
                    expected = 'latitude'
                else:
                    asset = copy.deepcopy(candidate['assets'][0]); facts = asset['facts']; facts['id'] = 'literal-'+defect
                    revision['assets'] = [asset]; revision['sources'] = facts['sources']
                    if defect == 'rights': facts['license'] = 'CC0'; expected = 'MIT'
                    elif defect == 'digest': facts['sourceSha256'] = '0'*64; expected = 'digest'
                    else:
                        revision['updates'] = [{'identity':'spacefox:configuration:red-kite-red-kite', 'changes':{'currentPackAssetId':facts['id'], 'currentPackSpecific':True}, 'sources':revision['sources']}]
                        expected = 'exact configuration'
                path = root/'assets/global/negative.json'; path.write_bytes(canonical_bytes(revision))
                output = root/'build/prior.json'; output.parent.mkdir(); output.write_bytes(b'previous accepted output')
                result = subprocess.run([sys.executable, '-B', str(ROOT/'tools/catalog.py'), '--repo', str(root), '--amend', str(path), '--catalog-version', 'literal.negative.'+defect, '--output', str(output)], capture_output=True, text=True, timeout=180)
                print(canonical_bytes({'defect':defect, 'command':result.args, 'exitCode':result.returncode, 'stdout':result.stdout, 'stderr':result.stderr, 'sourceBeforeSha256':hashlib.sha256(before).hexdigest(), 'sourceAfterSha256':hashlib.sha256(source.read_bytes()).hexdigest(), 'priorOutputPreserved':output.read_bytes() == b'previous accepted output'}).decode())
                self.assertEqual(result.returncode, 1, result.stdout+result.stderr)
                self.assertIn(expected, result.stderr)
                self.assertEqual(source.read_bytes(), before)
                self.assertEqual(output.read_bytes(), b'previous accepted output')
                self.assertEqual(sorted(p.name for p in (root/'catalog').glob('current-eligibility-*.json')), registry_before)


if __name__ == '__main__':
    unittest.main()

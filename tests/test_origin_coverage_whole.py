"""Current origin authoring refusals; dated positive bodies remain retained evidence."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.spacefox.catalog import canonical_bytes
from tests.test_current_catalog_art_closure import snapshot as filesystem
from tests.test_global_catalog import temporary_catalog, supplement

ROOT = Path(__file__).resolve().parents[1]


class OriginCoverageWholeTest(unittest.TestCase):
    maxDiff = None

    def _refuse(self, defect, changes, expected):
        with tempfile.TemporaryDirectory() as directory:
            root = temporary_catalog(directory)
            revision = supplement('origin-whole-negative-'+defect)
            revision['updates'] = [dict(identity='ll2:configuration:142', changes=changes, sources=revision['sources'])]
            candidate = root/'assets/global/origin-negative.json'; candidate.write_bytes(canonical_bytes(revision))
            output = root/'build/accepted.json'; output.parent.mkdir(); output.write_bytes(b'prior accepted output')
            before = filesystem(root)
            command = [sys.executable, '-B', str(ROOT/'tools/catalog.py'), '--repo', str(root), '--amend', str(candidate), '--catalog-version', 'origin.negative.'+defect, '--output', str(output)]
            result = subprocess.run(command, capture_output=True, text=True, timeout=180)
            after = filesystem(root)
            print(canonical_bytes(dict(defect=defect, command=command, exitCode=result.returncode,
                stdout=result.stdout, stderr=result.stderr, filesystemBefore=before,
                filesystemAfterSha256=hashlib.sha256(canonical_bytes(after)).hexdigest(),
                filesystemUnchanged=before==after)).decode())
            self.assertEqual(result.returncode, 1, result.stdout+result.stderr)
            self.assertIn(expected, result.stderr)
            self.assertEqual(before, after)


    @staticmethod
    def _valid_origin():
        return dict(curatedOriginId='ll2:country:32', curatedOriginSources=['https://www.isas.jaxa.jp/en/missions/sounding_rockets/'],
                    curatedOriginReviewedAt='2026-11-12', curatedOriginNote='Synthetic validation-only origin assertion, not source truth.')


    def test_missing_provenance_atomic_cli_negative(self):
        value = self._valid_origin(); value['curatedOriginSources'] = []
        self._refuse('missing-provenance', value, 'curated origin sources')


    def test_unknown_jurisdiction_atomic_cli_negative(self):
        value = self._valid_origin(); value['curatedOriginId'] = 'll2:country:999999'
        self._refuse('unknown-jurisdiction', value, 'unknown curated origin jurisdiction')


    def test_future_review_atomic_cli_negative(self):
        value = self._valid_origin(); value['curatedOriginReviewedAt'] = '9999-01-01'
        self._refuse('future-review', value, 'invalid curated origin date')

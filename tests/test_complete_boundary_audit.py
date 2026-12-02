"""Failure-family regressions at the actual provider and publisher boundaries."""
import copy
from dataclasses import replace
import json
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

from tools.spacefox.catalog import canonical_bytes
from tools.spacefox.provider import ProviderError, bounded_json
from tools.spacefox.wire import validate_current_feed
from tools.spacefox.schedule import ScheduleState, merge_schedule
from tools.spacefox.geographic_context import _simplify
from tools.spacefox.visual_bridge import _validate_corresponding, _validate_map_notices, _validate_descriptor, sha
from tools.spacefox.provider import normalize_launch
from tests.test_current_motion_publisher import captured_starship, NOW


ROOT = Path(__file__).resolve().parents[1]


class CompleteBoundaryAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(ROOT / 'tests/fixtures/current_authority/frozen-current.zip') as archive:
            cls.feed = json.loads(archive.read('feed.json'))
        validate_current_feed(canonical_bytes(cls.feed))

    def test_integer_conversion_failure_is_a_provider_failure(self):
        limit = sys.get_int_max_str_digits()
        if not limit:
            self.skipTest('interpreter integer conversion limit is disabled')
        with self.assertRaises(ProviderError):
            bounded_json(b'{"n":' + b'9' * (limit + 1) + b'}')

    def test_provider_failure_keeps_its_specific_reason(self):
        with self.assertRaisesRegex(ProviderError, 'duplicate provider JSON key'):
            bounded_json(b'{"n":1,"n":2}')

    def test_selected_identity_shapes_are_refused_consistently(self):
        for field in ('launch_id', 'configuration_id', 'operator_id', 'site_id', 'country_id'):
            for value in (7, True, 1.5, [], {}, '', 'll2', 'll2:launch'):
                with self.subTest(field=field, value=value):
                    candidate = copy.deepcopy(self.feed)
                    candidate['launch'][field] = value
                    with self.assertRaises(ValueError):
                        validate_current_feed(canonical_bytes(candidate))

    def test_terminal_identity_shapes_are_refused_consistently(self):
        for value in (None, 7, True, 1.5, [], {}, '', 'll2', 'll2:launch'):
            with self.subTest(value=value):
                candidate = copy.deepcopy(self.feed)
                candidate['selection']['acceptedRecords'] = 2
                candidate['upcoming'] = [{'terminal': {
                    'launch_id': value, 'status': 'completed',
                    'source_validated_utc': candidate['launch']['source_validated_utc'],
                    'source_updated_utc': None, 'source_updated_subsecond': 0}}]
                with self.assertRaises(ValueError):
                    validate_current_feed(canonical_bytes(candidate))

    def test_schedule_position_owns_its_input_and_output(self):
        supplied = {'latitude': '1', 'longitude': '2'}
        record = replace(normalize_launch(captured_starship(), NOW), site_position=supplied)
        state = merge_schedule(ScheduleState(), (record,), NOW)
        revision = state.content_revision
        supplied['latitude'] = '999'
        self.assertEqual(record.site_position['latitude'], '1')
        projected = record.content()
        projected['site_position']['latitude'] = '-999'
        self.assertEqual(record.site_position['latitude'], '1')
        with self.assertRaises(TypeError):
            record.site_position['latitude'] = '999'
        self.assertEqual(state.content_revision, revision)
        self.assertEqual(replace(record).content(), record.content())

    def test_map_provenance_json_roots_are_refused_consistently(self):
        for value in (None, 7, True, [], 'invalid'):
            raw = json.dumps(value, separators=(',', ':')).encode()
            digest = sha(raw)
            reference = {'path': 'sources/' + digest + '.json', 'sha256': digest, 'decodedBytes': len(raw)}
            for validate in (_validate_corresponding, _validate_map_notices):
                with self.subTest(value=value, validator=validate.__name__):
                    with self.assertRaises(ValueError):
                        validate(reference, {reference['path']: raw}, set())

    def test_supported_coastline_does_not_exhaust_the_call_stack(self):
        points = [(i, float(i % 2)) for i in range(1100)]
        result = _simplify(points, 0.3)
        self.assertEqual(result, points)
        self.assertEqual(_simplify([(i, 0) for i in range(1100)], 0.3), [(0, 0), (1099, 0)])

    def test_deep_descriptor_json_is_refused_consistently(self):
        raw = b'[' * 1100 + b'0' + b']' * 1100
        digest = sha(raw)
        reference = {'path': 'descriptors/' + digest + '.json', 'sha256': digest, 'decodedBytes': len(raw)}
        with self.assertRaises(ValueError):
            _validate_descriptor(reference, {reference['path']: raw}, set())


if __name__ == '__main__':
    unittest.main()

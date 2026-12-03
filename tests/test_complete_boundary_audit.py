"""Failure-family regressions at the actual provider and publisher boundaries."""
import copy
from dataclasses import replace
import json
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from tempfile import TemporaryDirectory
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

    def test_provider_numeric_grammar_never_accepts_nonfinite_values(self):
        for token, expected in (('0', 0), ('-0', 0), ('1.25', 1.25),
                                ('1e308', 1e308), ('-1e308', -1e308)):
            observed = bounded_json(('{"n":' + token + '}').encode())['n']
            self.assertEqual(observed, expected)
            self.assertIs(type(observed), type(expected))
        for token in ('NaN', 'Infinity', '-Infinity', '1e309', '-1e309', '9.9e99999'):
            with self.subTest(token=token), self.assertRaises(ProviderError):
                bounded_json(('{"n":[' + token + ']}').encode())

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

    def test_provider_record_shape_fuzz_has_only_domain_failures(self):
        from tools.spacefox.provider import normalize_detail_launch
        seed = captured_starship()
        def paths(value, prefix=()):
            yield prefix
            if isinstance(value, dict):
                for key, child in value.items():
                    yield from paths(child, prefix + (key,))
            elif isinstance(value, list):
                for index, child in enumerate(value):
                    yield from paths(child, prefix + (index,))
        failures = []
        accepted = refused = 0
        for normalize in (normalize_launch, normalize_detail_launch):
            for path in paths(seed):
                for replacement in (None, True, 0, 1.5, '', [], {}, '\ud800'):
                    candidate = copy.deepcopy(seed)
                    if path:
                        parent = candidate
                        for part in path[:-1]:
                            parent = parent[part]
                        parent[path[-1]] = copy.deepcopy(replacement)
                    else:
                        candidate = replacement
                    try:
                        record = normalize(candidate, NOW)
                    except ProviderError:
                        refused += 1
                    except Exception as error:
                        failures.append((normalize.__name__, path, repr(replacement),
                                         type(error).__name__, str(error)))
                    else:
                        accepted += 1
                        self.assertEqual(record.launch_id.value, seed['id'])
        self.maxDiff = None
        self.assertEqual(failures, [])
        self.assertGreater(accepted, 0)
        self.assertGreater(refused, 0)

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

    def test_closed_fallback_coastline_preserves_its_shape(self):
        from tools.build_fallback_world import simplify
        square = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
        self.assertEqual(simplify(square, 1), square)
        self.assertEqual(simplify([(0, 0), (5, 0), (10, 0)], 1), [(0, 0), (10, 0)])

    def test_feed_shape_fuzz_refuses_without_runtime_exceptions(self):
        # A single changed/deleted node is already a minimal causal input. The
        # captured current feed supplies the unchanged surrounding context.
        def paths(value, prefix=()):
            yield prefix
            if isinstance(value, dict):
                for key, item in value.items():
                    yield from paths(item, prefix + (key,))
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    yield from paths(item, prefix + (index,))

        failures = []
        accepted = refused = 0
        upcoming = copy.deepcopy(self.feed)
        successor = copy.deepcopy(self.feed['launch'])
        successor['launch_id'] = 'll2:launch:11111111-2222-4333-8444-555555555555'
        successor.update(sitePosition=None, siteSource=None)
        upcoming['upcoming'] = [successor]
        upcoming['selection']['acceptedRecords'] = 2
        for seed_name, seed_feed in [('selected', self.feed), ('upcoming', upcoming)]:
            validate_current_feed(canonical_bytes(seed_feed))
            for path in paths(seed_feed):
                for operation, replacement in [('replace', value) for value in (None, True, 0, 1.5, '', [], {})] + [('delete', None)]:
                    candidate = copy.deepcopy(seed_feed)
                    if path:
                        parent = candidate
                        for part in path[:-1]:
                            parent = parent[part]
                        if operation == 'delete':
                            del parent[path[-1]]
                        else:
                            parent[path[-1]] = copy.deepcopy(replacement)
                    elif operation == 'replace':
                        candidate = replacement
                    else:
                        continue
                    try:
                        mutated = json.dumps(candidate, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
                        observed = validate_current_feed(mutated)
                    except ValueError:
                        refused += 1
                    except Exception as error:
                        failures.append((seed_name, path, operation, repr(replacement), type(error).__name__, str(error)))
                    else:
                        accepted += 1
                        self.assertEqual(observed, candidate)
        self.maxDiff = None
        self.assertEqual(failures, [])
        self.assertGreater(accepted, 0)
        self.assertGreater(refused, 0)

    def test_upcoming_records_share_one_json_decode(self):
        raw = (ROOT / 'tests/fixtures/fr165-runtime-20261116/feed.txt').read_bytes()
        captured = json.loads(raw)
        self.assertTrue(captured['upcoming'])
        with patch('tools.spacefox.provider.bounded_json', wraps=bounded_json) as decode:
            self.assertEqual(validate_current_feed(raw), captured)
        self.assertEqual(decode.call_count, 1)

    def test_launch_types_are_validated_before_epoch_comparison(self):
        candidate = copy.deepcopy(self.feed)
        candidate['launch']['source_validated_utc'] = None
        candidate['launch']['ascent_end'] = {'reviewed_utc': 0}
        with self.assertRaises(ValueError):
            validate_current_feed(canonical_bytes(candidate))

    def test_no_work_source_fence_contains_deep_json(self):
        from tools import update_feed
        revision = 'a' * 40
        def git(root, *arguments):
            return SimpleNamespace(stdout=b'' if arguments[0] == 'status' else revision.encode())
        for depth in (3, 1100, 5100):
            recipe = (b'{"assetSeed":{"path":"seed.json"},"nested":' +
                      b'[' * depth + b'0' + b']' * depth + b'}')
            files = {'.github/spacefox-inputs.txt': b'/catalog/source.json\n',
                     'catalog/source.json': recipe}
            with self.subTest(depth=depth), patch.object(update_feed, 'bounded_git', side_effect=git), \
                 patch.object(update_feed, '_head_tree', return_value=files), \
                 patch.object(update_feed, '_tracked_bytes', side_effect=lambda root, tree, name: files[name]):
                result = update_feed._no_work_source_fence(ROOT, revision)
                self.assertIsInstance(result, bool)
                if depth == 3:
                    self.assertTrue(result)

    def test_source_fence_visits_deep_pins_without_recursive_calls(self):
        import hashlib
        from tools import update_feed

        revision = 'a' * 40
        seed = b'{"models":[],"companies":[],"countries":[]}'
        leaf = b'{}'
        decode = json.loads
        for depth in (3, 1100, 5100):
            for matched in (True, False):
                pin = {'path': 'pinned.json',
                       'sha256': hashlib.sha256(leaf).hexdigest() if matched else '0' * 64}
                for _ in range(depth):
                    pin = [pin]
                recipe = {'assetSeed': {'path': 'seed.json', 'sha256': hashlib.sha256(seed).hexdigest()},
                          'nested': pin}
                files = {'.github/spacefox-inputs.txt': b'/catalog/source.json\n',
                         'catalog/source.json': b'controlled decoded recipe',
                         'seed.json': seed, 'pinned.json': leaf}
                reads = []

                def read(root, tree, name):
                    reads.append(name)
                    return files[name]

                def load(raw):
                    # The controlled JSON port separates iterator depth from
                    # the real decoder's independently tested recursion limit.
                    return recipe if raw == files['catalog/source.json'] else decode(raw)

                def git(root, *arguments):
                    return SimpleNamespace(stdout=b'' if arguments[0] == 'status' else revision.encode())

                with self.subTest(depth=depth, matched=matched), \
                     patch.object(update_feed, 'bounded_git', side_effect=git), \
                     patch.object(update_feed, '_head_tree', return_value=files), \
                     patch.object(update_feed, '_tracked_bytes', side_effect=read), \
                     patch.object(update_feed.json, 'loads', side_effect=load):
                    self.assertIs(update_feed._no_work_source_fence(ROOT, revision), matched)
                    self.assertIn('pinned.json', reads)
                    self.assertEqual(len(reads), len(set(reads)))

    def test_api_admission_keeps_code_after_url_literals(self):
        from tools.build_watchface import BuildBlocked, validate_api_policy
        policy = json.loads((ROOT / 'watchface/api-policy.json').read_text())
        symbol = policy['evidenced_rejections'][0]['symbol']
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'watchface/source').mkdir(parents=True)
            (root / 'watchface/api-policy.json').write_text(json.dumps(policy))
            source = root / 'watchface/source/Probe.mc'
            source.write_text('var url="https://example.invalid"; var kind=Communications.' + symbol + ';\n')
            with self.assertRaises(BuildBlocked):
                validate_api_policy(root, {'profile_api': policy['runtime_api']})
            source.write_text('var text="' + symbol + '"; // ' + symbol + '\n')
            validate_api_policy(root, {'profile_api': policy['runtime_api']})


if __name__ == '__main__':
    unittest.main()

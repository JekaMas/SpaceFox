"""Public source/proof portability controls; no SDK, provider or private Git."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tests import public_proof_inputs as broker

ROOT = Path(__file__).resolve().parents[1]
CHANGE = ROOT/'openspec/changes/spacefox-watchface'
HOLDS = {'LS02.P1','LS06.P2','LS12.P1','LS15.P1','RL04.P1',
         'RL05.P1','VC10.P1','WF08.P1','WF09.P1','WF10.P1'}
BASELINE_IDENTITIES = ROOT/'openspec/changes/audit-all-code-state-memory/evidence/retired-routes/canonical-baseline-identities.json'
BASELINE_IDENTITIES_SHA256 = 'aaf4ca90df6326499ed56fb47ac91f7824c89f01e2697c5fdcf997205e66f141'


def retired_bindings():
    """Authenticate the exact retired source and its current guarantee mapping."""
    path = ROOT/'openspec/changes/audit-all-code-state-memory/evidence/retired-routes/active-route-retirement.json'
    record = json.loads(path.read_bytes())
    result = {}
    for row in [*record['routes'], *record['retired_methods'], *record['historical_bindings']]:
        source = Path(row['historical_source'])
        live = Path(row['live_path'])
        if (source.is_absolute() or '..' in source.parts
                or live.is_absolute() or '..' in live.parts
                or not (ROOT/source).resolve().is_relative_to(ROOT.resolve())):
            raise AssertionError('unsafe retired source path')
        raw = (ROOT/source).read_bytes()
        if hashlib.sha256(raw).hexdigest() != row['sha256'] or len(raw) != row['bytes']:
            raise AssertionError('retired source changed: ' + row['live_path'])
        if not row['historical_boundary'] or not row['current_guarantees']:
            raise AssertionError('retired source lacks a current guarantee mapping')
        module = row['live_path'].removesuffix('.py').replace('/', '.')
        for owner in ast.parse(raw).body:
            if not isinstance(owner, ast.ClassDef):
                continue
            for method in owner.body:
                if not isinstance(method, ast.FunctionDef) or not method.name.startswith('test_'):
                    continue
                if 'methods' in row and (owner.name != row['class'] or method.name not in row['methods']):
                    continue
                result[module+'.'+owner.name+'.'+method.name] = row
    return result


class PublicProofPortabilityTest(unittest.TestCase):
    def test_complete_inventory_and_runnable_implemented_bindings(self):
        graph = json.loads((CHANGE/'verification.json').read_bytes())
        mapping = json.loads((CHANGE/'evidence/public-verification-port/case-map.json').read_bytes())
        self.assertEqual(len(mapping['rows']), 315)
        self.assertEqual(len({r['public_case_id'] for r in mapping['rows']}), 315)
        baseline_raw = BASELINE_IDENTITIES.read_bytes()
        self.assertEqual(hashlib.sha256(baseline_raw).hexdigest(), BASELINE_IDENTITIES_SHA256)
        baseline = json.loads(baseline_raw)['identities']
        for kind, expected in baseline.items():
            self.assertTrue(set(expected) <= {item['id'] for item in graph[kind]},
                            'baseline graph identities removed: ' + kind)
        # The retained public migration covers315 original cases. The canonical
        # graph also contains later properties with their own current runners.
        requirements = {r['id'] for r in graph['requirements']}
        properties = {p['id'] for p in graph['properties']}
        self.assertEqual(len(requirements), len(graph['requirements']))
        self.assertEqual(len(properties), len(graph['properties']))
        self.assertTrue(all(p['requirement_id'] in requirements for p in graph['properties']))
        self.assertTrue(all(c['property_id'] in properties for c in graph['cases']))
        cases = {c['id']:c for c in graph['cases']}
        self.assertEqual(len(cases), len(graph['cases']))
        planned = [c for c in graph['cases'] if c['state']=='planned']
        self.assertEqual(len(planned),34)
        self.assertEqual({c['property_id'] for c in planned},HOLDS)
        self.assertTrue({'WF09.P4.2.POSITIVE','WF09.P4.2.NEGATIVE'} <= {c['id'] for c in planned})
        for row in mapping['rows']:
            self.assertEqual(cases[row['public_case_id']]['observable'],row['original_assertion'])
            self.assertEqual(cases[row['public_case_id']]['test_id'],row['public_test_id'])
            self.assertTrue(row['canonical_case_ids'])
        retired = retired_bindings()
        for name in sorted({c['test_id'].removeprefix('unittest::') for c in graph['cases'] if c['state']=='implemented'}):
            if name in retired:
                # This verifies historical disposition. Current behavior uses
                # the explicitly mapped source-bound runners and observations.
                self.assertTrue(retired[name]['current_guarantees'])
                continue
            suite = unittest.defaultTestLoader.loadTestsFromName(name)
            self.assertEqual(suite.countTestCases(),1,name)
            tests = list(suite)
            self.assertFalse(any(isinstance(t, unittest.loader._FailedTest) for t in tests),name)
        self.assertEqual({c['state'] for c in graph['cases']}, {'implemented', 'planned'})

    def test_graph_baseline_identities_cannot_be_removed(self):
        target = CHANGE/'verification.json'
        record = json.loads(target.read_bytes())
        original = Path.read_bytes
        for kind in ('requirements', 'properties', 'cases'):
            altered = json.loads(json.dumps(record))
            altered[kind].pop()
            def missing_identity(candidate):
                return json.dumps(altered).encode() if candidate == target else original(candidate)
            with self.subTest(kind=kind), patch.object(Path, 'read_bytes', missing_identity):
                with self.assertRaisesRegex(AssertionError, 'baseline graph identities removed'):
                    self.test_complete_inventory_and_runnable_implemented_bindings()

    def test_retired_source_disposition_refuses_tamper_and_path_escape(self):
        path = ROOT/'openspec/changes/audit-all-code-state-memory/evidence/retired-routes/active-route-retirement.json'
        record = json.loads(path.read_bytes())
        row = record['routes'][0]
        target = ROOT/row['historical_source']
        original = Path.read_bytes
        def changed_source(candidate):
            raw = original(candidate)
            return raw+b'changed' if candidate == target else raw
        with patch.object(Path, 'read_bytes', changed_source):
            with self.assertRaisesRegex(AssertionError, 'retired source changed'):
                retired_bindings()
        for field, value, message in (
                ('current_guarantees', [], 'current guarantee mapping'),
                ('historical_source', '../outside', 'unsafe retired source path'),
                ('historical_source', '/outside', 'unsafe retired source path')):
            altered = json.loads(json.dumps(record))
            altered['routes'][0][field] = value
            def changed_record(candidate):
                return json.dumps(altered).encode() if candidate == path else original(candidate)
            with self.subTest(field=field, value=value), patch.object(Path, 'read_bytes', changed_record):
                with self.assertRaisesRegex(AssertionError, message):
                    retired_bindings()

    def test_immutable_original_proof_bundle(self):
        manifest = broker.manifest()
        self.assertTrue(manifest['inputs'])
        for key,item in manifest['inputs'].items():
            self.assertEqual(key,item['source']+'@'+item['sha256'])
            self.assertEqual(hashlib.sha256(broker.recorded_input(item['source'],item['sha256'])).hexdigest(),item['sha256'])
        self.assertGreater(broker.verify_original_evidence(ROOT),0)
        self.assertTrue(manifest['evidenceFiles'])
        for name,expected in manifest['evidenceFiles'].items():
            path = Path(name)
            self.assertFalse(path.is_absolute() or '..' in path.parts,name)
            self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),expected,name)

    def test_current_native_input_identity_and_mutation_refusal(self):
        observed = broker.verify_current_closure(ROOT)
        target = ROOT/'watchface/source/NativeImmutable.mc'
        self.assertIn(str(target.relative_to(ROOT)),observed)
        original = Path.read_bytes
        def corrupt(path):
            raw = original(path)
            return raw+b'changed' if path==target else raw
        with patch.object(Path,'read_bytes',corrupt):
            with self.assertRaisesRegex(AssertionError,'current integration source changed'):
                broker.verify_current_closure(ROOT)

    def test_unknown_private_history_and_snapshot_tamper_refuse(self):
        manifest = broker.manifest()
        spec,key = next(iter(manifest['gitObjects'].items()))
        source,expected = key.rsplit('@',1)
        target = ROOT/manifest['inputs'][key]['path']
        # The broker never invokes Git or any other process. Public Git is
        # separately exercised by actual source-closure and standalone checks.
        with patch.object(subprocess,'run',side_effect=AssertionError('private process dependency')), \
             patch.object(subprocess,'check_output',side_effect=AssertionError('private Git dependency')):
            self.assertEqual(broker.original_source(spec),broker.recorded_input(source,expected))
            with self.assertRaisesRegex(AssertionError,'private Git dependency is not exported'):
                broker.original_source('unexported-private-head:watchface/source/NativeFeed.mc')
            for unsafe in ('/outside-unavailable-proof','../outside-unavailable-proof'):
                with self.assertRaisesRegex(AssertionError,'invalid public proof source path'):
                    broker.recorded_input(unsafe,'0'*64)
        with tempfile.TemporaryDirectory(prefix='public-proof-symlink-') as temporary:
            isolated = Path(temporary)
            link = isolated/manifest['inputs'][key]['path']
            link.parent.mkdir(parents=True,exist_ok=True)
            link.symlink_to('/outside-unavailable-proof')
            with patch.object(broker,'ROOT',isolated):
                with self.assertRaisesRegex(AssertionError,'invalid public proof input binding'):
                    broker.recorded_input(source,expected)
        original = Path.read_bytes
        def corrupt(path):
            return b'corrupt original source' if path==target else original(path)
        with patch.object(Path,'read_bytes',corrupt):
            with self.assertRaisesRegex(AssertionError,'historical build input unavailable or changed'):
                broker.recorded_input(source,expected)
        def missing(path):
            if path==target:
                raise FileNotFoundError('missing exported original input')
            return original(path)
        with patch.object(Path,'read_bytes',missing):
            with self.assertRaisesRegex(FileNotFoundError,'missing exported original input'):
                broker.recorded_input(source,expected)

    def test_manifest_tamper_and_raw_record_tamper_refuse(self):
        original = Path.read_bytes
        target = broker.DIRECTORY/'manifest.json'
        def corrupt(path):
            raw = original(path)
            return raw+b' ' if path==target else raw
        with patch.object(Path,'read_bytes',corrupt):
            with self.assertRaisesRegex(AssertionError,'public proof input manifest changed'):
                broker.manifest()
        manifest = broker.manifest()
        name,expected = next((n,d) for n,d in manifest['evidenceFiles'].items() if n.endswith('.log'))
        record = ROOT/name
        def raw_corrupt(path):
            raw = original(path)
            return raw+b'changed' if path==record else raw
        with patch.object(Path,'read_bytes',raw_corrupt):
            with self.assertRaisesRegex(AssertionError,'retained original evidence changed'):
                broker.verify_original_evidence(ROOT)

    def test_ordinary_full_scene_retained_source_binding(self):
        broker.verify_current_closure(ROOT)
        refs = json.loads((ROOT/'locales/catalog.json').read_bytes())['supportPolicy']['softwareQualificationProof']
        ref = refs['decoderStreamProof']
        raw = (ROOT/ref['path']).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),ref['sha256'])
        record = json.loads(raw)
        self.assertEqual(record['scope'],'rgb-stream-qualified-bundled-outline-0.1.13')
        self.assertEqual(record['sdkRawExit'],1)
        def read(item):
            raw = (ROOT/item['path']).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),item['sha256'])
            return raw
        for item in record['observations'].values():
            read(item)
        for item in record['sdkResources'].values():
            read(item)
        observed = read(record['observations']['ordinary-SpaceFoxView.mc.txt']).decode()
        observed = observed.replace('System.println("BUNDLE_MATCH value="+sfrBuild.preferBundled);','')
        observed = observed.replace('if(PeerTiming.start>0&&result.mapBitmap!=null&&result.selectionHash.equals(packet.bridge["selection"]["sha256"])){System.println("ORDINARY_COMPLETE elapsedMs="+(System.getTimer()-PeerTiming.start)+" map=true selection=true totalMemory="+System.getSystemStats().totalMemory);PeerTiming.start=0;}','')
        self.assertEqual(observed,(ROOT/'watchface/source/SpaceFoxView.mc').read_text())
        timed = read(record['ordinaryLog'])
        self.assertIn(b'push=false',timed)
        self.assertIn(b'ORDINARY_COMPLETE elapsedMs=5703 map=true selection=true totalMemory=126784',timed)
        self.assertNotEqual(hashlib.sha256(timed.replace(b'elapsedMs=5703',b'elapsedMs=9999')).hexdigest(),
                            record['ordinaryLog']['sha256'])

    def test_source_bundle_has_no_private_checkout_or_environment_fallback(self):
        source = (ROOT/'tests/public_proof_inputs.py').read_text()
        self.assertNotIn('os.environ',source)
        self.assertNotIn('subprocess',source)
        self.assertNotIn('/Users/',source)
        for name in ('test_current_format_acceptance.py','test_current_native_scene_whole.py','test_native_cache_budget_whole.py'):
            text = (ROOT/'tests'/name).read_text()
            self.assertNotRegex(text,r"\[['\"]git['\"],\s*['\"]show['\"]")
            self.assertNotIn('SPACEFOX_PUBLIC_ROOT',text)
            self.assertNotIn('SPACEFOX_SDK_ROOT',text)


if __name__=='__main__':
    unittest.main()

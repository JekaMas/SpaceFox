"""Mutable proof containers must be authenticated again after a warmed reader."""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import public_proof_inputs as broker
from tests import test_current_data_convergence as convergence
from tests import test_current_format_acceptance as acceptance
from tests import test_display04_operation_trace as traces


class SourceAuthenticationRechecks(unittest.TestCase):
    def test_historical_source_match_reauthenticates_changed_or_deleted_snapshot(self):
        for change in ('changed', 'deleted'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as name:
                root = Path(name)
                snapshot = root / 'historical.mc.txt'
                snapshot.write_bytes(b'original historical source')
                digest = hashlib.sha256(snapshot.read_bytes()).hexdigest()
                source = 'watchface/source/MissingCurrentOwner.mc'
                manifest = {'inputs': {source + '@' + digest: {
                    'path': snapshot.name, 'source': source, 'sha256': digest}}}

                with patch.object(acceptance, 'ROOT', root), patch.object(broker, 'ROOT', root), patch.object(
                        broker, 'manifest', return_value=manifest):
                    reader = acceptance.CurrentFormatAcceptanceTest()
                    reader.source_matches(source, digest)
                    if change == 'changed':
                        snapshot.write_bytes(b'changed original source')
                    else:
                        snapshot.unlink()
                    with self.assertRaises((AssertionError, FileNotFoundError)):
                        reader.source_matches(source, digest)

    def test_current_route_reauthenticates_bound_proof_after_warm_probe(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            marker = root / 'historical-proof.log'
            marker.write_bytes(b'original')
            comparison = root / 'openspec/changes/spacefox-watchface/evidence/current-native-data-applicability/method-comparison.json'
            comparison.parent.mkdir(parents=True)
            comparison.write_text('{"rows":[]}')

            def authenticate():
                if marker.read_bytes() != b'original':
                    raise ValueError('bound historical proof changed')

            class CurrentPort(unittest.TestCase):
                input_stamps = {}

                @classmethod
                def setUpClass(cls):
                    authenticate()

                def test_current_304_preserves_source(self):
                    authenticate()

            with patch.object(acceptance, 'ROOT', root), patch.object(acceptance, 'ROUTE_METHODS',
                    {'transfer': ()}), patch.object(convergence, 'CurrentDataConvergenceTest', CurrentPort):
                acceptance.CurrentFormatAcceptanceTest.current_route('refreshNotModifiedCallback')
                marker.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'bound historical proof changed'):
                    acceptance.CurrentFormatAcceptanceTest.current_route('refreshNotModifiedCallback')

    def test_trace_predicates_reauthenticate_after_warmed_evidence(self):
        for function in (traces.verify_text_trace, traces.verify_font_and_mask_inputs):
            with self.subTest(function=function.__name__), tempfile.TemporaryDirectory() as name:
                root = Path(name)
                marker = root / 'bound-native-evidence.log'
                marker.write_bytes(b'original')
                for index in (0, 1):
                    locale = root / f'watchface/resources/json/Locale{index}.json'
                    locale.parent.mkdir(parents=True, exist_ok=True)
                    locale.write_text('{"face":"RobotoRegular"}')
                fonts = root / 'openspec/changes/spacefox-watchface/evidence/language-settings-whole/basic-five-finite/fonts.json'
                fonts.parent.mkdir(parents=True)
                fonts.write_text(json.dumps({'fonts': {'RobotoRegular': {'sha256':
                    '31d218ca177e4c2191134f9c14fb43027f8a38622476db14038fd8ff186f875e'}}}))

                def authenticate():
                    if marker.read_bytes() != b'original':
                        raise ValueError('bound native evidence changed')

                def bound(folder, source):
                    authenticate()
                    if folder.startswith('trace-pending'):
                        rows = []
                        for language in (0, 1):
                            for role in traces.IDS:
                                value = role if role in traces.REUSABLE else role + str(language)
                                if role == 'clock':
                                    value = '08:38'
                                if role == 'purpose':
                                    value = 'Communications' if language == 0 else 'Связь'
                                rows.append(f'D04_TRACE_{role}|{language}|{value}')
                        return '\n'.join(rows)
                    if folder == 'scale-view-454':
                        return 'target=454x454|buffer=390x390|draw=390x390|end=454.000000,454.000000|filter=0'
                    return '\n'.join(f'D04_FONT|{index}|locale={locale}|face=RobotoRegular|labelVector=true|smallVector=true|countVector=true'
                                     for index, locale in enumerate(('en', 'ru')))

                clear = getattr(function, 'cache_clear', lambda: None)
                clear()
                try:
                    with ExitStack() as stack:
                        stack.enter_context(patch.object(traces, 'ROOT', root))
                        stack.enter_context(patch.object(traces, 'bound', bound))
                        for owner in (traces.masks.NativePendingEn390MasksTest,
                                      traces.masks.NativePendingRu454MasksTest):
                            stack.enter_context(patch.object(owner, 'setUpClass', side_effect=authenticate))
                        self.assertTrue(function())
                        marker.write_bytes(b'changed')
                        with self.assertRaisesRegex(ValueError, 'bound native evidence changed'):
                            function()
                finally:
                    clear()


if __name__ == '__main__':
    unittest.main()

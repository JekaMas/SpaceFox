"""Compiler/launch custody controls with explicit fake SDK responses."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from tools import build_watchface as builder
from tools import run_runtime_regressions as runtime


class RuntimeCohortTest(unittest.TestCase):
    def root(self, path):
        for name, value in {'watchface/source/Test.mc': 'class Test {}',
                            'tools/build_watchface.py': 'builder',
                            'tools/run_runtime_regressions.py': 'runtime',
                            'locales/catalog.json': '{"locales":[]}',
                            'watchface/manifest.xml': 'manifest',
                            'watchface/monkey.jungle': 'jungle',
                            'watchface/toolchain-lock.json': '{}',
                            'watchface/api-policy.json': '{}'}.items():
            target = path / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(value)
        return path

    def receipt(self, root, folder, profile):
        folder.mkdir(parents=True, exist_ok=True)
        generated = folder / 'compile-inputs'
        generated.mkdir()
        (generated / 'manifest.xml').write_text('manifest')
        (generated / 'monkey.jungle').write_text('jungle')
        dispatch = folder / runtime.DISPATCH_INPUT
        dispatch.parent.mkdir()
        dispatch.write_text(runtime.runtime_dispatch_source())
        package = folder / 'tests.prg'
        package.write_bytes(b'compiled program')
        receipt = {'status': 'compiled', 'product': profile, 'test_scope': 'runtime',
                   'input_hashes': builder.native_build_inputs(root, tests=True, test_scope='runtime'),
                   'generated_inputs': builder.retained_compile_inputs(folder),
                   'package': str(package), 'package_sha256': builder.digest(package)}
        (folder / 'build.json').write_text(json.dumps(receipt))
        return receipt

    def observed(self, package, output, context, selectors, profile):
        output.mkdir(parents=True, exist_ok=True)
        raw = ''.join('Executing test ' + name + '...\nPASS\n' for name in selectors)
        raw += '===\nRESULTS\nTest: Status:\n'
        raw += ''.join(name + ' PASS\n' for name in selectors)
        raw += 'Ran ' + str(len(selectors)) + ' tests\n'
        raw += 'PASSED (passed=' + str(len(selectors)) + ', failed=0, errors=0)\n'
        (output / 'native-tests.log').write_text(raw)
        return {'raw': raw, 'raw_exit_code': 1, 'command': ['fake-sdk', *selectors]}

    def test_only_selected_compiler_source_directories_invalidate_build(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.root(Path(directory))
            current = builder.native_build_inputs(root, tests=True, test_scope='runtime')
            historical = root / 'watchface/runtime-b1-tests/Old.mc'
            historical.parent.mkdir()
            historical.write_text('historical code still audited separately')
            self.assertEqual(current, builder.native_build_inputs(root, tests=True, test_scope='runtime'))
            selected = root / 'watchface/stm-property-tests/New.mc'
            selected.parent.mkdir()
            selected.write_text('current compiled regression')
            self.assertNotEqual(current, builder.native_build_inputs(root, tests=True, test_scope='runtime'))

    def test_one_batch_per_profile_and_exact_reuse(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.root(Path(directory) / 'source')
            output = Path(directory) / 'results'
            with patch.object(runtime, 'PROFILES', ('fr165', 'fr165m')), \
                    patch.object(runtime, 'SELECTORS', ('one', 'two')), \
                    patch.object(runtime, 'discover', return_value={}), \
                    patch.object(runtime, 'build', side_effect=lambda folder, **kw: self.receipt(root, folder, kw['profile'])) as build, \
                    patch.object(runtime, 'observe_program', side_effect=self.observed) as observe:
                runtime.execute(root, output)
                self.assertEqual(build.call_count, 2)
                self.assertEqual(observe.call_count, 2)
                self.assertEqual(observe.call_args.args[3], ('sf000', 'sf001'))
                runtime.execute(root, output)
                self.assertEqual(build.call_count, 2)
                self.assertEqual(observe.call_count, 2)
                self.assertEqual(len(json.loads((output / 'results.json').read_text())), 4)

    def test_fresh_build_mutation_refused_before_launch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.root(Path(directory) / 'source')
            def build(folder, **kwargs):
                receipt = self.receipt(root, folder, kwargs['profile'])
                (root / 'watchface/source/New.mc').write_text('new source')
                return receipt
            with patch.object(runtime, 'PROFILES', ('fr165',)), \
                    patch.object(runtime, 'discover', return_value={}), \
                    patch.object(runtime, 'build', side_effect=build), \
                    patch.object(runtime, 'observe_program') as observe:
                with self.assertRaisesRegex(builder.BuildBlocked, 'source inputs'):
                    runtime.execute(root, Path(directory) / 'results')
                observe.assert_not_called()

    def test_alias_dispatch_mutation_is_refused_before_launch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.root(Path(directory) / 'source')
            output = Path(directory) / 'results'
            def build(folder, **kwargs):
                receipt = self.receipt(root, folder, kwargs['profile'])
                (folder / runtime.DISPATCH_INPUT).write_text('wrong selector body')
                return receipt
            with patch.object(runtime, 'PROFILES', ('fr165',)), \
                    patch.object(runtime, 'discover', return_value={}), \
                    patch.object(runtime, 'build', side_effect=build), \
                    patch.object(runtime, 'observe_program') as observe:
                with self.assertRaisesRegex(builder.BuildBlocked, 'alias mapping'):
                    runtime.execute(root, output)
                observe.assert_not_called()

    def test_source_generated_and_program_changes_during_execution_fail(self):
        for mutation in ('source', 'generated', 'program'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root = self.root(Path(directory) / 'source')
                output = Path(directory) / 'results'
                def observe(package, dest, context, selectors, profile):
                    result = self.observed(package, dest, context, selectors, profile)
                    target = {'source': root / 'watchface/source/Test.mc',
                              'generated': dest.parent / 'compile-inputs/manifest.xml',
                              'program': Path(package)}[mutation]
                    target.write_text('mutated')
                    return result
                with patch.object(runtime, 'PROFILES', ('fr165',)), \
                        patch.object(runtime, 'SELECTORS', ('one', 'two')), \
                        patch.object(runtime, 'discover', return_value={}), \
                        patch.object(runtime, 'build', side_effect=lambda folder, **kw: self.receipt(root, folder, kw['profile'])), \
                        patch.object(runtime, 'observe_program', side_effect=observe):
                    with self.assertRaises(builder.BuildBlocked):
                        runtime.execute(root, output)
                    rows = json.loads((output / 'results.json').read_text())
                    self.assertTrue(all(row['status'] == 'failed' for row in rows))
                    self.assertTrue((output / 'fr165/runtime-batch-1/native-tests.log').is_file())

    def test_compiler_input_copy_and_extra_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory) / 'temporary'
            temporary.mkdir()
            (temporary / 'manifest.xml').write_text('manifest')
            (temporary / 'monkey.jungle').write_text('jungle')
            output = Path(directory) / 'output'
            capture = builder.capture_compile_inputs(temporary, output)
            self.assertEqual(capture, builder.retained_compile_inputs(output))
            (output / 'compile-inputs/unconsumed.mc').write_text('stale')
            with self.assertRaisesRegex(builder.BuildBlocked, 'inventory'):
                builder.capture_compile_inputs(temporary, output)

    def test_previous_program_and_bindings_are_preserved_before_compile(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            package = output / 'tests.prg'
            package.write_bytes(b'old program')
            (output / 'build.json').write_text('old receipt')
            (output / 'compile.log').write_text('old compiler output')
            (output / 'compile-inputs').mkdir()
            (output / 'compile-inputs/manifest.xml').write_text('old manifest')
            previous = builder.archive_previous_build(output, package)
            self.assertFalse(package.exists())
            self.assertFalse((output / 'compile-inputs').exists())
            self.assertEqual((previous / 'tests.prg').read_bytes(), b'old program')
            self.assertEqual((previous / 'build.json').read_text(), 'old receipt')
            self.assertEqual((previous / 'compile-inputs/manifest.xml').read_text(), 'old manifest')
            self.assertIsNone(builder.archive_previous_build(output, package))

    def test_compile_mutation_preserves_log_and_refuses_receipt(self):
        for mutation in ('source', 'generated', 'missing-program', 'empty-program'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root = self.root(Path(directory) / 'source')
                output = Path(directory) / 'output'
                tree = ET.ElementTree(ET.fromstring('<iq:manifest xmlns:iq="http://www.garmin.com/xml/connectiq"><iq:application /></iq:manifest>'))
                context = {'lock': {'test_uuid': 'test', 'development_uuid': 'dev',
                                    'product': 'fr165', 'compiler_options': []},
                           'java': Path('/fake/java'), 'compiler': Path('/fake/compiler'),
                           'key': Path('/fake/key')}
                def compile(command, temporary, *, timeout):
                    self.assertIsNone(timeout)
                    target = root / 'watchface/source/Test.mc' if mutation == 'source' else temporary / 'manifest.xml'
                    if mutation == 'empty-program':
                        Path(command[command.index('-o') + 1]).write_bytes(b'')
                    elif mutation != 'missing-program':
                        target.write_text('changed during compilation')
                    return subprocess.CompletedProcess(command, 0, 'BUILD SUCCESSFUL\n')
                with patch('tools.generate_native_version.validate'), \
                        patch.object(builder, 'discover', return_value=context), \
                        patch.object(builder, 'validate_api_policy'), \
                        patch.object(builder, 'validate_manifest', return_value=tree), \
                        patch.object(builder, 'run', side_effect=compile):
                    with self.assertRaisesRegex(builder.BuildBlocked, 'fresh program' if mutation in ('missing-program', 'empty-program') else 'during compilation'):
                        builder.build(output, root=root, tests=True)
                self.assertEqual((output / 'compile.log').read_text(), 'BUILD SUCCESSFUL\n')
                self.assertFalse((output / 'build.json').exists())


if __name__ == '__main__':
    unittest.main()

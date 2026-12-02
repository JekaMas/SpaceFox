"""Local failure and recovery controls for the complete host audit."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import ast
import gzip
import importlib.util
import json
from pathlib import Path
import tempfile
import sys
import threading
from types import SimpleNamespace
from types import ModuleType
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from tools import catalog as catalog_tool
from tools import display_corpus
from tools import refresh_catalog, release
from tools import run_native_localization as localization
from tools.historical_replay import replay_destination
from tools.spacefox.publisher import StateError
from tools.spacefox import native_motion
from tools.spacefox.catalog import CatalogError, canonical_bytes


class CatalogAmendmentRecovery(unittest.TestCase):
    maxDiff = None

    def fixture(self, directory):
        root = Path(directory)
        (root / "catalog").mkdir()
        source = root / "catalog/source.json"
        source.write_bytes(canonical_bytes(dict(catalogVersion="base", curations=[])))
        supplements = []
        for name in ("first", "second"):
            path = root / (name + ".json")
            path.write_text("{}")
            supplements.append(path)
        return root, source, supplements

    def semantic_ports(self, registry=None):
        stack = ExitStack()

        def build(root, source, **kwargs):
            recipe = json.loads(Path(source).read_bytes())
            return dict(catalogVersion=recipe["catalogVersion"], inputDigests={},
                        dictionaries=dict(configurations={}, assets={}))

        stack.enter_context(patch.object(catalog_tool, "build_catalog", side_effect=build))
        stack.enter_context(patch("tools.spacefox.current_catalog.load_registry", return_value=registry))
        stack.enter_context(patch("tools.spacefox.current_catalog.validate_registry"))
        stack.enter_context(patch.object(catalog_tool, "validate_artwork_sources"))
        return stack

    def test_external_source_change_during_validation_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root, source, supplements = self.fixture(directory)
            changed = canonical_bytes(dict(catalogVersion="external", curations=[]))
            with self.semantic_ports(), patch.object(
                catalog_tool, "validate_artwork_sources",
                side_effect=lambda *args: source.write_bytes(changed),
            ):
                with self.assertRaisesRegex(CatalogError, "source changed"):
                    catalog_tool.amend_recipe(root, source, supplements[0], "first")
            self.assertEqual(source.read_bytes(), changed)
            self.assertEqual(list(source.parent.glob(".recipe-*")), [])

    def test_two_normal_amendments_preserve_both_pins(self):
        with tempfile.TemporaryDirectory() as directory:
            root, source, supplements = self.fixture(directory)
            first_waiting = threading.Event()
            release_first = threading.Event()
            second_started = threading.Event()

            def validate(root, catalog):
                if catalog["catalogVersion"] == "first":
                    first_waiting.set()
                    if not release_first.wait(5):
                        raise AssertionError("first amendment was not released")

            def second():
                second_started.set()
                return catalog_tool.amend_recipe(root, source, supplements[1], "second")

            with self.semantic_ports(), patch.object(catalog_tool, "validate_artwork_sources", side_effect=validate):
                with ThreadPoolExecutor(max_workers=2) as pool:
                    first = pool.submit(catalog_tool.amend_recipe, root, source, supplements[0], "first")
                    try:
                        self.assertTrue(first_waiting.wait(5))
                        later = pool.submit(second)
                        self.assertTrue(second_started.wait(5))
                        with self.assertRaises(TimeoutError):
                            later.result(timeout=0.2)
                    finally:
                        release_first.set()
                    first.result(timeout=5)
                    later.result(timeout=5)
            self.assertEqual(
                {row["path"] for row in json.loads(source.read_bytes())["curations"]},
                {path.name for path in supplements},
            )

    def test_failed_registry_write_is_removed_and_retry_succeeds(self):
        with tempfile.TemporaryDirectory() as directory:
            root, source, supplements = self.fixture(directory)
            original = source.read_bytes()
            original_open = Path.open

            class FailedWrite:
                def __init__(self, stream):
                    self.stream = stream

                def __enter__(self):
                    return self

                def __exit__(self, *args):
                    self.stream.close()

                def write(self, data):
                    self.stream.write(data[:1])
                    raise OSError("injected partial eligibility write")

            def failing_open(path, mode="r", *args, **kwargs):
                stream = original_open(path, mode, *args, **kwargs)
                if path.name.startswith("current-eligibility-") and mode == "xb":
                    return FailedWrite(stream)
                return stream

            with self.semantic_ports(dict(records={})):
                with patch.object(Path, "open", failing_open):
                    with self.assertRaisesRegex(OSError, "injected partial"):
                        catalog_tool.amend_recipe(root, source, supplements[0], "first")
                self.assertEqual(source.read_bytes(), original)
                self.assertEqual(list(source.parent.glob("current-eligibility-*.json")), [])
                catalog_tool.amend_recipe(root, source, supplements[0], "first")
            self.assertEqual(json.loads(source.read_bytes())["catalogVersion"], "first")
            self.assertEqual(len(list(source.parent.glob("current-eligibility-*.json"))), 1)


class CapturedCorpusRecovery(unittest.TestCase):
    maxDiff = None

    def fixture(self, directory, body):
        root = Path(directory)
        (root / "page.gz").write_bytes(gzip.compress(body))
        state = dict(complete=True, next=None, count=0, pages=[dict(
            raw="page.gz", responseSha256=display_corpus.digest(body),
            url=display_corpus.first_url(), next=None, records=[],
        )])
        (root / "collection.json").write_text(json.dumps(state))
        return root

    def test_decoded_limit_applies_before_semantic_replay(self):
        raw = json.dumps(dict(count=0, next=None, previous=None, results=[])).encode()
        for extra in (b"", b" "):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as directory:
                root = self.fixture(directory, raw + extra)
                with patch.object(display_corpus, "MAX_BYTES", len(raw)):
                    if extra:
                        with self.assertRaisesRegex(ValueError, "source response exceeds bound"):
                            display_corpus.replay_source_records(root)
                    else:
                        self.assertEqual(display_corpus.replay_source_records(root)[1], [])

    def test_collection_binding_precedes_page_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "collection.json").write_text("{}")
            corpus = root / "display-corpus.json"
            corpus.write_text(json.dumps(dict(coverage={}, provenance=dict(collectionSha256="0" * 64))))
            with patch.object(display_corpus, "replay_source_records") as replay:
                with self.assertRaisesRegex(ValueError, "collection"):
                    display_corpus.load_complete_corpus(corpus)
                replay.assert_not_called()


class MetadataExportRecovery(unittest.TestCase):
    maxDiff = None

    def ports(self, candidate):
        stack = ExitStack()
        stack.enter_context(patch.object(refresh_catalog, "tracked_executing_revision", return_value="source"))
        stack.enter_context(patch.object(refresh_catalog, "GitState"))
        publisher = stack.enter_context(patch.object(refresh_catalog, "Publisher"))
        collector = stack.enter_context(patch.object(refresh_catalog, "CatalogRefresh"))
        publisher.return_value.head = "head"
        collector.return_value.current.return_value = candidate
        return stack

    def test_new_and_identical_exports_remain_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "candidate.json"
            candidate = {"accepted": "new"}
            with self.ports(candidate):
                self.assertEqual(refresh_catalog.main(["export", "--remote", "unused", "--output", str(output)]), 0)
                accepted = output.read_bytes()
                self.assertEqual(refresh_catalog.main(["export", "--remote", "unused", "--output", str(output)]), 0)
            self.assertEqual(accepted, canonical_bytes(candidate))
            self.assertEqual(output.read_bytes(), accepted)

    def test_partial_export_write_is_removed_and_retry_succeeds(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "candidate.json"
            candidate = {"accepted": "new"}
            original_open = Path.open

            class FailedWrite:
                def __init__(self, stream):
                    self.stream = stream

                def __enter__(self):
                    return self

                def __exit__(self, *args):
                    self.stream.close()

                def write(self, data):
                    self.stream.write(data[:1])
                    raise OSError("injected partial export write")

            def failing_open(path, mode="r", *args, **kwargs):
                stream = original_open(path, mode, *args, **kwargs)
                return FailedWrite(stream) if path == output and mode == "xb" else stream

            with self.ports(candidate):
                with patch.object(Path, "open", failing_open), self.assertRaisesRegex(OSError, "partial export"):
                    refresh_catalog.main(["export", "--remote", "unused", "--output", str(output)])
                self.assertFalse(output.exists())
                self.assertEqual(refresh_catalog.main(["export", "--remote", "unused", "--output", str(output)]), 0)
            self.assertEqual(output.read_bytes(), canonical_bytes(candidate))

    def test_racing_destination_is_compared_before_success(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "candidate.json"
            original_open = Path.open
            original_exists = Path.exists
            calls = []

            def appeared(path):
                if path == output:
                    calls.append("exists")
                    if len(calls) == 1:
                        return False
                    with original_open(output, "wb") as stream:
                        stream.write(b"different accepted bytes")
                    return True
                return original_exists(path)

            def racing_open(path, mode="r", *args, **kwargs):
                if path == output and mode == "xb":
                    with original_open(output, "wb") as stream:
                        stream.write(b"different accepted bytes")
                    raise FileExistsError(str(output))
                return original_open(path, mode, *args, **kwargs)

            with patch.object(refresh_catalog, "tracked_executing_revision", return_value="source"), \
                 patch.object(refresh_catalog, "GitState"), patch.object(refresh_catalog, "Publisher") as publisher, \
                 patch.object(refresh_catalog, "CatalogRefresh") as collector, \
                 patch.object(Path, "exists", appeared), patch.object(Path, "open", racing_open):
                collector.return_value.current.return_value = {"accepted": "new"}
                publisher.return_value.head = "head"
                with self.assertRaisesRegex(StateError, "different immutable bytes"):
                    refresh_catalog.main(["export", "--remote", "unused", "--output", str(output)])
            self.assertEqual(output.read_bytes(), b"different accepted bytes")


class SigningInitializationRecovery(unittest.TestCase):
    maxDiff = None

    def fixture(self, directory):
        base = Path(directory).resolve()
        root = base / "repo"
        (root / "release").mkdir(parents=True)
        (root / "release/signing-identity.json").write_text(json.dumps(dict(
            application_uuid="ec8b7c8a8ea54ee9ac91ee6e7a674d15",
            public_key_spki_sha256=None, latest_release=None,
        )))
        return root, *(base / name for name in ("custody", "backup", "recovery"))

    def test_failed_key_inspection_preserves_generated_private_material(self):
        with tempfile.TemporaryDirectory() as directory:
            root, custody, backup, recovery = self.fixture(directory)

            def openssl(arguments, **kwargs):
                Path(arguments[arguments.index("-out") + 1]).write_bytes(b"mock private material")

            with patch.object(release, "custody_openssl", side_effect=openssl), \
                 patch.object(release, "public_key", side_effect=ValueError("injected key inspection failure")):
                with self.assertRaisesRegex(ValueError, "key inspection"):
                    release.initialize_signing_custody(custody, backup, recovery, root=root)
            self.assertEqual((custody / "generation.der").read_bytes(), b"mock private material")
            self.assertEqual((custody / "developer.der").read_bytes(), b"mock private material")

    def test_failed_backup_retains_the_verified_developer_key(self):
        with tempfile.TemporaryDirectory() as directory:
            root, custody, backup, recovery = self.fixture(directory)

            def openssl(arguments, **kwargs):
                if "-v2" in arguments:
                    raise OSError("injected backup encryption failure")
                Path(arguments[arguments.index("-out") + 1]).write_bytes(b"mock private material")

            with patch.object(release, "custody_openssl", side_effect=openssl), \
                 patch.object(release, "public_key", return_value=b"mock public material"):
                with self.assertRaisesRegex(OSError, "backup encryption"):
                    release.initialize_signing_custody(custody, backup, recovery, root=root)
            self.assertEqual((custody / "developer.der").read_bytes(), b"mock private material")
            self.assertFalse((custody / "generation.der").exists())
            self.assertTrue((recovery / "recovery-password.txt").is_file())

    def test_failed_conversion_preserves_generated_private_material(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            root = base / "repo"
            (root / "release").mkdir(parents=True)
            (root / "release/signing-identity.json").write_text(json.dumps(dict(
                application_uuid="ec8b7c8a8ea54ee9ac91ee6e7a674d15",
                public_key_spki_sha256=None, latest_release=None,
            )))
            custody, backup, recovery = (base / name for name in ("custody", "backup", "recovery"))

            def openssl(arguments, **kwargs):
                if arguments[0] == "genpkey":
                    Path(arguments[arguments.index("-out") + 1]).write_bytes(b"mock valid generated key")
                    return
                raise OSError("injected PKCS8 conversion failure")

            with patch.object(release, "custody_openssl", side_effect=openssl), \
                 patch.object(release, "public_key") as inspect:
                with self.assertRaisesRegex(OSError, "conversion failure"):
                    release.initialize_signing_custody(custody, backup, recovery, root=root)
                inspect.assert_not_called()
            self.assertEqual((custody / "generation.der").read_bytes(), b"mock valid generated key")


class NativeCohortBinding(unittest.TestCase):
    maxDiff = None

    def fixture(self, directory, during_compile=None):
        root = Path(directory) / "repo"
        for folder in ("source", "resources", "localization-tests"):
            (root / "watchface" / folder).mkdir(parents=True)
        owner = root / "watchface/source/Owner.mc"
        owner.write_text("class Owner {}")
        manifest = '<iq:manifest xmlns:iq="http://www.garmin.com/xml/connectiq"><iq:application/></iq:manifest>'
        (root / "watchface/manifest.xml").write_text(manifest)
        (root / "watchface/toolchain-lock.json").write_text("{}")
        out = Path(directory) / "cohort"
        context = dict(java="fake-java", compiler="fake-compiler", key="fake-key",
                       sdk=Path(directory) / "fake-sdk", lock=dict(compiler_options=[]))

        def compile(command, output):
            Path(command[command.index("-o") + 1]).write_bytes(b"mock compiled program")
            if during_compile:
                during_compile(owner)
            return SimpleNamespace(returncode=0, stdout="mock compilation")

        ports = ExitStack()
        ports.enter_context(patch.object(localization, "ROOT", root))
        ports.enter_context(patch.object(localization, "discover", return_value=context))
        ports.enter_context(patch.object(localization, "validate_manifest", side_effect=lambda *args: ET.ElementTree(ET.fromstring(manifest))))
        ports.enter_context(patch.object(localization, "run", side_effect=compile))
        ports.enter_context(patch.object(localization.subprocess, "check_output", side_effect=lambda args, **kwargs: "revision" if "rev-parse" in args else ""))
        return root, out, ports

    def test_build_rejects_source_changed_during_compilation(self):
        with tempfile.TemporaryDirectory() as directory:
            root, out, ports = self.fixture(directory, lambda path: path.write_text("class Changed {}"))
            with ports, self.assertRaisesRegex(RuntimeError, "changed during compilation"):
                localization.build(out)

    def test_changed_package_generated_input_or_source_inventory_refuses_launch(self):
        for defect in ("package", "generated", "added-source"):
            with self.subTest(defect=defect), tempfile.TemporaryDirectory() as directory:
                root, out, ports = self.fixture(directory)
                with ports:
                    self.assertEqual(localization.build(out), 0)
                    record = json.loads((out / "build.json").read_text())
                    if defect == "package":
                        Path(record["package"]).write_bytes(b"substituted program")
                    elif defect == "generated":
                        (out / "Cohort.mc").write_text("class Substituted {}")
                    else:
                        (root / "watchface/source/Added.mc").write_text("class Added {}")
                    with patch.object(localization, "discover", side_effect=AssertionError("launcher reached")), \
                         self.assertRaisesRegex(RuntimeError, "stale compiled native cohort"):
                        localization.execute(out, "localeSelectionPositive")


class HistoricalDestinationRecovery(unittest.TestCase):
    maxDiff = None

    def test_all_reviewed_reconstruction_routes_guard_dynamic_destinations(self):
        modules = (
            "native_device_requalification", "native_devices020_qualification",
            "native_delivery_requalification", "native_cache_port_requalification",
            "native_decoder_stream_qualification", "native_display02_requalification",
            "native_b2_022_qualification", "native_b3_023_qualification",
            "native_integration13_requalification", "native_display03_requalification",
            "native_live_020_qualification", "native_integrated016_qualification",
            "native_exact_map_requalification", "native_low_map_requalification",
            "native_ux_requalification", "native_ux03_requalification",
            "native_reminder_qualification", "native_version14_qualification",
            "native_fields018_qualification", "native_incident_requalification",
            "native_integration022_qualification", "native_site_flag_requalification",
            "native_rollover017_qualification", "native_ux02_requalification",
            "native_release_version_requalification", "native_display04_requalification",
            "native_performance021_qualification", "native_watchdog_release_qualification",
        )
        root = Path(__file__).resolve().parents[1]
        for module in modules:
            with self.subTest(module=module):
                tree = ast.parse((root / "tools" / (module + ".py")).read_text())
                self.assertTrue(any(
                    isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == "replay_destination" for node in ast.walk(tree)
                ))
                unsafe = [node.lineno for node in ast.walk(tree)
                          if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div)
                          and isinstance(node.left, ast.Name) and node.left.id in ("target", "oldroot")
                          and isinstance(node.right, ast.Name) and node.right.id != "folder"]
                self.assertEqual(unsafe, [], "unguarded dynamic reconstruction destination")

    def test_external_mutation_destinations_are_rejected_before_io(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            root = base / "reconstruction"
            root.mkdir()
            original = base / "original"
            original.mkdir()
            proof = original / "proof.txt"
            proof.write_bytes(b"retained original")
            (root / "assets").symlink_to(original, target_is_directory=True)
            (root / "leaf").symlink_to(proof)
            names = (str(proof), "../original/proof.txt", "assets/proof.txt", "assets/new.txt", "leaf")
            for name in names:
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, "historical reconstruction destination"):
                    replay_destination(root, name)
            self.assertEqual(proof.read_bytes(), b"retained original")
            self.assertEqual({path.name for path in original.iterdir()}, {"proof.txt"})

    def test_internal_nested_destination_remains_available(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            destination = replay_destination(root, "watchface/source/Owner.mc")
            self.assertEqual(destination, root / "watchface/source/Owner.mc")
            self.assertFalse(destination.parent.exists())


class ResourceBuilderRecovery(unittest.TestCase):
    maxDiff = None

    def test_wrong_renderer_refuses_before_mutating_accepted_resources(self):
        # Load the actual builder with dependency ports. This test neither
        # installs image packages nor renders or writes real repository assets.
        dependencies = {}
        for name, version in (('PIL', '13.0.0'), ('fontTools', '4.68.0'), ('brotli', '1.2.1')):
            dependency = ModuleType(name)
            dependency.__version__ = version
            dependencies[name] = dependency
        for name in ('Image', 'ImageDraw', 'ImageFont', 'ImageFilter'):
            setattr(dependencies['PIL'], name, SimpleNamespace())
        ttlib = ModuleType('fontTools.ttLib')
        ttlib.TTFont = None
        dependencies['fontTools.ttLib'] = ttlib
        maps = ModuleType('tools.native_aod_map')
        maps.outline = None
        maps.additional_maps = lambda root: []
        dependencies['tools.native_aod_map'] = maps
        path = Path(__file__).resolve().parents[1] / 'tools/build_native_resources.py'
        spec = importlib.util.spec_from_file_location('audit_resource_builder_fixture', path)
        builder = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, dependencies):
            spec.loader.exec_module(builder)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            resources = root / 'watchface/resources'
            generated = root / 'watchface/source/generated'
            for folder in (resources / 'drawables', resources / 'fonts', generated,
                           root / 'prototype/fonts', root / 'watchface/resource-inputs'):
                folder.mkdir(parents=True, exist_ok=True)
            (root / 'prototype/fonts/manifest.json').write_text('{"fonts":[]}')
            (root / 'watchface/resource-inputs/map-views.json').write_text('{"points":[]}')
            (resources / 'drawables/art_unknown.png').write_bytes(b'accepted original art')
            (resources / 'fonts/fonts.xml').write_bytes(b'accepted original font bindings')
            before = {str(path.relative_to(root)): path.read_bytes() for path in root.rglob('*') if path.is_file()}

            def child(command, **kwargs):
                if '--version' in command:
                    return 'rsvg-convert version 1.0.0'
                if command[0] == 'node':
                    return b'[]'
                return b'injected unqualified renderer output'

            with patch.object(builder, 'ROOT', root), patch.object(builder, 'RES', resources), \
                 patch.object(builder, 'GEN', generated), patch.object(builder.shutil, 'which', return_value='/mock/rsvg'), \
                 patch.object(builder, 'font', side_effect=lambda name, *args: {'name': name}), \
                 patch.object(builder.subprocess, 'check_output', side_effect=child):
                with self.assertRaisesRegex(RuntimeError, 'renderer dependency drift'):
                    builder.main()
            after = {str(path.relative_to(root)): path.read_bytes() for path in root.rglob('*') if path.is_file()}
            self.assertEqual(after, before)


class NativeClosureRecovery(unittest.TestCase):
    maxDiff = None

    def test_nested_cross_file_closure_preserves_all_bounded_files(self):
        files = {}
        for index in range(100):
            value = {'catalogPath': str(index + 1) + '.json'} if index < 99 else {}
            for _ in range(20):
                value = [value]
            files[str(index) + '.json'] = json.dumps({'nested': value}, separators=(',', ':')).encode()
        before = dict(files)
        self.assertLessEqual(len(files), 256)
        self.assertLessEqual(sum(map(len, files.values())), 1048576)
        self.assertEqual(native_motion.closure(files, ['0.json']), set(files))
        self.assertEqual(files, before)

    def fixture(self, *, bad_seen_pin=False):
        files = {'a.json': b'{"name":"a"}', 'b.json': b'{"name":"b"}',
                 'c.json': b'{"catalogPath":"root.json","name":"c"}'}

        def pin(name):
            return dict(path=name, sha256=native_motion.sha(files[name]), decodedBytes=len(files[name]))

        files['catalog.json'] = json.dumps({'child': pin('c.json')}).encode()
        repeated = pin('a.json')
        if bad_seen_pin:
            repeated['sha256'] = '0' * 64
        files['root.json'] = json.dumps({'first': pin('a.json'), 'catalogPath': 'catalog.json',
                                         'later': [repeated, pin('b.json')]}).encode()
        return files

    def test_catalog_first_depth_first_order_and_cycle_are_preserved(self):
        files = self.fixture()
        visited = []
        names = {raw: name for name, raw in files.items()}
        original = native_motion.loads_json

        def read(raw):
            visited.append(names[raw])
            return original(raw)

        with patch.object(native_motion, 'loads_json', side_effect=read):
            self.assertEqual(native_motion.closure(files, iter(['root.json'])), set(files))
        self.assertEqual(visited, ['root.json', 'catalog.json', 'c.json', 'a.json', 'b.json'])

    def test_repeated_seen_reference_still_validates_its_pin(self):
        files = self.fixture(bad_seen_pin=True)
        visited = []
        names = {raw: name for name, raw in files.items()}
        original = native_motion.loads_json

        def read(raw):
            visited.append(names[raw])
            return original(raw)

        with patch.object(native_motion, 'loads_json', side_effect=read):
            with self.assertRaisesRegex(ValueError, 'closure raw pin'):
                native_motion.closure(files, ['root.json'])
        self.assertEqual(visited, ['root.json', 'catalog.json', 'c.json', 'a.json'])


class ReleaseRaceWorkerRecovery(unittest.TestCase):
    maxDiff = None

    def test_early_build_failure_joins_each_race_writer(self):
        from tests import test_release

        methods = (
            ('test_changed_source_during_sdk_build_negative', 'source inputs changed'),
            ('test_changed_generated_inputs_during_sdk_build_negative', 'generated build inputs changed'),
        )
        original_thread = threading.Thread
        for method, reason in methods:
            with self.subTest(method=method), tempfile.TemporaryDirectory() as directory:
                case = test_release.ReleaseTest(method)
                case.base = Path(directory)
                case.root = case.base / 'source'

                def fail_build(output):
                    raise test_release.BuildBlocked(reason)

                case.build = fail_build
                abort_clock = threading.Event()
                writers = []

                def clock():
                    return 1000 if abort_clock.is_set() else 0

                def create_writer(*args, **kwargs):
                    writer = original_thread(*args, **kwargs)
                    writers.append(writer)
                    return writer

                with patch.object(test_release.time, 'monotonic', side_effect=clock), \
                     patch.object(test_release.threading, 'Thread', side_effect=create_writer):
                    try:
                        # The deliberate early refusal leaves the original
                        # race witness unobserved, so its assertion must fail.
                        with self.assertRaises(AssertionError):
                            getattr(case, method)()
                        self.assertEqual(len(writers), 1)
                        self.assertFalse(writers[0].is_alive(), 'race writer must end before its test returns')
                    finally:
                        # This also terminates the preserved pre-repair control.
                        abort_clock.set()
                        for writer in writers:
                            writer.join(timeout=2)
                        self.assertTrue(all(not writer.is_alive() for writer in writers))


if __name__ == "__main__":
    unittest.main()

"""Local failure and recovery controls for the complete host audit."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import ast
import gzip
import hashlib
import importlib.util
import re
import json
from pathlib import Path
import tempfile
import sys
import subprocess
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
            "native_settings_readability",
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

    def test_settings_reconstruction_loops_preserve_external_originals(self):
        # Execute the two actual reconstruction loops in isolation. Earlier
        # proof admission is outside this helper-only filesystem control.
        source = (Path(__file__).resolve().parents[1] /
                  "tools/native_settings_readability.py").read_text()
        tree = ast.parse(source)
        reconstruction = next(node for node in ast.walk(tree)
                              if isinstance(node, ast.With)
                              and any(isinstance(item.context_expr, ast.Call)
                                      and isinstance(item.context_expr.func, ast.Attribute)
                                      and item.context_expr.func.attr == "TemporaryDirectory"
                                      for item in node.items))
        loops = [node for node in reconstruction.body if isinstance(node, ast.For)
                 and isinstance(node.target, ast.Tuple)]
        self.assertEqual(len(loops), 2)
        code = compile(ast.Module(body=loops, type_ignores=[]),
                       "actual-settings-reconstruction-loops", "exec")
        for collection in ("priorSnapshots", "priorSupport"):
            with self.subTest(collection=collection), tempfile.TemporaryDirectory() as directory:
                base = Path(directory).resolve()
                target = base / "reconstruction"
                target.mkdir()
                original = base / "original"
                original.mkdir()
                proof = original / "proof.txt"
                proof.write_bytes(b"retained original")
                (target / "assets").symlink_to(original, target_is_directory=True)
                record = {"priorSnapshots": {}, "priorSupport": {}}
                record[collection]["assets/proof.txt"] = {"payload": b"replacement"}
                with self.assertRaisesRegex(ValueError, "historical reconstruction destination"):
                    exec(code, {"target": target, "record": record,
                                "read": lambda item: item["payload"],
                                "replay_destination": replay_destination})
                self.assertEqual(proof.read_bytes(), b"retained original")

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


class CurrentRunnerCohortRecovery(unittest.TestCase):
    maxDiff = None

    def fixture(self, directory, probe_name='current_redraw_probe.py'):
        root = Path(directory) / 'source'
        original = Path(__file__).resolve().parents[1]
        probe_relative = Path('tests/native_scene_diagnostics/current-508') / probe_name
        probe_source = (original / probe_relative).read_text()
        test_source = re.search(r"ROOT/'(watchface/current-[^']+\.mc)'", probe_source).group(1)
        for name in ('watchface/source/Main.mc', 'watchface/resources/strings/strings.xml',
                     test_source, 'watchface/toolchain-lock.json'):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('fixture')
        manifest = root / 'watchface/manifest.xml'
        manifest.write_text('<iq:manifest xmlns:iq="http://www.garmin.com/xml/connectiq"><iq:application id="fixture"/></iq:manifest>')
        catalog = root / 'locales/catalog.json'
        catalog.parent.mkdir(parents=True)
        catalog.write_text('{"locales":[{"id":"en"}]}')
        packets = root / 'tests/fixtures/watch_refresh_cache/packets.json'
        packets.parent.mkdir(parents=True)
        packets.write_text(json.dumps({'catalogs': {'initial': {}}, 'packets': {'initial': '{"publisher":{"generation":1}}', 'moved': '{}'}}))
        probe = root / probe_relative
        probe.parent.mkdir(parents=True)
        probe.write_bytes((original / probe_relative).read_bytes())
        for name in ('build_watchface.py', 'run_native_tests.py', 'native_test_cohort.py'):
            source = original / 'tools' / name
            if source.exists():
                target = root / 'tools' / name
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(source.read_bytes())
        spec = importlib.util.spec_from_file_location('audit_current_redraw_fixture', probe)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return root, module

    def test_current_inputs_bind_every_compiled_test_and_locale_recipe(self):
        with tempfile.TemporaryDirectory() as directory:
            root, module = self.fixture(directory)
            helper = root / 'watchface/current-scene-tests/Helper.mc'
            helper.write_text('module ExtraCompiledHelper {}')
            bound = module.inputs()
            self.assertIn(str(helper.relative_to(root)), bound)
            self.assertIn('locales/catalog.json', bound)
            self.assertIn('tests/native_scene_diagnostics/current-508/current_redraw_probe.py', bound)

    def test_reused_output_cannot_admit_an_old_program_after_empty_success(self):
        with tempfile.TemporaryDirectory() as directory:
            root, module = self.fixture(directory)
            output = Path(directory) / 'output'
            output.mkdir()
            program = output / 'Display02Tests.prg'
            debug = program.with_suffix('.prg.debug.xml')
            program.write_bytes(b'previous compiled program')
            debug.write_bytes(b'previous debug mapping')
            launched = []
            context = {'java': Path('/mock/java'), 'compiler': Path('/mock/compiler.jar'),
                       'key': Path('/mock/key.der'), 'sdk': Path('/mock/sdk')}

            def child(command, **kwargs):
                if '-jar' in command:
                    return SimpleNamespace(returncode=0, stdout=b'no compiler output artifact')
                launched.append(command)
                kwargs['stdout'].write('controlled parser input')
                return SimpleNamespace(returncode=1)

            with patch.object(module, 'discover', return_value=context), \
                 patch.object(module.subprocess, 'run', side_effect=child), \
                 patch.object(module, 'parse_output', return_value={'status': 'passed'}):
                with self.assertRaisesRegex(RuntimeError, 'fresh compiled program'):
                    module.run(output)
            self.assertEqual(launched, [])
            self.assertFalse(program.exists())
            saved = list((output / 'previous-compilations').glob('*/Display02Tests.prg'))
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0].read_bytes(), b'previous compiled program')
            self.assertEqual(saved[0].with_suffix('.prg.debug.xml').read_bytes(), b'previous debug mapping')
            self.assertEqual((output / 'compile.log').read_bytes(), b'no compiler output artifact')

    def test_compile_failure_timeout_and_retry_keep_original_artifacts(self):
        from tools.native_test_cohort import compile_program

        for failure in ('exit', 'timeout', 'empty'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                package = output / 'probe.prg'
                package.write_bytes(b'old program')
                debug = package.with_suffix('.prg.debug.xml')
                debug.write_bytes(b'old debug')
                command = ['compiler', '-o', str(package)]

                def failed(*args, **kwargs):
                    self.assertIsNone(kwargs["timeout"])
                    if failure == 'timeout':
                        raise subprocess.TimeoutExpired(command, 120, output=b'timeout evidence')
                    package.write_bytes(b'partial program' if failure == 'exit' else b'')
                    return SimpleNamespace(returncode=1 if failure == 'exit' else 0, stdout=b'failure evidence')

                with patch('tools.native_test_cohort.subprocess.run', side_effect=failed):
                    if failure == 'timeout':
                        with self.assertRaises(subprocess.TimeoutExpired):
                            compile_program(command, output)
                    elif failure == 'empty':
                        with self.assertRaisesRegex(RuntimeError, 'fresh compiled program'):
                            compile_program(command, output)
                    else:
                        self.assertEqual(compile_program(command, output).returncode, 1)
                history = output / 'previous-compilations'
                original = next(path for path in history.glob('*/probe.prg') if path.read_bytes() == b'old program')
                self.assertEqual(original.with_suffix('.prg.debug.xml').read_bytes(), b'old debug')
                self.assertEqual((output / 'compile.log').read_bytes(),
                                 b'timeout evidence' if failure == 'timeout' else b'failure evidence')

                def recovered(*args, **kwargs):
                    self.assertIsNone(kwargs["timeout"])
                    package.write_bytes(b'fresh program')
                    return SimpleNamespace(returncode=0, stdout=b'recovered')

                with patch('tools.native_test_cohort.subprocess.run', side_effect=recovered):
                    self.assertEqual(compile_program(command, output).returncode, 0)
                self.assertEqual(package.read_bytes(), b'fresh program')
                self.assertEqual(original.read_bytes(), b'old program')
                if failure == 'exit':
                    self.assertTrue(any(path.read_bytes() == b'partial program' for path in history.glob('*/probe.prg')))

    def test_current_generated_mutation_refuses_before_launch(self):
        for mutation in ('manifest', 'resource', 'added-test-source', 'source-drift'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root, module = self.fixture(directory)
                output = Path(directory) / 'output'
                launched = []
                context = {'java': Path('/mock/java'), 'compiler': Path('/mock/compiler.jar'),
                           'key': Path('/mock/key.der'), 'sdk': Path('/mock/sdk')}

                def child(command, **kwargs):
                    if '-jar' in command:
                        Path(command[command.index('-o') + 1]).write_bytes(b'actual compiler fixture program')
                        if mutation == 'manifest':
                            (output / 'manifest.xml').write_text('changed generated manifest')
                        elif mutation == 'resource':
                            (output / 'resources/DisplayInitial.json').write_text('changed generated JSON')
                        elif mutation == 'added-test-source':
                            (root / 'watchface/current-scene-tests/Extra.mc').write_text('module Extra {}')
                        else:
                            (root / 'watchface/source/Main.mc').write_text('changed production source')
                        return SimpleNamespace(returncode=0, stdout='mock compilation completed' if kwargs.get('text') else b'mock compilation completed')
                    launched.append(command)
                    kwargs['stdout'].write('controlled parser input')
                    return SimpleNamespace(returncode=1)

                with patch.object(module, 'discover', return_value=context), \
                     patch.object(module.subprocess, 'run', side_effect=child), \
                     patch.object(module, 'parse_output', return_value={'status': 'passed'}):
                    with self.assertRaisesRegex(RuntimeError, 'inputs|cohort|source changed'):
                        module.run(output)
                self.assertEqual(launched, [], 'refused compilation cohort must never launch')


    def test_current_package_identity_survives_launch_and_valid_receipt_reopens(self):
        for replace_package in (False, True):
            with self.subTest(replace_package=replace_package), tempfile.TemporaryDirectory() as directory:
                root, module = self.fixture(directory)
                output = Path(directory) / 'output'
                context = {'java': Path('/mock/java'), 'compiler': Path('/mock/compiler.jar'),
                           'key': Path('/mock/key.der'), 'sdk': Path('/mock/sdk')}
                program = b'actual compiler fixture program'

                def child(command, **kwargs):
                    if '-jar' in command:
                        Path(command[command.index('-o') + 1]).write_bytes(program)
                        return SimpleNamespace(returncode=0, stdout='mock compilation completed' if kwargs.get('text') else b'mock compilation completed')
                    kwargs['stdout'].write('controlled parser input')
                    return SimpleNamespace(returncode=1)

                def parsed(*args):
                    if replace_package:
                        (output / 'Display02Tests.prg').write_bytes(b'replaced after launch')
                    return {'status': 'passed'}

                with patch.object(module, 'discover', return_value=context), \
                     patch.object(module.subprocess, 'run', side_effect=child), \
                     patch.object(module, 'parse_output', side_effect=parsed):
                    if replace_package:
                        with self.assertRaisesRegex(RuntimeError, 'compiled program changed'):
                            module.run(output)
                    else:
                        module.run(output)
                        receipt = json.loads((output / 'receipt.json').read_text())
                        self.assertEqual(receipt['status'], 'passed')
                        self.assertEqual(receipt['packageSha256'], hashlib.sha256(program).hexdigest())
                        self.assertIn('generatedInputs', receipt)
                        self.assertEqual(receipt['tests'], {'status': 'passed'})
                        precompile = json.loads((output / 'precompile.json').read_text())
                        self.assertEqual(precompile['buildCommand'], receipt['buildCommand'])
                        self.assertEqual(precompile['probeSha256'], hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest())


    def test_other_batch_refuses_changed_generated_cohort_before_launch(self):
        for mutation in ('manifest', 'resource', 'added-generated-source'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root, current = self.fixture(directory)
                original = Path(__file__).resolve().parents[1]
                path = (root / 'tools/native_other_batch.py').resolve()
                path.write_bytes((original / 'tools/native_other_batch.py').read_bytes())
                jobs = root / 'tests/native-runtime/CurrentJobs.mc'
                jobs.parent.mkdir(parents=True)
                jobs.write_text('fixture')
                spec = importlib.util.spec_from_file_location('audit_other_batch_fixture', path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                output = Path(directory) / 'other-output'
                row = {'source': 'watchface/current-scene-tests/RedrawTests.mc',
                       'tests': ['displayDrawDefersResume']}
                context = {'java': Path('/mock/java'), 'compiler': Path('/mock/compiler.jar'),
                           'key': Path('/mock/key.der'), 'sdk': Path('/mock/sdk')}
                launched = []

                def child(command, **kwargs):
                    if '-jar' in command:
                        Path(command[command.index('-o') + 1]).write_bytes(b'actual compiler fixture program')
                        if mutation == 'manifest':
                            (output / 'manifest.xml').write_text('changed generated manifest')
                        elif mutation == 'resource':
                            (output / 'resources/DisplayInitial.json').write_text('changed generated JSON')
                        else:
                            (output / 'tests/Extra.mc').write_text('module Extra {}')
                        return SimpleNamespace(returncode=0, stdout='mock compilation completed' if kwargs.get('text') else b'mock compilation completed')
                    launched.append(command)
                    kwargs['stdout'].write('controlled parser input')
                    return SimpleNamespace(returncode=1)

                with patch.object(module.subprocess, 'run', side_effect=child), \
                     patch.object(module, 'parse_output', return_value={'status': 'passed'}):
                    with self.assertRaisesRegex(RuntimeError, 'inputs|cohort'):
                        module.run(row, output, context, False)
                self.assertEqual(launched, [])


    def test_receipt_verifier_requires_the_current_directed_source_closure(self):
        with tempfile.TemporaryDirectory() as directory:
            root, module = self.fixture(directory)
            output = Path(directory) / 'output'
            context = {'java': Path('/mock/java'), 'compiler': Path('/mock/compiler.jar'),
                       'key': Path('/mock/key.der'), 'sdk': Path('/mock/sdk')}
            program = b'actual compiler fixture program'

            def child(command, **kwargs):
                if '-jar' in command:
                    Path(command[command.index('-o') + 1]).write_bytes(program)
                    return SimpleNamespace(returncode=0, stdout='mock compilation completed' if kwargs.get('text') else b'mock compilation completed')
                kwargs['stdout'].write('controlled parser input')
                return SimpleNamespace(returncode=1)

            parsed = {'status': 'passed', 'expected_tests': ['displayDrawDefersResume']}
            with patch.object(module, 'discover', return_value=context), \
                 patch.object(module.subprocess, 'run', side_effect=child), \
                 patch.object(module, 'parse_output', return_value=parsed):
                module.run(output)
            receipt_path = output / 'receipt.json'
            original = json.loads(receipt_path.read_text())
            verifier = Path(__file__).resolve().parents[1] / 'tests/native_scene_diagnostics/current-508/verify_current_inputs.py'
            command = [sys.executable, str(verifier), '--public-root', str(root), '--receipt', str(receipt_path)]
            positive = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(positive.returncode, 0, positive.stderr)
            exported = Path(directory) / 'exported-receipt.json'
            exported.write_text(json.dumps(original))
            portable = subprocess.run(command[:-1] + [str(exported)], capture_output=True, text=True)
            self.assertEqual(portable.returncode, 0, portable.stderr)
            original_resource = (output / 'resources/DisplayInitial.json').read_bytes()
            mutations = ('test-source', 'runner', 'locale-recipe', 'wrong-test-name')
            for mutation in mutations:
                with self.subTest(mutation=mutation):
                    record = json.loads(json.dumps(original))
                    (output / 'Display02Tests.prg').write_bytes(program)
                    resource = output / 'resources/DisplayInitial.json'
                    resource.write_bytes(original_resource)
                    if mutation == 'test-source':
                        del record['inputHashes']['watchface/current-scene-tests/RedrawTests.mc']
                    elif mutation == 'runner':
                        del record['inputHashes']['tests/native_scene_diagnostics/current-508/current_redraw_probe.py']
                    elif mutation == 'locale-recipe':
                        del record['inputHashes']['locales/catalog.json']
                    elif mutation == 'wrong-test-name':
                        record['tests']['expected_tests'] = ['unrelated']
                    receipt_path.write_text(json.dumps(record))
                    result = subprocess.run(command, capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0, mutation + ': ' + result.stdout)


    def test_all_seven_current_routes_keep_their_receipt_contract(self):
        probes = ('clock', 'fields', 'lifecycle', 'menu', 'recovery', 'redraw', 'settings')
        for name in probes:
            with self.subTest(probe=name), tempfile.TemporaryDirectory() as directory:
                root, module = self.fixture(directory, 'current_' + name + '_probe.py')
                output = Path(directory) / 'output'
                context = {'java': Path('/mock/java'), 'compiler': Path('/mock/compiler.jar'),
                           'key': Path('/mock/key.der'), 'sdk': Path('/mock/sdk')}

                def child(command, **kwargs):
                    if '-jar' in command:
                        Path(command[command.index('-o') + 1]).write_bytes(b'actual compiler fixture program')
                        return SimpleNamespace(returncode=0, stdout='mock compilation completed' if kwargs.get('text') else b'mock compilation completed')
                    kwargs['stdout'].write('controlled parser input')
                    return SimpleNamespace(returncode=1)

                with patch.object(module, 'discover', return_value=context), \
                     patch.object(module.subprocess, 'run', side_effect=child), \
                     patch.object(module, 'parse_output', return_value={'status': 'passed'}):
                    module.run(output)
                receipt = json.loads((output / 'receipt.json').read_text())
                self.assertEqual(receipt['status'], 'passed')
                self.assertEqual(receipt['rawExit'], 1)
                self.assertEqual(receipt['tests'], {'status': 'passed'})
                self.assertEqual(receipt['inputHashes'], module.inputs())
                self.assertIn('generatedInputs', receipt)
                self.assertEqual(receipt['package'], 'Display02Tests.prg')
                precompile = json.loads((output / 'precompile.json').read_text())
                self.assertEqual(precompile['buildCommand'], receipt['buildCommand'])
                self.assertEqual((output / 'compile.log').read_bytes(), b'mock compilation completed')
                if name == 'recovery':
                    stale = json.loads((output / 'resources/DisplayStale.json').read_text())
                    self.assertEqual(json.loads(stale['raw'])['publisher']['generation'], 3)

    def test_shared_guard_accepts_an_explicit_generated_map(self):
        from tools.native_test_cohort import validate_cohort

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            package = output / 'runtime.prg'
            package.write_bytes(b'controlled runtime fixture')
            sources = {'watchface/source/Main.mc': 'source hash'}
            generated = {'manifest.xml': 'manifest hash', 'monkey.jungle': 'jungle hash'}
            record = {'inputHashes': sources, 'generatedInputs': generated,
                      'package': package.name, 'packageSha256': hashlib.sha256(package.read_bytes()).hexdigest()}
            validate_cohort(output, record, sources, current_generated=generated)
            with self.assertRaisesRegex(RuntimeError, 'generated inputs'):
                validate_cohort(output, record, sources, current_generated={**generated, 'extra.mc': 'new hash'})
            empty = dict(record, generatedInputs={})
            with self.assertRaisesRegex(RuntimeError, 'lacks source or generated'):
                validate_cohort(output, empty, sources, current_generated={})


    def test_compiler_timeout_preserves_its_complete_partial_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root, module = self.fixture(directory)
            output = Path(directory) / 'output'
            context = {'java': Path('/mock/java'), 'compiler': Path('/mock/compiler.jar'),
                       'key': Path('/mock/key.der'), 'sdk': Path('/mock/sdk')}
            raw = b'compiler started\n\xffexact partial diagnostic\n'

            def timed_out(command, **kwargs):
                raise subprocess.TimeoutExpired(command, 120, output=raw)

            with patch.object(module, 'discover', return_value=context), \
                 patch.object(module.subprocess, 'run', side_effect=timed_out):
                with self.assertRaises(subprocess.TimeoutExpired):
                    module.run(output)
            self.assertEqual((output / 'compile.log').read_bytes(), raw)
            self.assertFalse((output / 'receipt.json').exists())




class MarkerNativeAuditRecovery(unittest.TestCase):
    maxDiff = None

    @staticmethod
    def png_bytes(raw=b"\0\x11\x22\x33", *, width=1, height=1, chunks=None, color_type=2):
        import struct
        import zlib
        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data +
                    struct.pack(">I", zlib.crc32(kind + data)))
        header = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
        content = chunks if chunks is not None else [(b"IHDR", header), (b"IDAT", zlib.compress(raw)), (b"IEND", b"")]
        return b"\x89PNG\r\n\x1a\n" + b"".join(chunk(kind, data) for kind, data in content)

    def node(self, script, payload):
        result = subprocess.run(["node", "-e", script], input=json.dumps(payload),
                                capture_output=True, text=True, check=True,
                                cwd=Path(__file__).resolve().parents[1])
        return json.loads(result.stdout)

    def test_png_refuses_malformed_framing_and_scanlines(self):
        import base64
        import struct
        import zlib
        header = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
        packed = zlib.compress(b"\0\x11\x22\x33")
        valid = self.png_bytes()
        bad_crc = bytearray(valid)
        bad_crc[-1] ^= 1
        cases = {
            "crc": bytes(bad_crc),
            "missing-end": valid[:-12],
            "trailing": valid + b"extra",
            "short-row": self.png_bytes(b"\0\x11"),
            "extra-row": self.png_bytes(b"\0\x11\x22\x33\0"),
            "unknown-filter": self.png_bytes(b"\5\x11\x22\x33"),
            "compressed-tail": self.png_bytes(chunks=[(b"IHDR", header), (b"IDAT", packed + b"junk"), (b"IEND", b"")]),
            "duplicate-header": self.png_bytes(chunks=[(b"IHDR", header), (b"IHDR", header), (b"IDAT", packed), (b"IEND", b"")]),
            "header-order": self.png_bytes(chunks=[(b"IDAT", packed), (b"IHDR", header), (b"IEND", b"")]),
            "idat-order": self.png_bytes(chunks=[(b"IHDR", header), (b"IDAT", packed[:3]), (b"tEXt", b"x\0y"), (b"IDAT", packed[3:]), (b"IEND", b"")]),
            "unknown-critical": self.png_bytes(chunks=[(b"IHDR", header), (b"ABCD", b""), (b"IDAT", packed), (b"IEND", b"")]),
            "zero-size": self.png_bytes(width=0),
            "truncated-chunk": valid[:-1],
            "duplicate-end": valid + valid[-12:],
            "end-data": self.png_bytes(chunks=[(b"IHDR", header), (b"IDAT", packed), (b"IEND", b"x")]),
            "no-data": self.png_bytes(chunks=[(b"IHDR", header), (b"IEND", b"")]),
            "truncated-deflate": self.png_bytes(chunks=[(b"IHDR", header), (b"IDAT", packed[:-1]), (b"IEND", b"")]),
            "non-ascii-chunk": self.png_bytes(chunks=[(b"IHDR", header), (b"tEX\xf4", b""), (b"IDAT", packed), (b"IEND", b"")]),
            "reserved-chunk-bit": self.png_bytes(chunks=[(b"IHDR", header), (b"text", b""), (b"IDAT", packed), (b"IEND", b"")]),
            "duplicate-palette": self.png_bytes(chunks=[(b"IHDR", header), (b"PLTE", b"rgb"), (b"PLTE", b"rgb"), (b"IDAT", packed), (b"IEND", b"")]),
            "late-palette": self.png_bytes(chunks=[(b"IHDR", header), (b"IDAT", packed), (b"PLTE", b"rgb"), (b"IEND", b"")]),
        }
        payload = {name: base64.b64encode(data).decode() for name, data in cases.items()}
        payload["valid"] = base64.b64encode(valid).decode()
        for mode in range(1, 5):
            payload["valid-filter-" + str(mode)] = base64.b64encode(
                self.png_bytes(bytes([mode, 0x11, 0x22, 0x33]))).decode()
        observed = self.node("""
const fs=require('fs'),{png}=require('./tools/audit_marker_native.js');
const cases=JSON.parse(fs.readFileSync(0,'utf8')),out={};
for(const [name,b64] of Object.entries(cases)){
  try{const im=png(Buffer.from(b64,'base64'));out[name]={accepted:true,w:im.w,h:im.h,ch:im.ch,hex:im.data.toString('hex')};}
  catch(error){out[name]={accepted:false};}
}
console.log(JSON.stringify(out));
""", payload)
        self.assertEqual(observed.pop("valid"), {"accepted": True, "w": 1, "h": 1, "ch": 3, "hex": "112233"})
        for mode in range(1, 5):
            self.assertEqual(observed.pop("valid-filter-" + str(mode)),
                             {"accepted": True, "w": 1, "h": 1, "ch": 3, "hex": "112233"})
        self.assertEqual({name: row["accepted"] for name, row in observed.items()}, {name: False for name in cases})

    def test_marker_audit_rejects_external_crop_and_redecodes_current_capture(self):
        import base64
        png = base64.b64encode(self.png_bytes(raw=b"\0" + b"\x11\x22\x33" * 2 + b"\0" + b"\x11\x22\x33" * 2, width=2, height=2)).decode()
        observed = self.node("""
const fs=require('fs'),path=require('path'),os=require('os'),cp=require('child_process');
const fixture=JSON.parse(fs.readFileSync(0,'utf8')),root=fs.mkdtempSync(path.join(os.tmpdir(),'sf-marker-audit-'));
let decodes=0;
cp.execFileSync=(command,args)=>{if(command!=='/usr/bin/sips')throw Error('unexpected command');decodes++;fs.copyFileSync(args[3],args[5]);};
const {audit}=require('./tools/audit_marker_native.js');
function execute(x){
  for(let i=0;i<4;i++){
    const stem=path.join(root,String(i));fs.writeFileSync(stem+'.jpg',Buffer.from(fixture.png,'base64'));
    fs.writeFileSync(stem+'.jpg.decoded.png',Buffer.from(fixture.png,'base64'));
    fs.writeFileSync(stem+'.json',JSON.stringify({viewport:[2,2],trials:[{candidate:'a',scene:'s',size:2,on:i<2,nonMarker:{fixed:true},faceRect:{x,y:0,w:2,h:2}}]}));
  }
  const campaign={controls:[{records:[{candidate:'a',scene:'s',observation:{marker:{anchor:null}}}]}],generations:[]};
  try{return audit(campaign,root).rows[0];}catch(error){return {thrown:true,message:String(error)};}
}
try{const invalid=execute(5),valid=execute(0);console.log(JSON.stringify({invalid,valid,decodes}));}
finally{fs.rmSync(root,{recursive:true,force:true});}
""", {"png": png})
        self.assertFalse(observed["invalid"].get("passed", False))
        self.assertTrue(observed["valid"]["passed"])
        self.assertGreaterEqual(observed["decodes"], 4)


    def test_interleaved_replicas_and_repeated_audit_use_current_pixels(self):
        import base64
        def image(rgb):
            raw = b"\0" + rgb * 2 + b"\0" + rgb * 2
            return base64.b64encode(self.png_bytes(raw, width=2, height=2)).decode()
        observed = self.node("""
const fs=require('fs'),path=require('path'),os=require('os'),cp=require('child_process');
const fixture=JSON.parse(fs.readFileSync(0,'utf8')),root=fs.mkdtempSync(path.join(os.tmpdir(),'sf-marker-order-'));
let decodes=0;
cp.execFileSync=(command,args)=>{decodes++;fs.copyFileSync(args[3],args[5]);};
const {audit}=require('./tools/audit_marker_native.js');
function execute(changed){
  for(let i=0;i<4;i++){
    const stem=path.join(root,String(i)),on=i%2===0;
    fs.writeFileSync(stem+'.jpg',Buffer.from(changed&&on?fixture.red:fixture.black,'base64'));
    fs.writeFileSync(stem+'.json',JSON.stringify({viewport:[2,2],trials:[{candidate:'a',scene:'s',size:2,on,nonMarker:{fixed:true},faceRect:{x:0,y:0,w:2,h:2}}]}));
  }
  return audit({controls:[{records:[{candidate:'a',scene:'s',observation:{marker:{anchor:null}}}]}],generations:[]},root).rows[0];
}
try{console.log(JSON.stringify({first:execute(false),second:execute(true),decodes}));}
finally{fs.rmSync(root,{recursive:true,force:true});}
""", {"red": image(b"\xff\0\0"), "black": image(b"\0\0\0")})
        self.assertTrue(observed["first"]["passed"])
        self.assertFalse(observed["second"]["passed"])
        self.assertEqual(observed["second"]["maxDifference"], 255)
        self.assertEqual(observed["decodes"], 8)

    def test_partial_jpeg_conversion_releases_owned_temporary_output(self):
        observed = self.node("""
const fs=require('fs'),path=require('path'),os=require('os'),cp=require('child_process');
const root=fs.mkdtempSync(path.join(os.tmpdir(),'sf-marker-conversion-fault-')),outputs=[];
cp.execFileSync=(command,args)=>{outputs.push(args[5]);fs.writeFileSync(args[5],'partial');throw Error('injected conversion failure');};
const {audit}=require('./tools/audit_marker_native.js');
for(let i=0;i<4;i++){
  const stem=path.join(root,String(i));fs.writeFileSync(stem+'.jpg','original capture');
  fs.writeFileSync(stem+'.json',JSON.stringify({viewport:[2,2],trials:[{candidate:'a',scene:'s',size:2,on:i<2,nonMarker:{fixed:true},faceRect:{x:0,y:0,w:2,h:2}}]}));
}
let refused=false;
try{audit({controls:[{records:[{candidate:'a',scene:'s',observation:{marker:{anchor:null}}}]}],generations:[]},root);}
catch(error){refused=String(error).includes('injected conversion failure');}
try{console.log(JSON.stringify({refused,outputs:outputs.length,left:outputs.filter(file=>fs.existsSync(path.dirname(file))),original:fs.readFileSync(path.join(root,'0.jpg'),'utf8')}));}
finally{fs.rmSync(root,{recursive:true,force:true});}
""", {})
        self.assertEqual(observed, {"refused": True, "outputs": 1, "left": [], "original": "original capture"})


    def test_marker_mask_dimensions_and_channels_are_required(self):
        import base64
        def image(rgb):
            raw = b"\0" + rgb * 2 + b"\0" + rgb * 2
            return base64.b64encode(self.png_bytes(raw, width=2, height=2)).decode()
        observed = self.node("""
const fs=require('fs'),path=require('path'),os=require('os'),cp=require('child_process');
const fixture=JSON.parse(fs.readFileSync(0,'utf8')),root=fs.mkdtempSync(path.join(os.tmpdir(),'sf-marker-mask-'));
cp.execFileSync=(command,args)=>fs.copyFileSync(args[3],args[5]);
const {audit}=require('./tools/audit_marker_native.js');
for(let i=0;i<4;i++){
  const stem=path.join(root,String(i));fs.writeFileSync(stem+'.jpg',Buffer.from(i<2?fixture.white:fixture.black,'base64'));
  fs.writeFileSync(stem+'.json',JSON.stringify({viewport:[2,2],trials:[{candidate:'a',scene:'s',size:2,on:i<2,nonMarker:{fixed:true},faceRect:{x:0,y:0,w:2,h:2}}]}));
}
const badMask='data:image/png;base64,'+fixture.mask,assets={};
for(const part of ['glyph','core','halo']) assets['2/'+part+'/visible']=badMask;
const record={candidate:'a',scene:'s',assetKey:'asset',observation:{marker:{anchor:[1,1],masks:{2:{parts:{glyph:{bounds:{x:0,y:0,w:2,h:2}}}}}}}};
let refused=false,passed=false;
try{passed=audit({controls:[{records:[record]}],generations:[],assets:{asset:{assets}}},root).rows[0].passed;}
catch(error){refused=String(error).includes('mask dimensions/channels');}
for(const part of ['glyph','core','halo']) assets['2/'+part+'/visible']='data:image/png;base64,'+fixture.validMask;
const positive=audit({controls:[{records:[record]}],generations:[],assets:{asset:{assets}}},root).rows[0].passed;
try{console.log(JSON.stringify({refused,passed,positive}));}
finally{fs.rmSync(root,{recursive:true,force:true});}
""", {"white": image(b"\xff\xff\xff"), "black": image(b"\0\0\0"),
        "mask": base64.b64encode(self.png_bytes()).decode(),
        "validMask": base64.b64encode(self.png_bytes(b"\0" + b"\xff" * 8 + b"\0" + b"\xff" * 8,
                                                     width=2, height=2, color_type=6)).decode()})
        self.assertEqual(observed, {"refused": True, "passed": False, "positive": True})

    def test_null_marker_rejects_nonfinite_size_and_each_changed_replica(self):
        import base64

        def image(rgb):
            raw = b"\0" + rgb * 2 + b"\0" + rgb * 2
            return base64.b64encode(self.png_bytes(raw, width=2, height=2)).decode()

        observed = self.node("""
const fs=require('fs'),path=require('path'),os=require('os'),cp=require('child_process');
const fixture=JSON.parse(fs.readFileSync(0,'utf8')),root=fs.mkdtempSync(path.join(os.tmpdir(),'sf-marker-null-independent-'));
cp.execFileSync=(command,args)=>fs.copyFileSync(args[3],args[5]);
const {audit}=require('./tools/audit_marker_native.js');
function execute(size,changed) {
  for(let i=0;i<4;i++) {
    const stem=path.join(root,String(i));
    fs.writeFileSync(stem+'.jpg',Buffer.from(changed===i?fixture.white:fixture.black,'base64'));
    fs.writeFileSync(stem+'.json',JSON.stringify({viewport:[2,2],trials:[{
      candidate:'a',scene:'s',size,on:i<2,nonMarker:{fixed:true},faceRect:{x:0,y:0,w:2,h:2}
    }]}));
  }
  try { return {passed:audit({controls:[{records:[{candidate:'a',scene:'s',observation:{marker:{anchor:null}}}]}],generations:[]},root).rows[0].passed}; }
  catch(error) { return {passed:false,error:String(error)}; }
}
try {
  const cases={valid:execute(2,-1),invalidSize:execute('not-a-number',-1)};
  for(let replica=0;replica<4;replica++)cases['changed'+replica]=execute(2,replica);
  console.log(JSON.stringify(cases));
} finally { fs.rmSync(root,{recursive:true,force:true}); }
""", {"white": image(b"\xff\xff\xff"), "black": image(b"\0\0\0")})
        self.assertTrue(observed.pop("valid")["passed"])
        for name, result in observed.items():
            with self.subTest(case=name):
                self.assertFalse(result["passed"])

    def test_full_canvas_marker_mask_uses_bounded_numeric_reductions(self):
        import base64

        size = 390
        def image(channels, value):
            raw = (b"\0" + bytes([value]) * size * channels) * size
            return base64.b64encode(self.png_bytes(raw, width=size, height=size,
                                                   color_type=6 if channels == 4 else 2)).decode()

        observed = self.node("""
const fs=require('fs'),path=require('path'),os=require('os'),cp=require('child_process');
const fixture=JSON.parse(fs.readFileSync(0,'utf8')),root=fs.mkdtempSync(path.join(os.tmpdir(),'sf-marker-full-mask-'));
cp.execFileSync=(command,args)=>fs.copyFileSync(args[3],args[5]);
const {audit}=require('./tools/audit_marker_native.js'),size=390;
for(let i=0;i<4;i++) {
  const stem=path.join(root,String(i));fs.writeFileSync(stem+'.jpg',Buffer.from(i<2?fixture.white:fixture.black,'base64'));
  fs.writeFileSync(stem+'.json',JSON.stringify({viewport:[size,size],trials:[{candidate:'a',scene:'s',size,on:i<2,nonMarker:{fixed:true},faceRect:{x:0,y:0,w:size,h:size}}]}));
}
const assets={};for(const part of ['glyph','core','halo'])assets[size+'/'+part+'/visible']='data:image/png;base64,'+fixture.mask;
const record={candidate:'a',scene:'s',assetKey:'asset',observation:{marker:{anchor:[195,195],masks:{390:{parts:{glyph:{bounds:{x:0,y:0,w:size,h:size}}}}}}}};
try {const result=audit({controls:[{records:[record]}],generations:[],assets:{asset:{assets}}},root);console.log(JSON.stringify(result.rows[0]));}
catch(error) {console.log(JSON.stringify({passed:false,error:String(error)}));}
finally {fs.rmSync(root,{recursive:true,force:true});}
""", {'white': image(3, 255), 'black': image(3, 0), 'mask': image(4, 255)})
        self.assertTrue(observed['passed'], observed)
        for part in ('core', 'halo'):
            self.assertEqual(observed[part]['eligible'], size * size)
            self.assertEqual(observed[part]['minContrast'], 21)
            self.assertEqual(observed[part]['supportFraction'], 1)

    def test_direct_entry_declares_all_test_classes_before_unittest_main(self):
        import ast

        tree = ast.parse(Path(__file__).read_text())
        main = next(node for node in tree.body if isinstance(node, ast.If) and
                    isinstance(node.test, ast.Compare) and
                    isinstance(node.test.left, ast.Name) and node.test.left.id == '__name__')
        classes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
        self.assertTrue(all(node.end_lineno < main.lineno for node in classes))


if __name__ == "__main__":
    unittest.main()

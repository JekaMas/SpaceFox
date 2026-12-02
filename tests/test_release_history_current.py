"""Current release-history boundaries with temporary public-only port fixtures.

No signing key, SDK, custody operation or published package is exercised here.
The normal signed release separately supplies package and signature evidence.
"""
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from tools import release
from tools.build_watchface import BuildBlocked, NS

ROOT = Path(__file__).resolve().parents[1]
RETIREMENT = ROOT / "openspec/changes/audit-all-code-state-memory/evidence/retired-routes/active-route-retirement.json"


class HistoryBoundaryReached(Exception):
    """Stop immediately after history admission, before custody and export."""


class CurrentReleaseHistory(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="spacefox-current-history-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / "source"
        (self.root / "release").mkdir(parents=True)
        self.policy = json.loads((ROOT / "release/signing-identity.json").read_text())
        self.tree = ET.parse(ROOT / "watchface/manifest.xml")
        self.app = self.tree.getroot().find("iq:application", NS)
        latest_version = self.policy["latest_release"]["version"]
        current = max(release.version(latest_version), release.version(self.app.get("version")))
        self.next_version = ".".join(map(str, (*current[:2], current[2] + 1)))
        self.app.set("version", self.next_version)

        # This public-key port is synthetic. No private material is opened.
        self.public = b"current-history-public-key-port"
        self.fingerprint = hashlib.sha256(self.public).hexdigest()
        self.policy["public_key_spki_sha256"] = self.fingerprint
        self.package = self.base / "retained-fixture.iq"
        self.package.write_bytes(b"public package-content binding fixture")
        package_sha = release.digest(self.package)
        self.prior = {
            "status": "signed_candidate_built", "source_dirty": False,
            "version": latest_version, "source_revision": "a" * 40,
            "application_uuid": self.policy["application_uuid"],
            "public_key_spki_sha256": self.fingerprint,
            "package_sha256": package_sha,
            "packages": {"iq": {"path": self.package.name, "sha256": package_sha}},
        }
        self.receipt = self.base / "receipt.json"
        self.receipt.write_text(json.dumps(self.prior))
        self.policy["latest_release"] = {
            "version": latest_version, "source_revision": self.prior["source_revision"],
            "package_sha256": package_sha,
            "original_receipt_sha256": release.digest(self.receipt),
        }
        self.policy_path = self.root / "release/signing-identity.json"
        self.policy_path.write_text(json.dumps(self.policy))

    def admit(self, previous, *, public=None):
        output = self.base / "must-not-be-exported"
        with ExitStack() as stack:
            ports = {
                "source_state": {"inputs": {}},
                "discover_toolchain": {"lock": {
                    "dependencies": [], "official_uuid": self.policy["application_uuid"],
                }},
                "validate_api_policy": None,
                "validate_manifest": deepcopy(self.tree),
                "public_key": self.public if public is None else public,
            }
            for name, result in ports.items():
                stack.enter_context(patch.object(release, name, return_value=result))
            stack.enter_context(patch("tools.generate_native_version.validate", return_value=None))
            stack.enter_context(patch.object(
                release, "backup_status", side_effect=HistoryBoundaryReached,
            ))
            try:
                release.build_release(output, key=self.base / "unused-key-port", root=self.root,
                                      previous=previous)
            finally:
                self.assertFalse(output.exists())

    def test_higher_version_preserves_identity_without_claiming_migration(self):
        app = deepcopy(self.app)
        app.set("id", self.policy["application_uuid"])
        result = release.validate_previous(self.prior, app, self.fingerprint)
        self.assertEqual(result["previous_version"], self.prior["version"])
        self.assertEqual(result["previous_package_sha256"], self.prior["package_sha256"])
        self.assertFalse(result["migration_qualified"])
        self.assertFalse(result["store_downgrade_assumed"])
        for value in (self.prior["version"], self.next_version):
            with self.subTest(version=value), self.assertRaisesRegex(BuildBlocked, "strictly increase"):
                release.validate_previous(dict(self.prior, version=value),
                                          ET.Element("application", id=app.get("id"),
                                                     version=self.prior["version"]), self.fingerprint)
        for previous, fingerprint in ((dict(self.prior, application_uuid="0" * 32), self.fingerprint),
                                      (self.prior, "0" * 64)):
            with self.assertRaisesRegex(BuildBlocked, "identity/key changed"):
                release.validate_previous(previous, app, fingerprint)
        with self.assertRaisesRegex(BuildBlocked, "actual retained package"):
            release.validate_previous(dict(self.prior, package_sha256="bad"), app, self.fingerprint)

    def test_previous_receipt_checks_exact_bytes_and_safe_package_path(self):
        self.assertEqual(release.previous_release(self.receipt), self.prior)
        self.package.write_bytes(b"changed package")
        with self.assertRaisesRegex(BuildBlocked, "package is missing or changed"):
            release.previous_release(self.receipt)
        for name in ("../retained-fixture.iq", str(self.package)):
            changed = deepcopy(self.prior)
            changed["packages"]["iq"]["path"] = name
            self.receipt.write_text(json.dumps(changed))
            with self.subTest(path=name), self.assertRaisesRegex(BuildBlocked, "unsafe previous package path"):
                release.previous_release(self.receipt)

    def test_normal_history_admission_reaches_the_pre_custody_boundary(self):
        with self.assertRaises(HistoryBoundaryReached):
            self.admit(self.receipt)
        with self.assertRaisesRegex(BuildBlocked, "committed latest release"):
            self.admit(None)
        with self.assertRaisesRegex(BuildBlocked, "signing key does not match"):
            self.admit(self.receipt, public=b"different public port")
        for field in ("version", "source_revision"):
            changed = dict(self.prior, **{field: "0.0.0" if field == "version" else "b" * 40})
            self.receipt.write_text(json.dumps(changed))
            with self.subTest(field=field), self.assertRaisesRegex(BuildBlocked, "committed latest release"):
                self.admit(self.receipt)
        self.receipt.write_text(json.dumps(self.prior))
        self.policy["latest_release"]["original_receipt_sha256"] = "0" * 64
        self.policy_path.write_text(json.dumps(self.policy))
        with self.assertRaisesRegex(BuildBlocked, "committed latest release"):
            self.admit(self.receipt)


class RetiredActiveRouteBindings(unittest.TestCase):
    maxDiff = None

    def test_obsolete_entrypoints_are_absent_and_originals_are_preserved(self):
        record = json.loads(RETIREMENT.read_text())
        for row in record["routes"]:
            with self.subTest(route=row["live_path"]):
                self.assertFalse((ROOT / row["live_path"]).exists())
                original = ROOT / row["historical_source"]
                self.assertEqual(release.digest(original), row["sha256"])
                self.assertEqual(original.stat().st_size, row["bytes"])
                self.assertTrue(row["current_guarantees"])
                self.assertTrue(row["historical_boundary"])

    def test_retired_catalog_methods_preserve_originals_and_current_atomic_controls(self):
        import ast
        record = json.loads(RETIREMENT.read_text())
        self.assertEqual(len(record["retired_methods"]), 4)
        for row in record["retired_methods"]:
            with self.subTest(path=row["live_path"]):
                original = ROOT / row["historical_source"]
                self.assertEqual(release.digest(original), row["sha256"])
                self.assertEqual(original.stat().st_size, row["bytes"])
                tree = ast.parse((ROOT / row["live_path"]).read_text())
                owner = next((node for node in tree.body if isinstance(node, ast.ClassDef)
                              and node.name == row["class"]), None)
                self.assertTrue(owner is not None or not row["retained_methods"])
                current = {node.name for node in owner.body if isinstance(node, ast.FunctionDef)} if owner else set()
                self.assertTrue(set(row["methods"]).isdisjoint(current))
                self.assertTrue(set(row["retained_methods"]) <= current)
                self.assertTrue(row["current_guarantees"])
                self.assertTrue(row["historical_boundary"])


if __name__ == "__main__":
    unittest.main()

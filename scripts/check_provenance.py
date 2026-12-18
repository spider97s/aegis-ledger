"""Offline regression tests for native provenance validation."""

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from validate_provenance import BUILDKIT_TYPE, MANIFEST_TYPE, PROVENANCE_TYPE, validate

COMMIT = "a" * 40
REPO = "https://github.com/example/private"
BUILDER = f"{REPO}/actions/runs/123/attempts/1"
IMAGE = "ghcr.io/example/private"
PLATFORMS = {"amd64": "sha256:" + "b" * 64, "arm64": "sha256:" + "c" * 64}


def content(value):
    data = json.dumps(value, separators=(",", ":")).encode()
    digest = "sha256:" + hashlib.sha256(data).hexdigest()
    return data, {"digest": digest, "size": len(data)}


def fixture(change=None):
    store = {}
    entries = []
    for arch, digest in PLATFORMS.items():
        statement = {
            "_type": "https://in-toto.io/Statement/v1",
            "predicateType": PROVENANCE_TYPE,
            "subject": [
                {
                    "name": f"{IMAGE}?platform=linux/{arch}",
                    "digest": {"sha256": digest[7:]},
                }
            ],
            "predicate": {
                "buildDefinition": {
                    "buildType": BUILDKIT_TYPE,
                    "externalParameters": {
                        "configSource": {"path": "Dockerfile.delivery"}
                    },
                    "resolvedDependencies": [
                        {"uri": "pkg:docker/python", "digest": {"sha256": "d" * 64}}
                    ],
                },
                "runDetails": {
                    "builder": {"id": BUILDER},
                    "metadata": {
                        "startedOn": "2026-12-18T15:00:00Z",
                        "finishedOn": "2026-12-18T15:01:00Z",
                        "buildkit_metadata": {
                            "vcs": {"source": REPO, "revision": COMMIT}
                        },
                    },
                },
            },
        }
        runnable = {
            "digest": digest,
            "size": 1234,
            "mediaType": MANIFEST_TYPE,
            "platform": {"os": "linux", "architecture": arch},
        }
        if change and arch == "amd64":
            change("statement", statement)
        body, layer = content(statement)
        store[layer["digest"]] = body
        layer.update(
            mediaType="application/vnd.in-toto+json",
            annotations={"in-toto.io/predicate-type": PROVENANCE_TYPE},
        )
        manifest = {"schemaVersion": 2, "mediaType": MANIFEST_TYPE, "layers": [layer]}
        if change and arch == "amd64":
            change("manifest", manifest)
        body, descriptor = content(manifest)
        store[descriptor["digest"]] = body
        descriptor.update(
            mediaType=MANIFEST_TYPE,
            platform={"os": "unknown", "architecture": "unknown"},
            annotations={
                "vnd.docker.reference.type": "attestation-manifest",
                "vnd.docker.reference.digest": digest,
            },
        )
        entries.extend([runnable, descriptor])
    index = {
        "schemaVersion": 2,
        "mediaType": "application/vnd.oci.image.index.v1+json",
        "manifests": entries,
    }
    if change:
        change("index", index)
    body, descriptor = content(index)
    store[descriptor["digest"]] = body
    return store, descriptor["digest"]


class ProvenanceTests(unittest.TestCase):
    def run_fixture(self, change=None, corrupt=None, expected=None):
        store, digest = fixture(change)

        def fetch(image, requested_digest, kind):
            self.assertEqual(image, IMAGE)
            raw = store[requested_digest]
            if corrupt and corrupt(kind, requested_digest, digest):
                return raw + b" "
            return raw

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            args = (IMAGE, digest, PLATFORMS, COMMIT, REPO, BUILDER, path)
            if expected:
                with self.assertRaisesRegex(ValueError, expected):
                    validate(*args, fetch=fetch)
                self.assertFalse((path / "provenance-validation.json").exists())
            else:
                summary = validate(*args, fetch=fetch)
                self.assertEqual(
                    set(summary["platforms"]), {"linux/amd64", "linux/arm64"}
                )
                self.assertEqual((path / "index.json").read_bytes(), store[digest])
                self.assertEqual(len(list(path.glob("*.json"))), 6)

    def test_valid(self):
        self.run_fixture()

    def test_corrupted_index(self):
        self.run_fixture(
            corrupt=lambda kind, requested, root: requested == root,
            expected="digest mismatch",
        )

    def test_corrupted_attestation_manifest(self):
        self.run_fixture(
            corrupt=lambda kind, requested, root: (
                kind == "manifest" and requested != root
            ),
            expected="digest mismatch",
        )

    def test_corrupted_statement(self):
        self.run_fixture(
            corrupt=lambda kind, requested, root: kind == "blob",
            expected="digest mismatch",
        )

    def test_missing_attestation(self):
        self.run_fixture(
            lambda stage, value: (
                value["manifests"].pop(1) if stage == "index" else None
            ),
            expected="Missing platform provenance",
        )

    def test_duplicate_attestation(self):
        self.run_fixture(
            lambda stage, value: (
                value["manifests"].append(copy.deepcopy(value["manifests"][1]))
                if stage == "index"
                else None
            ),
            expected="Duplicate attestation",
        )

    def test_wrong_attestation_reference(self):
        self.run_fixture(
            lambda stage, value: (
                value["manifests"][1]["annotations"].update(
                    {"vnd.docker.reference.digest": "sha256:" + "e" * 64}
                )
                if stage == "index"
                else None
            ),
            expected="unexpected image",
        )

    def test_wrong_platform_digest(self):
        self.run_fixture(
            lambda stage, value: (
                value["manifests"][0].update(digest="sha256:" + "e" * 64)
                if stage == "index"
                else None
            ),
            expected="Platform digest mismatch",
        )

    def test_wrong_layer_predicate(self):
        self.run_fixture(
            lambda stage, value: (
                value["layers"][0]["annotations"].update(
                    {"in-toto.io/predicate-type": "https://slsa.dev/provenance/v0.2"}
                )
                if stage == "manifest"
                else None
            ),
            expected="exactly one SLSA v1 layer",
        )

    def test_wrong_subject(self):
        self.run_fixture(
            lambda stage, value: (
                value["subject"][0]["digest"].update(sha256="e" * 64)
                if stage == "statement"
                else None
            ),
            expected="subject does not match",
        )

    def test_wrong_statement_predicate(self):
        self.run_fixture(
            lambda stage, value: (
                value.update(predicateType="https://slsa.dev/provenance/v0.2")
                if stage == "statement"
                else None
            ),
            expected="expected SLSA provenance v1",
        )

    def test_wrong_builder(self):
        self.run_fixture(
            lambda stage, value: (
                value["predicate"]["runDetails"]["builder"].update(id=BUILDER + "2")
                if stage == "statement"
                else None
            ),
            expected="unexpected builder",
        )

    def test_wrong_commit(self):
        self.run_fixture(
            lambda stage, value: (
                value["predicate"]["runDetails"]["metadata"]["buildkit_metadata"][
                    "vcs"
                ].update(revision="f" * 40)
                if stage == "statement"
                else None
            ),
            expected="unexpected source revision",
        )

    def test_wrong_repository(self):
        self.run_fixture(
            lambda stage, value: (
                value["predicate"]["runDetails"]["metadata"]["buildkit_metadata"][
                    "vcs"
                ].update(source="https://github.com/other/repo")
                if stage == "statement"
                else None
            ),
            expected="unexpected source repository",
        )

    def test_wrong_dockerfile(self):
        self.run_fixture(
            lambda stage, value: (
                value["predicate"]["buildDefinition"]["externalParameters"][
                    "configSource"
                ].update(path="Dockerfile")
                if stage == "statement"
                else None
            ),
            expected="unexpected Dockerfile",
        )

    def test_missing_dependencies(self):
        self.run_fixture(
            lambda stage, value: (
                value["predicate"]["buildDefinition"].update(resolvedDependencies=[])
                if stage == "statement"
                else None
            ),
            expected="missing resolved dependencies",
        )


if __name__ == "__main__":
    unittest.main()

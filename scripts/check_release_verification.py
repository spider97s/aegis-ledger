"""Offline regression tests for the consumer release gate."""

import base64
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from check_provenance import BUILDER, COMMIT, IMAGE, PLATFORMS, REPO, fixture
from verify_release import extract_verified_sboms, json_records, verify_release


def envelope(arch, digest=None, change=None):
    statement = {
        "_type": "https://in-toto.io/Statement/v1",
        "predicateType": "https://cyclonedx.org/bom",
        "subject": [
            {"digest": {"sha256": (digest or PLATFORMS[arch]).removeprefix("sha256:")}}
        ],
        "predicate": {
            "bomFormat": "CycloneDX",
            "specVersion": "1.7",
            "metadata": {"component": {"type": "container"}},
            "components": [{"purl": f"pkg:deb/debian/libc6?arch={arch}"}],
        },
    }
    if change:
        change(statement)
    return {
        "payload": base64.b64encode(json.dumps(statement).encode()).decode(),
        "signatures": [{"sig": "synthetic"}],
    }


def records(*values):
    return json.dumps(list(values)).encode()


class ReleaseVerificationTests(unittest.TestCase):
    def test_json_records_stream_and_array(self):
        self.assertEqual(json_records(b'[{"a":1}]\n{"b":2}'), [{"a": 1}, {"b": 2}])

    def test_empty_verification_records(self):
        with self.assertRaisesRegex(ValueError, "no verified records"):
            json_records(b"[]")

    def test_signed_sbom_candidates(self):
        a = envelope("amd64")
        b = envelope("amd64", change=lambda v: v["predicate"].update(version=2))
        self.assertEqual(
            len(
                extract_verified_sboms(
                    records(a, {"dsseEnvelope": b}, a), PLATFORMS["amd64"], "amd64"
                )
            ),
            2,
        )

    def test_nonmatching_digest(self):
        with self.assertRaisesRegex(ValueError, "no matching"):
            extract_verified_sboms(
                records(envelope("amd64", PLATFORMS["arm64"])),
                PLATFORMS["amd64"],
                "amd64",
            )

    def test_wrong_architecture(self):
        with self.assertRaisesRegex(ValueError, "no matching"):
            extract_verified_sboms(
                records(envelope("arm64", PLATFORMS["amd64"])),
                PLATFORMS["amd64"],
                "amd64",
            )

    def test_mixed_architecture(self):
        def change(v):
            v["predicate"]["components"].append(
                {"purl": "pkg:deb/debian/libc6?arch=arm64"}
            )

        with self.assertRaisesRegex(ValueError, "no matching"):
            extract_verified_sboms(
                records(envelope("amd64", change=change)), PLATFORMS["amd64"], "amd64"
            )

    def test_wrong_version(self):
        with self.assertRaisesRegex(ValueError, "no matching"):
            extract_verified_sboms(
                records(
                    envelope(
                        "amd64",
                        change=lambda v: v["predicate"].update(specVersion="1.6"),
                    )
                ),
                PLATFORMS["amd64"],
                "amd64",
            )

    def test_wrong_predicate(self):
        with self.assertRaisesRegex(ValueError, "no matching"):
            extract_verified_sboms(
                records(
                    envelope("amd64", change=lambda v: v.update(predicateType="other"))
                ),
                PLATFORMS["amd64"],
                "amd64",
            )

    def test_missing_signature(self):
        value = envelope("amd64")
        value["signatures"] = []
        with self.assertRaisesRegex(ValueError, "Missing verified signature"):
            extract_verified_sboms(records(value), PLATFORMS["amd64"], "amd64")

    def test_invalid_payload(self):
        value = envelope("amd64")
        value["payload"] = "?"
        with self.assertRaisesRegex(ValueError, "Invalid DSSE"):
            extract_verified_sboms(records(value), PLATFORMS["amd64"], "amd64")

    def run_fixture(self, fail=None, wrong_builder=False):
        store, index = fixture()
        calls = []

        def fetch(image, digest, kind):
            self.assertEqual(image, IMAGE)
            return store[digest]

        def cosign(image, digest, key, attestation=False):
            calls.append((digest, attestation))
            if fail == (digest, attestation):
                raise subprocess.CalledProcessError(1, "cosign")
            if attestation:
                arch = next(a for a, d in PLATFORMS.items() if d == digest)
                return records(envelope(arch))
            return records({"verified": True})

        with tempfile.TemporaryDirectory() as directory:
            key = Path(directory) / "cosign.pub"
            key.write_text("test public key")
            evidence = Path(directory) / "evidence"
            args = (
                IMAGE,
                index,
                COMMIT,
                REPO,
                BUILDER + ("bad" if wrong_builder else ""),
                key,
                evidence,
            )
            if fail:
                with self.assertRaises(subprocess.CalledProcessError):
                    verify_release(*args, fetch=fetch, cosign=cosign)
            elif wrong_builder:
                with self.assertRaisesRegex(ValueError, "unexpected builder"):
                    verify_release(*args, fetch=fetch, cosign=cosign)
            else:
                result = verify_release(*args, fetch=fetch, cosign=cosign)
                self.assertEqual(
                    set(result["platforms"]), {"linux/amd64", "linux/arm64"}
                )
                self.assertTrue((evidence / "verification-report.json").is_file())
                self.assertTrue((evidence / "sbom-arm64-1.cdx.json").is_file())
                self.assertEqual(
                    calls,
                    [
                        (index, False),
                        (PLATFORMS["amd64"], False),
                        (PLATFORMS["amd64"], True),
                        (PLATFORMS["arm64"], False),
                        (PLATFORMS["arm64"], True),
                    ],
                )
            if fail or wrong_builder:
                self.assertFalse((evidence / "verification-report.json").exists())

    def test_full_valid_release(self):
        self.run_fixture()

    def test_invalid_platform_signature(self):
        self.run_fixture(fail=(PLATFORMS["amd64"], False))

    def test_invalid_sbom_signature(self):
        self.run_fixture(fail=(PLATFORMS["arm64"], True))

    def test_unexpected_provenance_builder(self):
        self.run_fixture(wrong_builder=True)

    def test_invalid_index_signature(self):
        _, index = fixture()
        self.run_fixture(fail=(index, False))


if __name__ == "__main__":
    unittest.main()

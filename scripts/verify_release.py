"""Verify a release's signed OCI index, platform images, SBOM and provenance.

This is a consumer-side integrity gate, not an authorization for production use.
The workflow separately checks the selected CD run and the CycloneDX schema.
"""

import argparse
import base64
import binascii
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from validate_provenance import (
    COMMIT,
    PLATFORMS,
    decode_verified,
    digest_value,
    fetch_oci,
    list_value,
    object_value,
    require,
    validate,
)

SBOM_TYPES = {"https://cyclonedx.org/bom", "http://cyclonedx.org/bom"}


def json_records(raw):
    """Cosign may emit an array or sequential JSON objects."""
    decoder = json.JSONDecoder()
    text = raw.decode("utf-8")
    records = []
    while text.strip():
        text = text.lstrip()
        value, end = decoder.raw_decode(text)
        records.extend(value if isinstance(value, list) else [value])
        text = text[end:]
    require(bool(records), "Cosign returned no verified records")
    return records


def verify_cosign(image, digest, key, attestation=False):
    command = [
        "cosign",
        "verify-attestation" if attestation else "verify",
        "--key",
        str(key),
        "--rekor-threshold=0",
        "--timestamp-threshold=0",
        "--check-claims=true",
        "--output",
        "json",
    ]
    if attestation:
        command.extend(["--type", "cyclonedx"])
    result = subprocess.run(
        [*command, f"{image}@{digest_value(digest)}"],
        check=True,
        stdout=subprocess.PIPE,
        timeout=180,
    )
    require(bool(json_records(result.stdout)), "Empty verification result")
    return result.stdout


def platform_digests(index):
    digests = {}
    for item in list_value(index.get("manifests"), "index manifests"):
        entry = object_value(item, "descriptor")
        platform = object_value(entry.get("platform"), "platform")
        if platform.get("os") != "linux":
            continue  # the provenance validator checks non-runnable descriptors
        arch = platform.get("architecture")
        require(arch in PLATFORMS, "Unexpected runnable platform")
        require(arch not in digests, "Duplicate runnable platform")
        digests[arch] = digest_value(entry.get("digest"))
    require(set(digests) == set(PLATFORMS), "Missing runnable platform")
    require(len(set(digests.values())) == 2, "Duplicate platform digest")
    return digests


def check_sbom_structure(bom, arch):
    if not isinstance(bom, dict):
        return False
    metadata = bom.get("metadata")
    if not isinstance(metadata, dict):
        return False
    container = metadata.get("component")
    components = bom.get("components")
    if (
        bom.get("bomFormat") != "CycloneDX"
        or bom.get("specVersion") != "1.7"
        or not isinstance(container, dict)
        or container.get("type") != "container"
        or not isinstance(components, list)
        or not components
    ):
        return False
    deb_arches = set()
    for component in components:
        if not isinstance(component, dict):
            return False
        purl = component.get("purl", "")
        if isinstance(purl, str) and purl.startswith("pkg:deb/"):
            deb_arches.update(parse_qs(urlsplit(purl).query).get("arch", []))
    other = "arm64" if arch == "amd64" else "amd64"
    return arch in deb_arches and other not in deb_arches


def extract_verified_sboms(raw, digest, arch):
    """Only consume envelopes returned by successful Cosign verification."""
    candidates = {}
    for record in json_records(raw):
        record = object_value(record, "verified envelope")
        envelope = object_value(record.get("dsseEnvelope", record), "DSSE envelope")
        require(
            bool(list_value(envelope.get("signatures"), "DSSE signatures")),
            "Missing verified signature",
        )
        payload = envelope.get("payload")
        require(isinstance(payload, str), "Missing DSSE payload")
        try:
            statement = object_value(
                json.loads(base64.b64decode(payload, validate=True)),
                "in-toto statement",
            )
        except (binascii.Error, UnicodeError) as exc:
            raise ValueError("Invalid DSSE payload") from exc
        if statement.get("predicateType") not in SBOM_TYPES:
            continue
        if statement.get("_type") not in (
            "https://in-toto.io/Statement/v1",
            "https://in-toto.io/Statement/v0.1",
        ):
            continue
        subjects = list_value(statement.get("subject"), "subject")
        match = any(
            object_value(
                object_value(s, "subject").get("digest"), "subject digest"
            ).get("sha256")
            == digest.removeprefix("sha256:")
            for s in subjects
        )
        bom = statement.get("predicate")
        if not match or not check_sbom_structure(bom, arch):
            continue
        canonical = json.dumps(bom, sort_keys=True, separators=(",", ":"))
        candidates[canonical] = bom
    require(bool(candidates), f"linux/{arch}: no matching signed CycloneDX 1.7 SBOM")
    # Multiple valid attestations can exist for the same immutable image digest.
    # Preserve all distinct candidates; the workflow schema-checks each of them.
    return [candidates[key] for key in sorted(candidates)]


def verify_release(
    image,
    index_digest,
    commit,
    repository,
    builder,
    key,
    output,
    fetch=fetch_oci,
    cosign=verify_cosign,
    provenance=validate,
):
    require(COMMIT.fullmatch(commit), "Invalid expected commit")
    digest_value(index_digest)
    key = Path(key)
    require(key.is_file() and key.stat().st_size > 0, "Missing trusted public key")
    output = Path(output)
    require(not output.exists(), "Evidence directory must not already exist")
    output.mkdir(parents=True)
    index_signature = cosign(image, index_digest, key)
    json_records(index_signature)
    index = decode_verified(fetch(image, index_digest, "manifest"), index_digest)
    digests = platform_digests(index)
    summary = provenance(
        image,
        index_digest,
        digests,
        commit,
        repository,
        builder,
        output / "provenance",
        fetch=fetch,
    )
    (output / "verified-image-index.json").write_bytes(index_signature)
    report = {
        "scope": "artifact integrity only; not deployment authorization",
        "image": image,
        "index_digest": index_digest,
        "commit": commit,
        "builder": builder,
        "public_key_sha256": hashlib.sha256(key.read_bytes()).hexdigest(),
        "platforms": {},
    }
    for arch in PLATFORMS:
        digest = digests[arch]
        image_signature = cosign(image, digest, key)
        json_records(image_signature)
        verified_sbom = cosign(image, digest, key, attestation=True)
        candidates = extract_verified_sboms(verified_sbom, digest, arch)
        (output / f"verified-image-{arch}.json").write_bytes(image_signature)
        (output / f"verified-sbom-{arch}.json").write_bytes(verified_sbom)
        for number, bom in enumerate(candidates, 1):
            (output / f"sbom-{arch}-{number}.cdx.json").write_text(
                json.dumps(bom, indent=2) + "\n", encoding="utf-8"
            )
        report["platforms"][f"linux/{arch}"] = {
            **summary["platforms"][f"linux/{arch}"],
            "verified_sbom_candidates": len(candidates),
        }
        print(f"linux/{arch}: signatures, SBOM binding and provenance verified")
    (output / "verification-report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in (
        "image",
        "index-digest",
        "commit",
        "repository",
        "builder",
        "key",
        "output",
    ):
        parser.add_argument(f"--{arg}", required=True)
    args = parser.parse_args()
    try:
        verify_release(
            args.image,
            args.index_digest,
            args.commit,
            args.repository,
            args.builder,
            args.key,
            args.output,
        )
    except (ValueError, TypeError, OSError, subprocess.SubprocessError) as exc:
        print(f"Release verification failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

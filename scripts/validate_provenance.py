"""Validate native BuildKit SLSA v1 provenance against the OCI index.

Run before signing the index. The CD verifies the index signature with Cosign
before publishing the evidence artifact. ORAS is only used to read OCI data.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SHA256 = re.compile(r"sha256:[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
PROVENANCE_TYPE = "https://slsa.dev/provenance/v1"
BUILDKIT_TYPE = (
    "https://github.com/moby/buildkit/blob/master/docs/attestations/slsa-definitions.md"
)
PLATFORMS = ("amd64", "arm64")
INDEX_TYPES = {
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
}
MANIFEST_TYPE = "application/vnd.oci.image.manifest.v1+json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def object_value(value, label):
    require(isinstance(value, dict), f"{label}: expected an object")
    return value


def list_value(value, label):
    require(isinstance(value, list), f"{label}: expected a list")
    return value


def digest_value(value):
    require(
        isinstance(value, str) and SHA256.fullmatch(value),
        "Invalid SHA-256 digest",
    )
    return value


def decode_verified(raw, digest, size=None):
    """Hash the original bytes, not a re-serialized JSON object."""
    require(
        "sha256:" + hashlib.sha256(raw).hexdigest() == digest_value(digest),
        "OCI content digest mismatch",
    )
    if size is not None:
        require(type(size) is int and len(raw) == size, "OCI content size mismatch")
    return object_value(json.loads(raw), "OCI content")


def fetch_oci(image, digest, kind):
    """Fetch authenticated content by digest with the existing Docker login."""
    with tempfile.TemporaryDirectory(prefix="provenance-fetch-") as directory:
        destination = Path(directory) / "content.json"
        subprocess.run(
            [
                "oras",
                kind,
                "fetch",
                "--output",
                str(destination),
                f"{image}@{digest_value(digest)}",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            timeout=90,
        )
        return destination.read_bytes()


def descriptor_size(descriptor):
    size = descriptor.get("size")
    require(type(size) is int and size > 0, "Invalid descriptor size")
    return size


def validate_statement(statement, image_digest, commit, repository, builder, arch):
    require(
        statement.get("_type")
        in ("https://in-toto.io/Statement/v1", "https://in-toto.io/Statement/v0.1"),
        f"{arch}: invalid in-toto statement",
    )
    require(
        statement.get("predicateType") == PROVENANCE_TYPE,
        f"{arch}: expected SLSA provenance v1",
    )
    subjects = list_value(statement.get("subject"), "subject")
    require(bool(subjects), f"{arch}: missing subjects")
    for subject in subjects:
        subject = object_value(subject, "subject entry")
        require(
            isinstance(subject.get("name"), str) and bool(subject["name"]),
            f"{arch}: missing subject name",
        )
        require(
            object_value(subject.get("digest"), "subject digest").get("sha256")
            == image_digest.removeprefix("sha256:"),
            f"{arch}: provenance subject does not match platform digest",
        )

    predicate = object_value(statement.get("predicate"), "predicate")
    definition = object_value(predicate.get("buildDefinition"), "buildDefinition")
    require(
        definition.get("buildType") == BUILDKIT_TYPE,
        f"{arch}: unexpected BuildKit build type",
    )
    external = object_value(definition.get("externalParameters"), "externalParameters")
    config = object_value(external.get("configSource"), "configSource")
    require(
        config.get("path") == "Dockerfile.delivery", f"{arch}: unexpected Dockerfile"
    )
    dependencies = list_value(definition.get("resolvedDependencies"), "dependencies")
    require(bool(dependencies), f"{arch}: missing resolved dependencies")
    for dependency in dependencies:
        dependency = object_value(dependency, "dependency")
        require(
            isinstance(dependency.get("uri"), str) and bool(dependency["uri"]),
            f"{arch}: invalid dependency URI",
        )
        checksums = object_value(dependency.get("digest"), "dependency digest")
        require(
            bool(checksums)
            and all(isinstance(d, str) and bool(d) for d in checksums.values()),
            f"{arch}: missing dependency digest",
        )

    details = object_value(predicate.get("runDetails"), "runDetails")
    require(
        object_value(details.get("builder"), "builder").get("id") == builder,
        f"{arch}: unexpected builder/run/attempt",
    )
    metadata = object_value(details.get("metadata"), "metadata")
    require(
        all(
            isinstance(metadata.get(k), str) and bool(metadata[k])
            for k in ("startedOn", "finishedOn")
        ),
        f"{arch}: missing build timestamps",
    )
    buildkit = object_value(metadata.get("buildkit_metadata"), "buildkit_metadata")
    vcs = object_value(buildkit.get("vcs"), "VCS")
    require(vcs.get("revision") == commit, f"{arch}: unexpected source revision")
    require(vcs.get("source") == repository, f"{arch}: unexpected source repository")
    return len(dependencies)


def validate(
    image,
    index_digest,
    platform_digests,
    commit,
    repository,
    builder,
    output,
    fetch=fetch_oci,
):
    require(COMMIT.fullmatch(commit), "Invalid validated commit SHA")
    require(set(platform_digests) == set(PLATFORMS), "Unexpected platform set")
    for digest in platform_digests.values():
        digest_value(digest)
    require(len(set(platform_digests.values())) == 2, "Duplicate platform digest")
    require(
        bool(repository) and bool(builder), "Missing expected repository or builder"
    )

    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    index_raw = fetch(image, index_digest, "manifest")
    index = decode_verified(index_raw, index_digest)
    require(index.get("schemaVersion") == 2, "Invalid index schema")
    require(index.get("mediaType") in INDEX_TYPES, "Expected a multiarch image index")

    entries = list_value(index.get("manifests"), "index manifests")
    runnable = {}
    attestations = {}
    for item in entries:
        entry = object_value(item, "index descriptor")
        digest = digest_value(entry.get("digest"))
        descriptor_size(entry)
        annotations = object_value(entry.get("annotations", {}), "annotations")
        platform = object_value(entry.get("platform"), "platform")
        if annotations.get("vnd.docker.reference.type") == "attestation-manifest":
            target = digest_value(annotations.get("vnd.docker.reference.digest"))
            require(
                target in platform_digests.values(),
                "Attestation targets an unexpected image",
            )
            require(
                platform.get("os") == "unknown"
                and platform.get("architecture") == "unknown",
                "Attestation must not be a runnable image",
            )
            require(target not in attestations, "Duplicate attestation manifest")
            attestations[target] = entry
        else:
            arch = platform.get("architecture")
            require(
                platform.get("os") == "linux" and arch in PLATFORMS,
                "Unexpected runnable platform",
            )
            require(arch not in runnable, "Duplicate runnable platform")
            require(digest == platform_digests[arch], "Platform digest mismatch")
            runnable[arch] = digest
    require(runnable == platform_digests, "Missing runnable platform")
    require(
        set(attestations) == set(platform_digests.values()),
        "Missing platform provenance attestation",
    )

    summary = {
        "image": image,
        "index_digest": index_digest,
        "commit": commit,
        "repository": repository,
        "builder": builder,
        "predicate_type": PROVENANCE_TYPE,
        "platforms": {},
    }
    files = {"index.json": index_raw}
    for arch in PLATFORMS:
        image_digest = platform_digests[arch]
        descriptor = attestations[image_digest]
        require(
            descriptor.get("mediaType") == MANIFEST_TYPE,
            f"{arch}: unexpected attestation manifest media type",
        )
        attestation_digest = descriptor["digest"]
        manifest_raw = fetch(image, attestation_digest, "manifest")
        manifest = decode_verified(
            manifest_raw, attestation_digest, descriptor_size(descriptor)
        )
        require(manifest.get("schemaVersion") == 2, f"{arch}: invalid manifest schema")
        require(
            manifest.get("mediaType") == MANIFEST_TYPE,
            f"{arch}: invalid attestation manifest",
        )
        layers = list_value(manifest.get("layers"), "attestation layers")
        matches = []
        for layer in layers:
            layer = object_value(layer, "attestation layer")
            if (
                object_value(layer.get("annotations", {}), "layer annotations").get(
                    "in-toto.io/predicate-type"
                )
                == PROVENANCE_TYPE
            ):
                matches.append(layer)
        require(len(matches) == 1, f"{arch}: expected exactly one SLSA v1 layer")
        layer = matches[0]
        require(
            layer.get("mediaType") == "application/vnd.in-toto+json",
            f"{arch}: unexpected provenance layer media type",
        )
        provenance_digest = digest_value(layer.get("digest"))
        statement_raw = fetch(image, provenance_digest, "blob")
        statement = decode_verified(
            statement_raw, provenance_digest, descriptor_size(layer)
        )
        dependency_count = validate_statement(
            statement, image_digest, commit, repository, builder, arch
        )
        files[f"attestation-manifest-{arch}.json"] = manifest_raw
        files[f"provenance-{arch}.json"] = statement_raw
        summary["platforms"][f"linux/{arch}"] = {
            "image_digest": image_digest,
            "attestation_digest": attestation_digest,
            "provenance_digest": provenance_digest,
            "resolved_dependency_count": dependency_count,
        }

    # Persist only validated content, preserving every original byte.
    for name, data in files.items():
        (output / name).write_bytes(data)
    (output / "provenance-validation.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    for arch in PLATFORMS:
        print(f"linux/{arch}: SLSA v1 provenance validated ({platform_digests[arch]})")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in (
        "image",
        "index-digest",
        "amd64-digest",
        "arm64-digest",
        "commit",
        "repository",
        "builder",
        "output",
    ):
        parser.add_argument(f"--{arg}", required=True)
    args = parser.parse_args()
    try:
        validate(
            args.image,
            args.index_digest,
            {"amd64": args.amd64_digest, "arm64": args.arm64_digest},
            args.commit,
            args.repository,
            args.builder,
            args.output,
        )
    except (ValueError, TypeError, OSError, subprocess.SubprocessError) as exc:
        print(f"Provenance validation failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

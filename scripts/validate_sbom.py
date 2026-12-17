import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft7Validator, FormatChecker
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SCHEMA_DIR = PROJECT_ROOT / "security" / "schemas" / "cyclonedx"

SCHEMA_VERSION = "1.7"

SCHEMA_FILES = (
    "bom-1.7.schema.json",
    "spdx.schema.json",
    "jsf-0.82.schema.json",
)


def load_json(path: Path) -> dict:
    """Carrega um documento JSON."""

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def create_validator() -> Draft7Validator:
    """Configura o validador com os schemas oficiais locais."""

    registry = Registry()
    schemas = {}

    for filename in SCHEMA_FILES:
        schema = load_json(SCHEMA_DIR / filename)

        Draft7Validator.check_schema(schema)

        resource = Resource.from_contents(
            schema,
            default_specification=DRAFT7,
        )

        schemas[filename] = schema

        # Registra referências HTTP e HTTPS localmente.
        for protocol in ("http", "https"):
            uri = f"{protocol}://cyclonedx.org/schema/{filename}"
            registry = registry.with_resource(uri, resource)

        # Registra também o identificador original do schema.
        if schema_id := schema.get("$id"):
            registry = registry.with_resource(
                schema_id,
                resource,
            )

    return Draft7Validator(
        schema=schemas["bom-1.7.schema.json"],
        registry=registry,
        format_checker=FormatChecker(),
    )


def validate_sbom(
    path: Path,
    validator: Draft7Validator,
) -> bool:
    """Valida um SBOM contra a especificação CycloneDX."""

    document = load_json(path)

    if not isinstance(document, dict):
        print(f"[FAIL] {path}: expected a JSON object")
        return False

    # Exige explicitamente a versão adotada pelo projeto.
    if document.get("specVersion") != SCHEMA_VERSION:
        print(f"[FAIL] {path}: expected CycloneDX {SCHEMA_VERSION}")
        return False

    errors = sorted(
        validator.iter_errors(document),
        key=lambda error: error.json_path,
    )

    if errors:
        print(f"[FAIL] {path}: {len(errors)} validation error(s)")

        for error in errors:
            print(f"  {error.json_path}: {error.message}")

        return False

    components = len(document.get("components", []))

    print(f"[PASS] {path}: CycloneDX {SCHEMA_VERSION}, {components} components")

    return True


def main() -> int:
    """Executa a validação dos arquivos informados."""

    parser = argparse.ArgumentParser(description="Validate CycloneDX SBOM reports.")

    parser.add_argument(
        "files",
        nargs="+",
        type=Path,
        help="CycloneDX JSON files to validate.",
    )

    args = parser.parse_args()

    try:
        validator = create_validator()

        results = [validate_sbom(path, validator) for path in args.files]

    except Exception as exc:
        print(f"[ERROR] SBOM validation failed: {exc}", file=sys.stderr)
        return 2

    if not all(results):
        return 1

    print("All SBOM reports passed validation.")

    return 0


if __name__ == "__main__":
    sys.exit(main())

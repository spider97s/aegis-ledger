import json
import runpy
import sys
from copy import deepcopy

import pytest
from jsonschema import Draft7Validator

from scripts import validate_sbom as sbom


@pytest.fixture(scope="module")
def validator():
    return sbom.create_validator()


@pytest.fixture
def valid_sbom():
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.7",
        "version": 1,
        "metadata": {
            "component": {
                "type": "container",
                "name": "aegis-ledger",
                "version": "0.1.0",
            }
        },
        "components": [
            {
                "type": "library",
                "name": "fastapi",
                "version": "0.139.2",
                "purl": "pkg:pypi/fastapi@0.139.2",
            }
        ],
    }


@pytest.fixture
def write_sbom(tmp_path):
    def _write(document, filename="sbom.json"):
        path = tmp_path / filename
        path.write_text(
            json.dumps(document),
            encoding="utf-8",
        )
        return path

    return _write


# Testes de carregamento de documentos JSON


def test_load_json_success(valid_sbom, write_sbom):
    path = write_sbom(valid_sbom)

    result = sbom.load_json(path)

    assert result == valid_sbom


def test_load_json_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        sbom.load_json(tmp_path / "missing.json")


def test_load_json_invalid_content(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("{invalid json}", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        sbom.load_json(path)


# Testes de configuração do validador


def test_create_validator(validator):
    assert isinstance(validator, Draft7Validator)
    assert validator.format_checker is not None
    assert validator.schema["type"] == "object"


def test_create_validator_missing_schema(monkeypatch, tmp_path):
    monkeypatch.setattr(sbom, "SCHEMA_DIR", tmp_path)

    with pytest.raises(FileNotFoundError):
        sbom.create_validator()


def test_create_validator_invalid_schema(monkeypatch, tmp_path):
    monkeypatch.setattr(sbom, "SCHEMA_DIR", tmp_path)

    path = tmp_path / sbom.SCHEMA_FILES[0]
    path.write_text(
        json.dumps({"type": "invalid-type"}),
        encoding="utf-8",
    )

    from jsonschema.exceptions import SchemaError

    with pytest.raises(SchemaError):
        sbom.create_validator()


# Testes de validação de SBOM


def test_validate_sbom_success(
    valid_sbom,
    write_sbom,
    validator,
    capsys,
):
    path = write_sbom(valid_sbom)

    result = sbom.validate_sbom(path, validator)

    output = capsys.readouterr()

    assert result is True
    assert "[PASS]" in output.out
    assert "CycloneDX 1.7" in output.out
    assert "1 components" in output.out


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("bomFormat", "INVALID"),
        ("specVersion", "1.0"),
        ("specVersion", "0.0"),
        ("specVersion", None),
        ("version", "invalid"),
        ("components", "invalid"),
        ("components", {}),
        ("metadata", "invalid"),
    ],
)
def test_validate_sbom_invalid_fields(
    field,
    value,
    valid_sbom,
    write_sbom,
    validator,
    capsys,
):
    document = deepcopy(valid_sbom)
    document[field] = value

    path = write_sbom(document)

    assert sbom.validate_sbom(path, validator) is False
    assert "[FAIL]" in capsys.readouterr().out


@pytest.mark.parametrize(
    "field",
    ["bomFormat", "specVersion"],
)
def test_validate_sbom_missing_required_field(
    field,
    valid_sbom,
    write_sbom,
    validator,
):
    document = deepcopy(valid_sbom)
    del document[field]

    path = write_sbom(document)

    assert sbom.validate_sbom(path, validator) is False


@pytest.mark.parametrize(
    "document",
    [[], "invalid", 123, None, True],
)
def test_validate_sbom_not_object(
    document,
    write_sbom,
    validator,
    capsys,
):
    path = write_sbom(document)

    assert sbom.validate_sbom(path, validator) is False
    assert "expected a JSON object" in capsys.readouterr().out


@pytest.mark.parametrize(
    "component",
    [
        {"type": "library"},
        {"name": "fastapi"},
        {"type": "invalid", "name": "fastapi"},
        {"type": "library", "name": 123},
    ],
)
def test_validate_sbom_invalid_component(
    component,
    valid_sbom,
    write_sbom,
    validator,
):
    document = deepcopy(valid_sbom)
    document["components"] = [component]

    path = write_sbom(document)

    assert sbom.validate_sbom(path, validator) is False


@pytest.mark.parametrize(
    ("license_id", "expected"),
    [
        ("MIT", True),
        ("Apache-2.0", True),
        ("INVALID-SPDX-LICENSE", False),
    ],
)
def test_validate_sbom_spdx_license(
    license_id,
    expected,
    valid_sbom,
    write_sbom,
    validator,
):
    document = deepcopy(valid_sbom)

    document["components"][0]["licenses"] = [
        {
            "license": {
                "id": license_id,
            }
        }
    ]

    path = write_sbom(document)

    assert sbom.validate_sbom(path, validator) is expected


def test_validate_sbom_invalid_timestamp(
    valid_sbom,
    write_sbom,
    validator,
):
    document = deepcopy(valid_sbom)
    document["metadata"]["timestamp"] = "invalid-date"

    path = write_sbom(document)

    assert sbom.validate_sbom(path, validator) is False


def test_validate_sbom_multiple_errors(
    valid_sbom,
    write_sbom,
    validator,
    capsys,
):
    document = deepcopy(valid_sbom)
    document["bomFormat"] = "INVALID"
    document["components"] = "invalid"

    path = write_sbom(document)

    assert sbom.validate_sbom(path, validator) is False

    output = capsys.readouterr().out

    assert "$.bomFormat" in output
    assert "$.components" in output


# Testes da interface CLI e dos exit codes


def test_main_success(
    monkeypatch,
    valid_sbom,
    write_sbom,
    capsys,
):
    path = write_sbom(valid_sbom)

    monkeypatch.setattr(
        sys,
        "argv",
        ["validate_sbom.py", str(path)],
    )

    assert sbom.main() == 0
    assert "All SBOM reports passed" in capsys.readouterr().out


def test_main_multiple_valid_sboms(
    monkeypatch,
    valid_sbom,
    write_sbom,
):
    amd64 = write_sbom(valid_sbom, "amd64.json")
    arm64 = write_sbom(valid_sbom, "arm64.json")

    monkeypatch.setattr(
        sys,
        "argv",
        ["validate_sbom.py", str(amd64), str(arm64)],
    )

    assert sbom.main() == 0


def test_main_invalid_sbom(
    monkeypatch,
    valid_sbom,
    write_sbom,
):
    document = deepcopy(valid_sbom)
    document["bomFormat"] = "INVALID"

    path = write_sbom(document)

    monkeypatch.setattr(
        sys,
        "argv",
        ["validate_sbom.py", str(path)],
    )

    assert sbom.main() == 1


def test_main_mixed_results(
    monkeypatch,
    valid_sbom,
    write_sbom,
    capsys,
):
    valid_path = write_sbom(valid_sbom, "valid.json")

    document = deepcopy(valid_sbom)
    document["components"] = "invalid"

    invalid_path = write_sbom(document, "invalid.json")

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "validate_sbom.py",
            str(valid_path),
            str(invalid_path),
        ],
    )

    assert sbom.main() == 1

    output = capsys.readouterr().out

    assert "[PASS]" in output
    assert "[FAIL]" in output


def test_main_file_not_found(
    monkeypatch,
    tmp_path,
    capsys,
):
    monkeypatch.setattr(
        sys,
        "argv",
        ["validate_sbom.py", str(tmp_path / "missing.json")],
    )

    assert sbom.main() == 2
    assert "[ERROR]" in capsys.readouterr().err


def test_main_invalid_json(
    monkeypatch,
    tmp_path,
    capsys,
):
    path = tmp_path / "invalid.json"
    path.write_text("{invalid json}", encoding="utf-8")

    monkeypatch.setattr(
        sys,
        "argv",
        ["validate_sbom.py", str(path)],
    )

    assert sbom.main() == 2
    assert "[ERROR]" in capsys.readouterr().err


def test_main_validator_failure(
    monkeypatch,
    valid_sbom,
    write_sbom,
    capsys,
):
    path = write_sbom(valid_sbom)

    def raise_error():
        raise RuntimeError("Validator initialization failed")

    monkeypatch.setattr(sbom, "create_validator", raise_error)

    monkeypatch.setattr(
        sys,
        "argv",
        ["validate_sbom.py", str(path)],
    )

    assert sbom.main() == 2

    output = capsys.readouterr().err

    assert "[ERROR]" in output
    assert "Validator initialization failed" in output


def test_main_without_arguments(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["validate_sbom.py"],
    )

    with pytest.raises(SystemExit) as exc:
        sbom.main()

    assert exc.value.code == 2


def test_create_validator_schema_without_id(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(sbom, "SCHEMA_DIR", tmp_path)

    for filename in sbom.SCHEMA_FILES:
        schema = {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "type": "object",
        }

        path = tmp_path / filename
        path.write_text(
            json.dumps(schema),
            encoding="utf-8",
        )

    validator = sbom.create_validator()

    assert isinstance(validator, Draft7Validator)
    assert validator.is_valid({})
    assert not validator.is_valid([])


def test_script_entrypoint(
    monkeypatch,
    valid_sbom,
    write_sbom,
    capsys,
):
    path = write_sbom(valid_sbom)

    monkeypatch.setattr(
        sys,
        "argv",
        ["validate_sbom.py", str(path)],
    )

    with pytest.raises(SystemExit) as exc:
        runpy.run_path(
            sbom.__file__,
            run_name="__main__",
        )

    assert exc.value.code == 0

    output = capsys.readouterr()

    assert "[PASS]" in output.out
    assert "All SBOM reports passed validation." in output.out

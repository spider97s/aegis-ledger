from copy import deepcopy
from http import HTTPStatus
from typing import Any

from app.schemas.error import ProblemDetails


def _inline_problem_schema() -> dict[str, Any]:

    schema = ProblemDetails.model_json_schema(mode="serialization")
    definitions = schema.pop("$defs", {})

    def inline(node: Any) -> Any:
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/$defs/"):
                name = ref.removeprefix("#/$defs/")
                return inline(
                    {
                        **deepcopy(definitions[name]),
                        **{key: value for key, value in node.items() if key != "$ref"},
                    }
                )
            return {key: inline(value) for key, value in node.items()}
        if isinstance(node, list):
            return [inline(value) for value in node]
        return node

    return inline(schema)


def problem_responses(*statuses: int) -> dict[int, dict[str, Any]]:
    """Use em responses= de APIRouter ou no decorador de um endpoint."""
    result: dict[int, dict[str, Any]] = {}
    for status in statuses:
        if not 400 <= status <= 599:
            raise ValueError("Somente status HTTP 4xx e 5xx são aceitos")
        try:
            description = HTTPStatus(status).phrase
        except ValueError:
            description = "HTTP Error"
        result[status] = {
            "description": description,
            "content": {
                "application/problem+json": {"schema": _inline_problem_schema()}
            },
        }
    return result

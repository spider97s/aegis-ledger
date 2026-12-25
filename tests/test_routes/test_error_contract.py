from app.api.routes.exception_handlers import PROBLEM_MEDIA_TYPE
from app.exceptions.base import ApplicationError


def test_factory_registers_handlers(test_app):
    assert ApplicationError in test_app.exception_handlers


def test_missing_route_has_problem_contract(client):
    response = client.get("/not-a-real-endpoint")
    body = response.json()
    assert response.status_code == 404
    assert response.headers["content-type"].startswith(PROBLEM_MEDIA_TYPE)
    assert response.headers["x-request-id"] == body["request_id"]
    assert body["code"] == "NOT_FOUND"


def test_router_openapi_documents_problem_details(test_app):
    paths = test_app.openapi()["paths"]
    for path, method, error_status in [
        ("/user/register", "post", "409"),
        ("/user/login", "post", "401"),
        ("/account/{id}", "get", "404"),
        ("/transaction/deposit/{source_account_id}", "post", "422"),
        ("/statement/{id}", "post", "403"),
        ("/admin/users/{user_id}", "get", "404"),
    ]:
        content = paths[path][method]["responses"][error_status]["content"]
        assert PROBLEM_MEDIA_TYPE in content


def test_real_application_rate_limit_is_correlated(client, monkeypatch):
    from unittest.mock import AsyncMock

    from app.core.rate_limiter import RateLimitResult

    monkeypatch.setattr(
        client.app.state.rate_limiter,
        "check",
        AsyncMock(
            return_value=RateLimitResult(
                allowed=False, limit=100, remaining=0, retry_after=5, reset_after=5
            )
        ),
    )
    response = client.get("/health/")
    body = response.json()
    assert response.status_code == 429
    assert response.headers["x-request-id"] == body["request_id"]
    assert response.headers["Retry-After"] == "5"
    assert body["retry_after"] == 5

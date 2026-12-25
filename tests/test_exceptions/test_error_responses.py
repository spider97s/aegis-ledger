import json
import unittest

from fastapi import FastAPI

from app.api.routes.error_responses import problem_responses


class TestErrorResponses(unittest.TestCase):
    def test_openapi_has_problem_media_type_and_no_unresolved_local_refs(self):
        app = FastAPI()

        @app.get("/test/{value}", responses=problem_responses(404, 422, 500))
        def route(value: int):
            return {"value": value}

        responses = app.openapi()["paths"]["/test/{value}"]["get"]["responses"]
        for status in ("404", "422", "500"):
            with self.subTest(status=status):
                content = responses[status]["content"]
                self.assertIn("application/problem+json", content)
                self.assertNotIn("application/json", content)
                schema = content["application/problem+json"]["schema"]
                self.assertIn("request_id", schema["properties"])
                self.assertNotIn("#/$defs/", json.dumps(schema))

    def test_reject_success_status(self):
        with self.assertRaises(ValueError):
            problem_responses(200)

import unittest

import routes.semantic_router as semantic_router_route
from main import app
from semantic_router.models import SearchResult
from semantic_router.service import SemanticRouterDecision, SemanticRouterError


class FakeSemanticRouterService:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str | None]] = []
        self.error: Exception | None = None
        self.decision = SemanticRouterDecision(
            status="success",
            best=SearchResult(
                id="courses",
                path="/courses",
                title="Курсы",
                score=0.91,
                metadata={"role": "all"},
            ),
            options=[],
            reranker_used=False,
            timings_ms={"total": 1.0},
        )

    def search(self, query: str, *, user_role: str | None = None) -> SemanticRouterDecision:
        self.calls.append((query, user_role))
        if self.error is not None:
            raise self.error
        return self.decision


class SemanticRouterApiIntegrationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.fake_service = FakeSemanticRouterService()
        semantic_router_route._SEMANTIC_ROUTER_SERVICE = self.fake_service
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def tearDown(self) -> None:
        semantic_router_route._SEMANTIC_ROUTER_SERVICE = None

    def _login_as(self, username: str) -> None:
        with self.client.session_transaction() as session:
            session["user"] = username

    def test_search_requires_authenticated_session(self) -> None:
        response = self.client.post("/api/semantic-router/search", json={"query": "курсы"})

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["status"], "error")
        self.assertEqual(self.fake_service.calls, [])

    def test_search_rejects_invalid_payload_before_service_call(self) -> None:
        self._login_as("student")

        missing_query = self.client.post("/api/semantic-router/search", json={})
        empty_query = self.client.post("/api/semantic-router/search", json={"query": "   "})
        too_long_query = self.client.post("/api/semantic-router/search", json={"query": "x" * 513})

        self.assertEqual(missing_query.status_code, 400)
        self.assertEqual(empty_query.status_code, 400)
        self.assertEqual(too_long_query.status_code, 400)
        self.assertEqual(self.fake_service.calls, [])

    def test_search_returns_success_and_passes_student_role(self) -> None:
        self._login_as("student")

        response = self.client.post("/api/semantic-router/search", json={"query": "  покажи курсы  "})

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["status"], "success")
        self.assertEqual(payload["path"], "/courses")
        self.assertEqual(self.fake_service.calls, [("покажи курсы", "student")])

    def test_search_passes_admin_role(self) -> None:
        self._login_as("admin")

        response = self.client.post("/api/semantic-router/search", json={"query": "админка"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.fake_service.calls, [("админка", "admin")])

    def test_search_reports_runtime_unavailable_as_503(self) -> None:
        self._login_as("student")
        self.fake_service.error = SemanticRouterError("Qdrant is unavailable")

        response = self.client.post("/api/semantic-router/search", json={"query": "курсы"})

        self.assertEqual(response.status_code, 503)
        payload = response.get_json()
        self.assertEqual(payload["status"], "unavailable")
        self.assertIn("error_id", payload)


if __name__ == "__main__":
    unittest.main()

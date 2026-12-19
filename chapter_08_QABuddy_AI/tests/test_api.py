"""API contract tests, without a running vector database or model services."""
import sys
import types
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

# The API's external dependencies are replaced before importing the app.
generate = types.ModuleType("backend.generate")
generate.answer = lambda question, chunks: {"answer": "test", "citations": []}
retrieval = types.ModuleType("backend.retrieval")
retrieval.retrieve = lambda *args, **kwargs: []
retrieval.source_label = lambda payload: "test"
upsert = types.ModuleType("ingest.embed_and_upsert")
upsert.get_client = lambda: None
with patch.dict(sys.modules, {
    "backend.generate": generate,
    "backend.retrieval": retrieval,
    "ingest.embed_and_upsert": upsert,
}):
    from backend import main


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        self.key = patch.object(main.config, "BACKEND_KEY", "test-secret")
        self.key.start()
        self.addCleanup(self.key.stop)

    def test_authentication_applies_to_both_endpoints(self):
        self.assertEqual(self.client.get("/health").status_code, 401)
        self.assertEqual(self.client.post("/ask", json={"question": "hello"},
                                          headers={"X-QAB-Key": "wrong"}).status_code, 401)

    def test_local_development_can_disable_authentication(self):
        with patch.object(main.config, "BACKEND_KEY", ""), patch.object(main, "retrieve", return_value=[]):
            self.assertEqual(self.client.post("/ask", json={"question": "hello"}).status_code, 200)

    def test_empty_retrieval_and_question_limit(self):
        headers = {"X-QAB-Key": "test-secret"}
        with patch.object(main, "retrieve", return_value=[]):
            response = self.client.post("/ask", json={"question": "hello"}, headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["sources"], [])
        self.assertEqual(self.client.post("/ask", json={"question": "x" * 4001}, headers=headers).status_code, 422)

    def test_internal_error_is_not_exposed(self):
        with patch.object(main, "retrieve", side_effect=RuntimeError("internal secret")):
            response = self.client.post("/ask", json={"question": "hello"},
                                        headers={"X-QAB-Key": "test-secret"})
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("internal secret", response.text)

    def test_successful_answer_includes_sources(self):
        chunks = [{"payload": {"text": "A test case", "source_type": "test_case"}, "score": 0.9}]
        with patch.object(main, "retrieve", return_value=chunks), \
             patch.object(main, "generate_answer", return_value={"answer": "Result [1]", "citations": [1]}):
            response = self.client.post("/ask", json={"question": "hello"},
                                        headers={"X-QAB-Key": "test-secret"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["answer"], "Result [1]")
        self.assertEqual(response.json()["sources"][0]["text"], "A test case")


if __name__ == "__main__":
    unittest.main()
from fastapi.testclient import TestClient

from src.main import app

# Not used as a context manager, so startup does not connect to Neo4j.
client = TestClient(app)


def test_blank_text_returns_400() -> None:
    body = {"doc_id": "blank", "title": "Blank", "content": "   "}
    assert client.post("/api/v1/rag/ingest/text", json=body).status_code == 400


def test_blank_file_returns_400() -> None:
    files = {"file": ("blank.txt", b"   ")}
    assert client.post("/api/v1/rag/ingest/file", files=files).status_code == 400

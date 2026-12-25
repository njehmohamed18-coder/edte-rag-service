import pytest
from test_ingestion_linking import RecordingNeo4jClient

from src.graph.repository import GraphRAGRepository
from src.services.embeddings import EmbeddingService
from src.services.ingestion import IngestionService


@pytest.fixture
def client() -> RecordingNeo4jClient:
    return RecordingNeo4jClient()


@pytest.fixture
def service(client: RecordingNeo4jClient) -> IngestionService:
    repository = GraphRAGRepository(client)  # type: ignore[arg-type]
    return IngestionService(repository, EmbeddingService(provider="mock", dimensions=64))


def test_ingestion_removes_chunks_the_new_version_no_longer_has(
    client: RecordingNeo4jClient, service: IngestionService
) -> None:
    service.ingest_text("policy", "Policy", "docs/policy.md", "Short text.")
    deletes = [params for query, params in client.executed if "DETACH DELETE" in query]
    assert deletes == [{"doc_urn": "urn:doc:policy", "chunk_urns": ["urn:chunk:policy:0"]}]


def test_ingestion_removes_links_the_new_text_no_longer_has(
    client: RecordingNeo4jClient, service: IngestionService
) -> None:
    service.ingest_text("policy", "Policy", "docs/policy.md", "No entities here.")
    deletes = [params for query, params in client.executed if "DELETE r" in query]
    assert deletes == [{"chunk_urn": "urn:chunk:policy:0", "target_urns": []}]


def test_document_without_text_is_rejected_before_touching_the_graph(
    client: RecordingNeo4jClient, service: IngestionService
) -> None:
    with pytest.raises(ValueError, match="no readable text"):
        service.ingest_uploaded_bytes("blank.txt", b"  \n ")
    assert client.executed == []

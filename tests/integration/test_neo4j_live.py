"""Runs the pipeline against a real Neo4j container. Skipped locally without Docker."""

import os
from collections.abc import Iterator

import pytest

from src.graph.client import Neo4jClient
from src.graph.repository import GraphRAGRepository
from src.graph.schema import bootstrap_schema
from src.models.domain import QueryRequest
from src.services.embeddings import EmbeddingService
from src.services.ingestion import IngestionService
from src.services.retrieval import RetrievalService
from src.services.synthesis import SynthesisService

PASSWORD = "test_password"
INVOICES = "urn:resource:billing_db:table:invoices"
FINANCE = "urn:role:finance_operator"


@pytest.fixture(scope="module")
def client() -> Iterator[Neo4jClient]:
    docker = pytest.importorskip("docker")
    try:
        docker.from_env().ping()
    except docker.errors.DockerException:
        if os.getenv("CI"):
            raise
        pytest.skip("Docker is not available")

    from testcontainers.neo4j import Neo4jContainer

    with Neo4jContainer("neo4j:5.18-community", password=PASSWORD) as container:
        neo4j = Neo4jClient(container.get_connection_url(), "neo4j", PASSWORD)
        assert bootstrap_schema(neo4j)
        neo4j.execute_query("CALL db.awaitIndexes(60)")
        yield neo4j
        neo4j.close()


@pytest.fixture(scope="module")
def ingestion(client: Neo4jClient) -> IngestionService:
    service = IngestionService(GraphRAGRepository(client), EmbeddingService(provider="mock"))
    service.ingest_text("policy", "Policy", "docs/policy.md", "Interns must not modify invoices.")
    service.ingest_text("roles", "Roles", "docs/roles.md", "The finance_operator edits invoices.")
    return service


def count_graph(client: Neo4jClient) -> tuple[int, int]:
    nodes = client.execute_query("MATCH (n) RETURN count(n) AS total")[0]["total"]
    links = client.execute_query("MATCH ()-[r]->() RETURN count(r) AS total")[0]["total"]
    return nodes, links


def test_reingesting_a_document_adds_nothing(
    client: Neo4jClient, ingestion: IngestionService
) -> None:
    before = count_graph(client)
    ingestion.ingest_text("policy", "Policy", "docs/policy.md", "Interns must not modify invoices.")
    assert before[0] > 0
    assert count_graph(client) == before


def test_vector_search_and_graph_expansion(
    client: Neo4jClient, ingestion: IngestionService
) -> None:
    retrieval = RetrievalService(
        client, EmbeddingService(provider="mock"), SynthesisService(provider="mock")
    )

    def entities(hops: int) -> set[str]:
        request = QueryRequest(
            question="Interns must not modify invoices.", top_k=1, expand_graph_hops=hops
        )
        response = retrieval.execute_query(request)
        assert response.sources[0].chunk_urn == "urn:chunk:policy:0"
        return {item.entity_urn for item in response.graph_context}

    assert INVOICES in entities(1)
    assert FINANCE not in entities(1)
    # Reached through the other document that also references the invoices table.
    assert FINANCE in entities(3)


def test_documents_are_listed_with_their_entities(
    client: Neo4jClient, ingestion: IngestionService
) -> None:
    documents = {doc.urn: doc for doc in GraphRAGRepository(client).list_documents()}
    assert documents["urn:doc:policy"].chunk_count == 1
    assert INVOICES in documents["urn:doc:policy"].entity_urns


def test_updating_a_document_removes_its_old_chunks_and_links(
    client: Neo4jClient, ingestion: IngestionService
) -> None:
    ingestion.ingest_text("changing", "Changing", "c.md", "Interns must not edit invoices. " * 60)
    ingestion.ingest_text("changing", "Changing", "c.md", "Lunch is at noon.")
    documents = {doc.urn: doc for doc in GraphRAGRepository(client).list_documents()}
    assert documents["urn:doc:changing"].chunk_count == 1
    assert documents["urn:doc:changing"].entity_urns == []
    # The shared entity and the other document's link to it are untouched.
    assert INVOICES in documents["urn:doc:policy"].entity_urns

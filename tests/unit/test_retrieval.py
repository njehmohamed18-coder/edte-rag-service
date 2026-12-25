from typing import Any

import pytest

from src.models.domain import QueryRequest
from src.services.embeddings import EmbeddingService
from src.services.retrieval import RetrievalService, build_hybrid_search_cypher


class MockNeo4jClient:
    def execute_query(self, query: str, parameters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        # Simulating a Neo4j vector search hit that also expanded to two graph entities
        return [
            {
                "chunk_urn": "urn:chunk:sec_policy:0",
                "score": 0.92,
                "text_snippet": "Interns must never modify invoice tables.",
                "related_entities": ["urn:resource:billing_db:table:invoices", "urn:role:intern"]
            }
        ]

def test_retrieval_service_hybrid_search() -> None:
    fake_client = MockNeo4jClient()
    embedder = EmbeddingService(provider="mock", dimensions=64)
    service = RetrievalService(client=fake_client, embedder=embedder)  # type: ignore[arg-type]
    
    request = QueryRequest(question="Can interns edit billing?", top_k=3, expand_graph_hops=1)
    response = service.execute_query(request)
    
    # 1. Verify text context is retrieved
    assert len(response.sources) == 1
    assert response.sources[0].chunk_urn == "urn:chunk:sec_policy:0"
    assert response.sources[0].score == 0.92
    
    # 2. Verify graph context is expanded and formatted
    assert len(response.graph_context) == 2
    entity_urns = [item.entity_urn for item in response.graph_context]
    assert "urn:resource:billing_db:table:invoices" in entity_urns
    assert "urn:role:intern" in entity_urns


def test_hops_change_the_graph_expansion() -> None:
    assert "[*0..0]" in build_hybrid_search_cypher(1)
    assert "[*0..2]" in build_hybrid_search_cypher(3)


@pytest.mark.parametrize("hops", [0, 4])
def test_hops_outside_range_are_rejected(hops: int) -> None:
    with pytest.raises(ValueError):
        build_hybrid_search_cypher(hops)


def test_entities_from_other_teams_do_not_break_a_query() -> None:
    class SharedGraphClient:
        def execute_query(
            self, query: str, parameters: dict[str, Any] | None = None
        ) -> list[dict[str, Any]]:
            return [
                {
                    "chunk_urn": "urn:chunk:policy:0",
                    "score": 0.9,
                    "text_snippet": "Text.",
                    "related_entities": ["urn:department:finance", "urn:role:intern"],
                }
            ]

    embedder = EmbeddingService(provider="mock", dimensions=64)
    service = RetrievalService(SharedGraphClient(), embedder)  # type: ignore[arg-type]
    response = service.execute_query(QueryRequest(question="Who?"))
    assert [item.entity_urn for item in response.graph_context] == [
        "urn:department:finance",
        "urn:role:intern",
    ]

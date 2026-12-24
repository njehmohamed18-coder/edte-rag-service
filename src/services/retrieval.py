from typing import Any
from src.graph.client import Neo4jClient, neo4j_client
from src.services.embeddings import EmbeddingService, embedding_service
from src.services.synthesis import SynthesisService, synthesis_service
from src.models.domain import QueryRequest, QueryResponse, SourceCitation, GraphContextItem

MAX_GRAPH_HOPS = 3


def build_hybrid_search_cypher(hops: int) -> str:
    """Build the vector search query, expanding `hops` steps from each matched chunk.

    Cypher does not accept parameters as path length bounds, so the validated
    integer is written into the query text.
    """
    if not 1 <= hops <= MAX_GRAPH_HOPS:
        raise ValueError(f"hops must be between 1 and {MAX_GRAPH_HOPS}")
    return f"""
CALL db.index.vector.queryNodes('chunk_embedding_index', $top_k, $question_embedding)
YIELD node AS chunk, score
OPTIONAL MATCH (chunk)-[:REFERENCES]->(direct)-[*0..{hops - 1}]-(entity)
WHERE NOT entity:DocumentChunk AND NOT entity:Document
RETURN chunk.urn AS chunk_urn,
       chunk.text AS text_snippet,
       score,
       collect(DISTINCT entity.urn) AS related_entities
ORDER BY score DESC
"""


class RetrievalService:
    def __init__(
        self,
        client: Neo4jClient | None = None,
        embedder: EmbeddingService | None = None,
        synthesizer: SynthesisService | None = None,
    ) -> None:
        self.client = client or neo4j_client
        self.embedder = embedder or embedding_service
        self.synthesizer = synthesizer or synthesis_service

    def execute_query(self, request: QueryRequest) -> QueryResponse:
        question_embedding = self.embedder.embed_text(request.question)
        
        records = self.client.execute_query(
            build_hybrid_search_cypher(request.expand_graph_hops),
            {
                "question_embedding": question_embedding,
                "top_k": request.top_k,
            }
        )
        
        sources: list[SourceCitation] = []
        graph_items: list[GraphContextItem] = []
        seen_entities: set[str] = set()
        
        for record in records:
            sources.append(
                SourceCitation(
                    chunk_urn=record.get("chunk_urn", ""),
                    score=float(record.get("score", 0.0)),
                    text_snippet=record.get("text_snippet", "")
                )
            )
            
            for entity_urn in record.get("related_entities", []):
                if entity_urn and entity_urn not in seen_entities:
                    seen_entities.add(entity_urn)
                    graph_items.append(
                        GraphContextItem(
                            entity_urn=entity_urn,
                            related_actors=[],
                            connection_type="REFERENCES"
                        )
                    )
                    
        # Generate the final answer using the LLM
        final_answer = self.synthesizer.generate_answer(
            question=request.question,
            sources=sources,
            graph_context=graph_items,
        )
                    
        return QueryResponse(
            answer=final_answer,
            sources=sources,
            graph_context=graph_items
        )

retrieval_service = RetrievalService()

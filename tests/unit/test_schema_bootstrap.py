from typing import Any

from neo4j.exceptions import ServiceUnavailable

from src.graph.schema import VECTOR_INDEX_NAME, bootstrap_schema


class RecordingClient:
    def __init__(self) -> None:
        self.queries: list[str] = []

    def execute_query(
        self, query: str, parameters: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        self.queries.append(query)
        return []


class OfflineClient:
    def execute_query(
        self, query: str, parameters: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        raise ServiceUnavailable("connection refused")


def test_bootstrap_creates_constraints_and_vector_index() -> None:
    client = RecordingClient()
    assert bootstrap_schema(client) is True  # type: ignore[arg-type]
    assert any("CREATE CONSTRAINT unique_chunk_urn" in q for q in client.queries)
    assert any(f"CREATE VECTOR INDEX {VECTOR_INDEX_NAME}" in q for q in client.queries)


def test_bootstrap_reports_unreachable_database() -> None:
    assert bootstrap_schema(OfflineClient()) is False  # type: ignore[arg-type]

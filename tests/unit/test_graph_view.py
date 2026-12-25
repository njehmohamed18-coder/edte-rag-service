from ui.graph_view import build_graph_dot


def test_graph_links_each_entity_to_the_chunks_that_reference_it() -> None:
    dot = build_graph_dot(
        [{"chunk_urn": "urn:chunk:policy:0"}, {"chunk_urn": "urn:chunk:roles:0"}],
        [{"entity_urn": "urn:role:intern", "chunk_urns": ["urn:chunk:policy:0"]}],
    )
    assert '"urn:chunk:policy:0" -> "urn:role:intern";' in dot
    assert '"urn:chunk:roles:0" ->' not in dot
    assert "role: intern" in dot


def test_entity_id_without_colons_is_drawn() -> None:
    dot = build_graph_dot([], [{"entity_urn": "finance", "chunk_urns": []}])
    assert '"finance"' in dot

"""Turns a query response into Graphviz DOT text for the dashboard."""

import json
from typing import Any

ENTITY_COLORS = {
    "system": "#cfe8ff",
    "resource": "#d9f2d9",
    "role": "#ffe5cc",
    "actor": "#f3d9fa",
}


def build_graph_dot(sources: list[dict[str, Any]], graph_context: list[dict[str, Any]]) -> str:
    lines = [
        "digraph {",
        "rankdir=LR;",
        'node [shape=box, style="rounded,filled", fontname="Helvetica", fillcolor="#eeeeee"];',
    ]
    for number, source in enumerate(sources, start=1):
        urn = source["chunk_urn"]
        label = f"[{number}] {urn.removeprefix('urn:chunk:')}"
        lines.append(f"{json.dumps(urn)} [label={json.dumps(label)}];")
    for item in graph_context:
        urn = item["entity_urn"]
        kind = urn.split(":")[1] if ":" in urn else "entity"
        label = f"{kind}: {urn.split(':')[-1]}"
        color = ENTITY_COLORS.get(kind, "#ffffff")
        lines.append(f'{json.dumps(urn)} [label={json.dumps(label)}, fillcolor="{color}"];')
        for chunk_urn in item.get("chunk_urns", []):
            lines.append(f"{json.dumps(chunk_urn)} -> {json.dumps(urn)};")
    lines.append("}")
    return "\n".join(lines)

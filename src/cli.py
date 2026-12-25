from pathlib import Path
from typing import Any

import httpx
import typer
from rich.console import Console

app = typer.Typer(help="EDTE Semantic GraphRAG Command Line Interface")
console = Console()
API_BASE = "http://127.0.0.1:8000/api/v1/rag"


def post(path: str, **kwargs: Any) -> Any:
    """Send a request to the API and return its JSON, or print the error and exit with code 1."""
    try:
        response = httpx.post(f"{API_BASE}{path}", timeout=60.0, **kwargs)
    except httpx.HTTPError as exc:
        console.print(f"[red]Could not reach the API at {API_BASE}: {exc}[/red]")
        raise typer.Exit(code=1)
    if response.status_code != 200:
        console.print(f"[red]Failed: {response.text}[/red]")
        raise typer.Exit(code=1)
    return response.json()


@app.command()
def ingest(file_path: Path) -> None:
    """Upload a Markdown or PDF document to the GraphRAG engine."""
    if not file_path.exists():
        console.print(f"[red]Error: File {file_path} does not exist.[/red]")
        raise typer.Exit(code=1)

    with open(file_path, "rb") as f:
        files = {"file": (file_path.name, f)}
        with console.status(f"Ingesting {file_path.name}..."):
            result = post("/ingest/file", files=files)

    console.print("[green]Ingestion successful![/green]")
    console.print(result)


@app.command()
def query(question: str, top_k: int = 3, hops: int = 1) -> None:
    """Ask a question against the ingested graph context."""
    payload = {"question": question, "top_k": top_k, "expand_graph_hops": hops}
    
    with console.status("Querying GraphRAG Engine..."):
        data = post("/query", json=payload)

    console.print("\n[bold cyan]Answer:[/bold cyan]")
    console.print(data.get("answer"))
    console.print("\n[bold yellow]Graph Context Retrieved:[/bold yellow]")
    for item in data.get("graph_context", []):
        console.print(f"- {item['entity_urn']} ({item['connection_type']})")


if __name__ == "__main__":
    app()

# edte-rag-service

Team 4's part of the Enterprise Digital Twin Engine (EDTE): a GraphRAG service that stores
policy documents in Neo4j, links them to systems, resources, roles and actors, and answers
questions using vector search plus the surrounding graph.

Team: Mohamed Njah, Abdallah Khawaja

## How it works

1. **Ingest:** a Markdown, text or PDF file is split into overlapping chunks.
2. **Embed:** each chunk gets an embedding, stored in a Neo4j vector index.
3. **Link:** URNs and known phrases in the text become `REFERENCES` relationships.
4. **Retrieve:** a question finds the closest chunks, then follows the graph 1 to 3 hops.
5. **Answer:** the text and graph context go to the configured language model.

## Run it with Docker

```bash
docker compose -f docker/docker-compose.yml up --build
```

- API documentation: http://localhost:8000/docs
- Neo4j browser: http://localhost:7474 (user `neo4j`, password `edte_password`, for local use only)

## Run it for development

Requires Python 3.11 and a running Neo4j 5.18.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn src.main:app --reload
```

With the API running, use the dashboard or the command line:

```bash
streamlit run ui/app.py
python -m src.cli ingest path/to/policy.md
python -m src.cli query "Can interns modify invoices?"
```

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Check that the API is running |
| POST | `/api/v1/rag/ingest/text` | Ingest text sent as JSON |
| POST | `/api/v1/rag/ingest/file` | Ingest a `.md`, `.txt` or `.pdf` upload |
| POST | `/api/v1/rag/query` | Ask a question |

## Configuration

Set these as environment variables or in a `.env` file.

| Variable | Default | Purpose |
| --- | --- | --- |
| `NEO4J_URI` | `bolt://localhost:7687` | Database address |
| `NEO4J_USER`, `NEO4J_PASSWORD` | `neo4j`, `edte_password` | Database login |
| `LLM_PROVIDER` | `mock` | `mock`, `ollama` or `openai`, for embeddings and answers |
| `LLM_MODEL` | `llama3` | Model that writes the answer |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Model that creates the embeddings |
| `EMBEDDING_DIMENSIONS` | `768` | Must match the embedding model |

## Tests

```bash
pytest
mypy src
ruff check .
```

The tests in `tests/integration/test_neo4j_live.py` start a real Neo4j container and are
skipped when Docker is not available. GitHub Actions runs them on every push.

## Known limits

- The default `mock` provider returns a placeholder answer, not a real one. Use `ollama` or
  `openai` for real answers.
- Phrases are linked to entities through a small fixed list in `src/services/entity_extractor.py`.
- The dashboard shows graph context as a list, not as a drawn graph.

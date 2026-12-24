# EDTE Semantic GraphRAG Engine

[![CI](https://github.com/njehmohamed18-coder/edte-rag-service/actions/workflows/ci.yml/badge.svg)](https://github.com/njehmohamed18-coder/edte-rag-service/actions/workflows/ci.yml)

Ask a question about company policies and get an answer with its sources, plus the systems,
roles and people those sources mention.

Normal document search finds similar text. This project also stores how the text connects to
the rest of the company in a Neo4j graph. If two policies mention the same invoices table, the
graph links them, so a question about one can lead to the other.

It is Team 4's part of the Enterprise Digital Twin Engine (EDTE), built for Software Project 1
at Macromedia University, Berlin.

**Team:** Abdallah Khawaja and Mohamed Njah

![Chat view: a question, its graph and its numbered sources](docs/images/chat.png)

*The chat view with the built-in `mock` provider, which returns a placeholder instead of a
written answer. The sources, scores and graph are real results.*

## How it works

1. **Ingest:** a Markdown, text or PDF file is split into overlapping chunks.
2. **Embed:** each chunk gets an embedding, stored in a Neo4j vector index.
3. **Link:** URNs and known phrases in the text become `REFERENCES` relationships.
4. **Retrieve:** a question finds the closest chunks, then follows the graph 1 to 3 hops.
5. **Answer:** the text and graph context go to the configured language model.

```mermaid
flowchart LR
    D[Policy document] --> C[Split into chunks]
    C --> E[Create embeddings]
    C --> X[Find entities]
    E --> N[(Neo4j graph and vector index)]
    X --> N
    Q[Question] --> V[Vector search]
    N --> V
    V --> G[Follow graph links]
    G --> L[Language model]
    L --> A[Answer with numbered sources]
```

The graph uses these links:

```mermaid
flowchart LR
    Document -- CONTAINS --> DocumentChunk
    DocumentChunk -- REFERENCES --> System
    DocumentChunk -- REFERENCES --> Resource
    DocumentChunk -- REFERENCES --> Role
    DocumentChunk -- REFERENCES --> Actor
```

## Run it with Docker

```bash
docker compose -f docker/docker-compose.yml up --build
```

- Dashboard: http://localhost:8501
- API documentation: http://localhost:8000/docs
- Neo4j browser: http://localhost:7474 (user `neo4j`, password `edte_password`, for local use only)

Try it with the two files in `docs/examples`. Upload them in the Knowledge Base view, then ask
"Can interns modify invoices?" in the Chat view.

![Knowledge Base view: ingested documents and their linked entities](docs/images/knowledge-base.png)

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

## Project layout

| Path | Contents |
| --- | --- |
| `src/main.py` | FastAPI endpoints |
| `src/services/` | Chunking, embeddings, entity linking, retrieval and answers |
| `src/graph/` | Neo4j connection, schema and queries |
| `src/cli.py` | Command line tool |
| `ui/` | Streamlit dashboard |
| `schema/` | Neo4j constraints |
| `tests/` | Unit and integration tests |

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Check that the API is running |
| POST | `/api/v1/rag/ingest/text` | Ingest text sent as JSON |
| POST | `/api/v1/rag/ingest/file` | Ingest a `.md`, `.txt` or `.pdf` upload |
| GET | `/api/v1/rag/documents` | List documents and their linked entities |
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
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama address |
| `OPENAI_API_KEY` | empty | Needed for the `openai` provider |
| `RAG_API_URL` | `http://127.0.0.1:8000/api/v1/rag` | API address used by the dashboard |
| `EMBEDDING_DIMENSIONS` | `768` | Must match the embedding model |

## Tests

```bash
pytest
mypy src
ruff check .
```

The tests in `tests/integration/test_neo4j_live.py` start a real Neo4j container and are
skipped when Docker is not available. On every push, GitHub Actions runs them, starts the full
Docker setup and uses the dashboard in a real browser.

## Known limits

- The default `mock` provider returns a placeholder answer, not a real one. Use `ollama` or
  `openai` for real answers.
- Phrases are linked to entities through a small fixed list in `src/services/entity_extractor.py`.
- It has not yet been tested against a shared database with data from Teams 1, 2 and 3.
- Written By Abdullah Khawaja 

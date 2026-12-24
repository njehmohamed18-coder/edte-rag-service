import os
from typing import Any

import httpx
import streamlit as st
from graph_view import build_graph_dot

API_BASE = os.getenv("RAG_API_URL", "http://127.0.0.1:8000/api/v1/rag")


def call_api(method: str, path: str, **kwargs: Any) -> Any:
    """Call the API and return its JSON, or show the error and return None."""
    try:
        response = httpx.request(method, f"{API_BASE}{path}", timeout=60.0, **kwargs)
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        st.error(f"The API returned an error: {exc.response.text}")
        return None
    except httpx.HTTPError as exc:
        st.error(f"Could not reach the API at {API_BASE}: {exc}")
        return None
    return response.json()


def show_answer(data: dict[str, Any]) -> None:
    st.markdown(data["answer"])
    if data["graph_context"]:
        st.caption("How the sources connect to the graph")
        st.graphviz_chart(build_graph_dot(data["sources"], data["graph_context"]))
    for number, source in enumerate(data["sources"], start=1):
        with st.expander(f"[{number}] {source['chunk_urn']} (score {source['score']:.2f})"):
            st.write(source["text_snippet"])


def knowledge_base_view() -> None:
    uploaded = st.file_uploader("Add a policy document", type=["md", "txt", "pdf"])
    if st.button("Process document", disabled=uploaded is None) and uploaded:
        with st.spinner("Splitting, embedding and linking the document..."):
            files = {"file": (uploaded.name, uploaded.getvalue())}
            result = call_api("POST", "/ingest/file", files=files)
        if result:
            st.success(
                f"Stored {result['chunks_created']} chunks and "
                f"{result['references_linked']} entity links."
            )

    documents = call_api("GET", "/documents")
    if documents:
        st.dataframe(
            [
                {
                    "Document": doc["title"],
                    "Chunks": doc["chunk_count"],
                    "Linked entities": ", ".join(doc["entity_urns"]),
                }
                for doc in documents
            ],
            width="stretch",
            hide_index=True,
        )
    elif documents == []:
        st.info("No documents yet. Add one above to get started.")


def chat_view() -> None:
    hops = st.slider("Graph hops", 1, 3, 1, help="How far to follow links from each source.")
    history = st.session_state.setdefault("history", [])
    question = st.chat_input("Ask about your policies")
    if question:
        with st.spinner("Searching the graph..."):
            payload = {"question": question, "top_k": 3, "expand_graph_hops": hops}
            data = call_api("POST", "/query", json=payload)
        if data:
            history.append((question, data))

    for asked, data in history:
        with st.chat_message("user"):
            st.write(asked)
        with st.chat_message("assistant"):
            show_answer(data)


st.set_page_config(page_title="EDTE GraphRAG", layout="wide")
st.title("EDTE Semantic GraphRAG Engine")
st.caption("Team 4: Mohamed Njah and Abdallah Khawaja")

view = st.sidebar.radio("View", ["Knowledge Base", "Chat"])
if view == "Knowledge Base":
    knowledge_base_view()
else:
    chat_view()

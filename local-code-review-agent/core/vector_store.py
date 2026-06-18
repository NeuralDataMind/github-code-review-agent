from typing import List

from langchain_core.documents import Document
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from config import (
    CHROMA_COLLECTION_NAME,
    CHROMA_PERSIST_DIR,
    EMBEDDING_MODEL,
    ensure_data_dirs,
)
from core.chunker import CodeChunk


def get_embedding_model():
    return GoogleGenerativeAIEmbeddings(
        model=EMBEDDING_MODEL
    )


def chunk_to_document(chunk: CodeChunk) -> Document:
    """
    Converts CodeChunk into LangChain Document.
    Chroma metadata must be simple scalar values.
    """
    metadata = {
        "chunk_id": chunk.chunk_id,
        "file_path": chunk.file_path,
        "language": chunk.language,
        "symbol_key": chunk.symbol_key or "",
        "chunk_type": chunk.chunk_type,
        "symbol_name": chunk.symbol_name or "",
        "qualified_name": chunk.qualified_name or "",
        "start_line": chunk.start_line,
        "end_line": chunk.end_line,
    }

    return Document(
        page_content=chunk.text,
        metadata=metadata,
    )


def get_vector_store() -> Chroma:
    ensure_data_dirs()

    return Chroma(
        collection_name=CHROMA_COLLECTION_NAME,
        embedding_function=get_embedding_model(),
        persist_directory=str(CHROMA_PERSIST_DIR),
    )


def build_vector_store(chunks: List[CodeChunk]) -> Chroma:
    """
    Adds chunks into local Chroma store.
    """
    vector_store = get_vector_store()

    if not chunks:
        return vector_store

    documents = [chunk_to_document(chunk) for chunk in chunks]
    ids = [chunk.chunk_id for chunk in chunks]

    vector_store.add_documents(
        documents=documents,
        ids=ids,
    )

    return vector_store


def search_similar_code(query: str, k: int = 5):
    """
    Semantic search over code chunks.
    """
    vector_store = get_vector_store()

    return vector_store.similarity_search(
        query=query,
        k=k,
    )
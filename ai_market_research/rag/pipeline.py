from __future__ import annotations
import hashlib, io
from pathlib import Path
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from loguru import logger
from config.settings import get_settings


def _extract(file_bytes: bytes, filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        import PyPDF2
        r = PyPDF2.PdfReader(io.BytesIO(file_bytes))
        return "\n".join(p.extract_text() or "" for p in r.pages)
    if ext == ".docx":
        import docx
        d = docx.Document(io.BytesIO(file_bytes))
        return "\n".join(p.text for p in d.paragraphs)
    if ext == ".csv":
        import pandas as pd
        return pd.read_csv(io.BytesIO(file_bytes)).to_string(index=False)
    return file_bytes.decode("utf-8", errors="replace")


def _embeddings():
    from langchain_community.embeddings import HuggingFaceEmbeddings
    return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")


def _store(session_id: str):
    cfg = get_settings()
    emb = _embeddings()
    if cfg.vector_store == "pinecone":
        import pinecone
        from langchain_pinecone import PineconeVectorStore
        pc = pinecone.Pinecone(api_key=cfg.pinecone_api_key)
        return PineconeVectorStore(index=pc.Index(cfg.pinecone_index),
                                   embedding=emb, namespace=session_id)
    from langchain_chroma import Chroma
    return Chroma(collection_name=f"session_{session_id}",
                  embedding_function=emb,
                  persist_directory=f"{cfg.chroma_persist_dir}/{session_id}")


def ingest_document(file_bytes: bytes, filename: str, session_id: str) -> int:
    text = _extract(file_bytes, filename)
    if not text.strip():
        return 0
    splitter = RecursiveCharacterTextSplitter(chunk_size=512, chunk_overlap=64)
    chunks = splitter.split_text(text)
    doc_id = hashlib.md5(file_bytes).hexdigest()[:8]
    docs = [Document(page_content=c,
                     metadata={"source": filename, "doc_id": doc_id, "chunk": i})
            for i, c in enumerate(chunks)]
    _store(session_id).add_documents(docs)
    logger.success(f"Stored {len(docs)} chunks from {filename}")
    return len(docs)


def query_context(query: str, session_id: str, k: int = 5) -> str:
    try:
        docs = _store(session_id).similarity_search(query, k=k)
        if not docs:
            return "(No private documents uploaded.)"
        return "\n\n".join(f"[{d.metadata.get('source','doc')}]\n{d.page_content}" for d in docs)
    except Exception as e:
        logger.error(f"RAG error: {e}")
        return f"(RAG unavailable: {e})"

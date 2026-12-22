# app/rag/store.py
import logging
from pathlib import Path

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

from app.config import EMBEDDING_MODEL, LORE_DIR, VECTORDB_DIR
from app.lore import load_sections, to_documents

logger = logging.getLogger(__name__)

COLLECTION = "bungeoppang_lore"


def get_embeddings() -> OpenAIEmbeddings:
    # 자료 조각이 짧아 길이 검사가 필요 없다 → 끄면 tiktoken 파일을 내려받지 않아도 된다
    return OpenAIEmbeddings(model=EMBEDDING_MODEL, check_embedding_ctx_length=False)


def build_vectorstore() -> Chroma:
    """data/lore의 자료를 '## 제목' 단위로 읽고 → 임베딩해서 Chroma에 저장한다."""
    docs = to_documents(load_sections(LORE_DIR))
    store = Chroma.from_documents(
        docs,
        get_embeddings(),
        collection_name=COLLECTION,
        persist_directory=VECTORDB_DIR,
        ids=[f"{d.metadata['source']}:{d.metadata['title']}" for d in docs],  # 예: places.md:주방
    )
    logger.info("벡터 DB 생성: %s, 조각 %d개", LORE_DIR, len(docs))
    return store


def get_vectorstore() -> Chroma:
    """저장된 벡터 DB가 있으면 열고, 없으면 새로 만든다. 자료를 고쳤다면 data/vectordb를 지우고 다시 만든다."""
    if Path(VECTORDB_DIR).exists():
        store = Chroma(collection_name=COLLECTION, embedding_function=get_embeddings(), persist_directory=VECTORDB_DIR)
        if store._collection.count() > 0:
            return store
    return build_vectorstore()

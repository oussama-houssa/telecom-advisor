import json
import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


def _project_path(environment_variable: str, default: str) -> Path:
    configured = Path(os.getenv(environment_variable, default)).expanduser()
    return configured if configured.is_absolute() else PROJECT_ROOT / configured


CHUNKS_PATH = _project_path("CHUNKS_PATH", "data/processed/chunks.json")
CHROMA_DIR = _project_path("CHROMA_DIR", "chroma_db")
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
COLLECTION_NAME = "telecom_catalogs_v2"


def load_documents(chunks_path: Path = CHUNKS_PATH) -> list[Document]:
    if not chunks_path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {chunks_path}")

    data = json.loads(chunks_path.read_text(encoding="utf-8"))
    documents: list[Document] = []

    for idx, item in enumerate(data):
        text = (item.get("text") or item.get("content") or "").strip()
        if not text:
            continue
        meta = item.get("metadata", item)
        service = str(meta.get("service", "Inconnu"))
        normalized_text = text.casefold()
        if (
            service == "mobile"
            and "mbps" in normalized_text
            and any(term in normalized_text for term in ("fixes nationaux", "vers les fixes"))
        ):
            service = "internet_fixe"
        metadata = {
            "operator": str(meta.get("operator", "Inconnu")),
            "service": service,
            "source": str(meta.get("source", "Inconnu")),
            "chunk_id": str(meta.get("chunk_id", idx)),
        }
        documents.append(Document(page_content=text, metadata=metadata))

    return documents


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)


def build_vectorstore(chunks_path: Path = CHUNKS_PATH, persist_dir: Path = CHROMA_DIR) -> Chroma:
    docs = load_documents(chunks_path)
    embeddings = get_embeddings()
    return Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        persist_directory=str(persist_dir),
        collection_name=COLLECTION_NAME,
        collection_metadata={"hnsw:space": "cosine"},
    )


@lru_cache(maxsize=1)
def get_vectorstore(persist_dir: Path = CHROMA_DIR) -> Chroma:
    embeddings = get_embeddings()
    return Chroma(
        persist_directory=str(persist_dir),
        embedding_function=embeddings,
        collection_name=COLLECTION_NAME,
    )


if __name__ == "__main__":
    store = build_vectorstore()
    print(f"Indexation terminée dans {CHROMA_DIR} (collection: {COLLECTION_NAME}).")
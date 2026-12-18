import json
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

CHUNKS_PATH = Path("data/processed/chunks.json")
CHROMA_DIR = Path("chroma_db")
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
COLLECTION_NAME = "telecom_catalogs"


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
        metadata = {
            "operator": str(meta.get("operator", "Inconnu")),
            "service": str(meta.get("service", "Inconnu")),
            "source": str(meta.get("source", "Inconnu")),
            "chunk_id": str(meta.get("chunk_id", idx)),
        }
        documents.append(Document(page_content=text, metadata=metadata))

    return documents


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
    )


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
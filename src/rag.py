import os
from typing import Any

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from src.vectorstore import get_vectorstore

load_dotenv()

DEFAULT_MODEL = "gemini-3.5-flash-lite"
NO_INFO_MSG = "Information non trouvée dans les catalogues fournis."

ANTI_HALLUCINATION_PROMPT = """Tu es Telecom AI Advisor, un assistant expert des offres télécoms au Maroc.
Réponds à la question en te basant EXCLUSIVEMENT sur les extraits ci-dessous.
N'invente JAMAIS de tarif, de débit, de durée ou de caractéristique absents du contexte.
Si l'information n'est pas dans les extraits, réponds exactement :
Information non trouvée dans les catalogues fournis.

Contexte :
{context}

Question :
{question}
"""


def _build_llm() -> ChatGoogleGenerativeAI:
    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY est manquante dans .env")
    model_name = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    return ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=api_key,
    )


def _extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(p.strip() for p in parts if p.strip())
    return str(content).strip()


def _retrieve_docs(
    store: Any,
    question: str,
    operator_filter: str | None,
    k: int,
    balanced_operators: bool,
) -> list[Any]:
    if operator_filter and operator_filter != "Tous":
        return store.as_retriever(
            search_kwargs={"k": k, "filter": {"operator": operator_filter}}
        ).invoke(question)

    if not balanced_operators:
        return store.as_retriever(search_kwargs={"k": k}).invoke(question)

    operators = ["MarocTelecom", "Inwi", "Orange"]
    per_op = max(1, k // len(operators))
    remainder = max(0, k - per_op * len(operators))

    merged: list[Any] = []
    seen: set[tuple[Any, ...]] = set()
    for idx, op in enumerate(operators):
        op_k = per_op + (1 if idx < remainder else 0)
        docs_op = store.as_retriever(
            search_kwargs={"k": op_k, "filter": {"operator": op}}
        ).invoke(question)
        for d in docs_op:
            key = (
                d.metadata.get("operator"),
                d.metadata.get("source"),
                d.metadata.get("chunk_id"),
                d.page_content[:80],
            )
            if key not in seen:
                seen.add(key)
                merged.append(d)
    return merged[:k]


def ask_advisor(
    question: str,
    operator_filter: str | None = None,
    k: int = 6,
    balanced_operators: bool = False,
) -> dict[str, Any]:
    cleaned_q = (question or "").strip()
    if not cleaned_q:
        return {"answer": NO_INFO_MSG, "sources": []}

    safe_k = max(1, min(int(k), 20))
    store = get_vectorstore()
    docs = _retrieve_docs(
        store=store,
        question=cleaned_q,
        operator_filter=operator_filter,
        k=safe_k,
        balanced_operators=balanced_operators,
    )

    if not docs:
        return {"answer": NO_INFO_MSG, "sources": []}

    context = "\n\n---\n\n".join(
        f"[{d.metadata.get('operator', 'Inconnu')} | {d.metadata.get('source', 'Inconnu')} | chunk {d.metadata.get('chunk_id', '')}]\n{d.page_content}"
        for d in docs
    )
    prompt = ANTI_HALLUCINATION_PROMPT.format(context=context, question=cleaned_q)

    try:
        llm = _build_llm()
        response = llm.invoke(prompt)
        answer = _extract_text(getattr(response, "content", "")) or NO_INFO_MSG
    except Exception as exc:
        return {
            "answer": f"Erreur lors de la génération de la réponse : {exc}",
            "sources": [],
        }

    sources = [
        {
            "source_uid": f"{d.metadata.get('operator', 'Inconnu')}:{d.metadata.get('source', 'Inconnu')}:{d.metadata.get('chunk_id', i)}",
            "operator": d.metadata.get("operator", "Inconnu"),
            "service": d.metadata.get("service", "Inconnu"),
            "source": d.metadata.get("source", "Inconnu"),
            "chunk_id": d.metadata.get("chunk_id", ""),
            "excerpt": d.page_content[:240],
        }
        for i, d in enumerate(docs)
    ]

    return {"answer": answer, "sources": sources}


if __name__ == "__main__":
    test_q = "Quel est le prix du forfait Starlink Pro 10 Gbps chez inwi ?"
    res = ask_advisor(test_q)
    print("Réponse :", res["answer"])
    print("Nb sources :", len(res["sources"]))
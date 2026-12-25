import os
import re
import unicodedata
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from src.vectorstore import get_vectorstore

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

DEFAULT_MODEL = "gemini-3.5-flash-lite"
NO_INFO_MSG = "Information non trouvée dans les catalogues fournis."

ANTI_HALLUCINATION_PROMPT = """Tu es Telecom AI Advisor, un assistant expert des offres télécoms au Maroc.
Réponds à la question en te basant EXCLUSIVEMENT sur les extraits ci-dessous.
N'invente JAMAIS de tarif, de débit, de durée ou de caractéristique absents du contexte.
Si l'information n'est pas dans les extraits, réponds exactement :
Information non trouvée dans les catalogues fournis.
Si un extrait contient une offre pertinente mais que certains détails manquent,
présente l'offre et signale les détails absents. N'utilise la réponse exacte ci-dessus
que si aucun extrait ne répond à la demande.
Pour une demande de comparaison ou d'aperçu, liste les offres pertinentes, leur opérateur,
leur débit et leur prix lorsque ces informations figurent dans les extraits.
Traite séparément chaque opérateur présent dans les extraits. Ne présente pas une offre
Internet fixe comme de la fibre si la technologie n'est pas explicitement indiquée.
Ne suppose pas qu'un tarif est mensuel ou annuel si l'extrait ne précise pas la périodicité.
Si la question demande une recommandation sans préciser le budget ou le débit requis,
propose un choix conditionnel à partir des offres et tarifs cités, en expliquant les compromis.

Contexte :
{context}

Question :
{question}
"""


def _infer_service_filter(question: str) -> tuple[str, ...] | None:
    normalized = unicodedata.normalize("NFD", question.casefold())
    normalized = "".join(char for char in normalized if unicodedata.category(char) != "Mn")
    if any(term in normalized for term in ("data", "donnee", "donnees")):
        return ("mobile", "internet_mobile")
    if "mobile" in normalized:
        return ("mobile",)
    if any(term in normalized for term in ("fibre", "fiber", "adsl", "internet fixe")):
        return ("internet_fixe",)
    if (
        any(term in normalized for term in ("internet", "connexion"))
        and any(term in normalized for term in ("entreprise", "professionnel", "recommand"))
    ):
        return ("internet_fixe", "internet_mobile")
    return None


def _metadata_filter(
    operator_filter: str | None,
    service_filter: tuple[str, ...] | None,
) -> dict[str, Any] | None:
    clauses = []
    if operator_filter and operator_filter != "Tous":
        clauses.append({"operator": operator_filter})
    if service_filter:
        service_clauses = [{"service": service} for service in service_filter]
        clauses.append(
            service_clauses[0]
            if len(service_clauses) == 1
            else {"$or": service_clauses}
        )
    if not clauses:
        return None
    return clauses[0] if len(clauses) == 1 else {"$and": clauses}


def _format_source_content(document: Any) -> str:
    content = document.page_content
    metadata = document.metadata
    if metadata.get("service") != "internet_fixe":
        return content

    plain_text = re.sub(r"<[^>]*>", " ", content)
    if metadata.get("operator") == "MarocTelecom":
        prices = re.findall(
            r"(\d{1,4}\s*(?:Mbps|Gbps))\s*\|\s*(\d{2,5})\b",
            plain_text,
            re.IGNORECASE,
        )
        if prices:
            offer_lines = [
                "Tarifs Fibre Maroc Telecom indiqués TTC "
                "(périodicité non précisée dans cet extrait) :"
            ]
            offer_lines.extend(
                f"- {speed.strip()} : {price} DH TTC" for speed, price in prices
            )
            return f"{content}\n\n" + "\n".join(offer_lines)

    if metadata.get("operator") != "Inwi":
        return content

    plain_text = re.sub(r"(?i)(mois)\s*(puis)", r"\1 \2", plain_text)
    price_row = re.search(r"prix\s+de\s+la\s+mensualit[eé]", plain_text, re.IGNORECASE)
    if not price_row:
        return content

    speed_rows = re.findall(
        r"(\d{2,4})\s*Mbps(?:\s+pendant\s+(\d+)\s+mois\s+puis\s+(\d{2,4})\s*Mbps)?",
        plain_text,
        re.IGNORECASE,
    )
    prices = re.findall(r"(\d{2,5})\s*DH\b", plain_text[price_row.end():], re.IGNORECASE)
    if not speed_rows or len(speed_rows) != len(prices):
        return content

    offers = ["Lecture structurée de la table fibre Inwi :"]
    for (initial_speed, months, later_speed), price in zip(speed_rows, prices):
        speed = f"{initial_speed} Mbps"
        if months and later_speed:
            speed += f" pendant {months} mois, puis {later_speed} Mbps"
        offers.append(f"- {speed} : {price} DH/mois")
    return f"{content}\n\n" + "\n".join(offers)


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
    service_filter: tuple[str, ...] | None,
) -> list[Any]:
    if operator_filter and operator_filter != "Tous":
        metadata_filter = _metadata_filter(operator_filter, service_filter)
        return store.as_retriever(
            search_kwargs={"k": k, "filter": metadata_filter}
        ).invoke(question)

    if not balanced_operators:
        search_kwargs: dict[str, Any] = {"k": k}
        metadata_filter = _metadata_filter(None, service_filter)
        if metadata_filter:
            search_kwargs["filter"] = metadata_filter
        return store.as_retriever(search_kwargs=search_kwargs).invoke(question)

    operators = ["MarocTelecom", "Inwi", "Orange"]
    per_op = max(1, k // len(operators))
    remainder = max(0, k - per_op * len(operators))

    merged: list[Any] = []
    seen: set[tuple[Any, ...]] = set()
    for idx, op in enumerate(operators):
        op_k = per_op + (1 if idx < remainder else 0)
        metadata_filter = _metadata_filter(op, service_filter)
        docs_op = store.as_retriever(
            search_kwargs={"k": op_k, "filter": metadata_filter}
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
    service_filter = _infer_service_filter(cleaned_q)
    retrieval_question = cleaned_q
    if service_filter == ("mobile",):
        retrieval_question += (
            "\nForfaits mobiles professionnels, abonnement, appels, SMS, "
            "volume Internet en Go et tarifs en DH."
        )
    elif service_filter == ("mobile", "internet_mobile"):
        retrieval_question += (
            "\nOffres data entreprises, forfaits mobiles et Internet 4G/5G, "
            "volumes en Go, prix et tarifs en DH."
        )
    elif service_filter == ("internet_fixe",):
        retrieval_question += (
            "\nOffres professionnelles Internet fixe, fibre optique, débit, "
            "tarifs mensuels en DH TTC."
        )
    elif service_filter == ("internet_fixe", "internet_mobile"):
        retrieval_question += (
            "\nOffres Internet professionnel pour entreprise : fibre optique, "
            "ADSL, box 4G/5G, débits et tarifs."
        )
    retrieval_k = safe_k
    if service_filter == ("mobile",):
        retrieval_k = max(safe_k, 18)
    elif service_filter:
        retrieval_k = max(safe_k, 24)
    docs = _retrieve_docs(
        store=store,
        question=retrieval_question,
        operator_filter=operator_filter,
        k=retrieval_k,
        balanced_operators=balanced_operators
        or (service_filter is not None and not operator_filter),
        service_filter=service_filter,
    )

    if not docs:
        return {"answer": NO_INFO_MSG, "sources": []}

    context = "\n\n---\n\n".join(
        f"[{d.metadata.get('operator', 'Inconnu')} | {d.metadata.get('source', 'Inconnu')} | chunk {d.metadata.get('chunk_id', '')}]\n{_format_source_content(d)}"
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
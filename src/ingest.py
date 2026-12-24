# src/ingest.py
import re
import json
import pymupdf4llm
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter

SOURCES = [
    {"path": "data/raw/orange_b2b.pdf",        "operator": "Orange"},
    {"path": "data/raw/maroc_telecom_b2b.pdf", "operator": "MarocTelecom"},
    {"path": "data/raw/inwi_b2b.pdf",          "operator": "Inwi"},
]

def clean(text: str) -> str:
    text = re.sub(r'<\|[^|>]+\|>', ' ', text)
    text = re.sub(r'\[\[\d+', ' ', text)
    text = re.sub(r'\b(\w+(?:\s+\w+){0,5})\1\b', r'\1', text)
    text = text.replace("DH TTCDH TTC", "DH TTC")
    text = text.replace("DH TTC DH TTC", "DH TTC")
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def detect_service(chunk: str) -> str:
    c = chunk.lower()
    if any(k in c for k in ["google workspace", "microsoft 365", "cloud",
                            "datacenter", "hébergement", "vpn",
                            "sites création", "docs/sheets", "endpoint management",
                            "vault archivage", "calendar & keep", "forms enquete"]):
        return "cloud"
    if any(k in c for k in ["box 4g", "box 5g", "internet mobile", "vsat",
                            "satellite", "liaison louée internet"]):
        return "internet_mobile"
    if "mbps" in c and any(k in c for k in ["fixes nationaux", "vers les fixes"]):
        return "internet_fixe"
    if any(k in c for k in ["fibre", "adsl", "infini", "forfaitfix",
                            "business box fixe", "business box fixe+",
                            "business box 4g", "business box 4g+",
                            "20 méga", "internet jusqu"]):
        return "internet_fixe"
    if any(k in c for k in ["himaya", "ddos", "fortinet", "sécurité",
                            "antivirus", "protection", "pare-feu"]):
        return "securite"
    if any(k in c for k in ["visioconférence", "ict", "bornes", "wi-fi",
                            "portail captif", "câblage", "connect plus",
                            "connect ", "réseau wifi", "connectivité"]):
        return "ict"
    if any(k in c for k in ["forfait", "pro connect", "illimité",
                            "pro national", "pass ", "recharge",
                            "roaming", "sms", "tic tac", "tac tac",
                            "abonnement", "communication", "tarif",
                            "appel", "minute", "go ", "data",
                            "carte sim", "prépayé", "voix"]):
        return "mobile"
    return "autre"

def is_navigation(chunk: str) -> bool:
    c = chunk.lower()
    if "sommaire" in c:
        return True
    lines = chunk.split("\n")
    nav_like = sum(1 for l in lines if re.search(r'\|\s*\d+\s*\|', l))
    return nav_like >= 5

splitter = RecursiveCharacterTextSplitter(
    chunk_size=700,
    chunk_overlap=120,
    separators=["\n\n", "\n", ". ", " ", ""],
)

def main():
    all_chunks = []
    stats = {}
    skipped_nav = 0
    skipped_short = 0

    for src in SOURCES:
        path = src["path"]
        operator = src["operator"]

        if not Path(path).exists():
            print(f"❌ Introuvable : {path}")
            continue

        print(f"\n📄 {path} ({operator})")
        md = pymupdf4llm.to_markdown(path)
        md = clean(md)
        print(f"   → {len(md)} caractères après nettoyage")

        raw_chunks = splitter.split_text(md)
        chunks_op = []

        for ch in raw_chunks:
            if len(ch.strip()) < 30:
                skipped_short += 1
                continue
            if is_navigation(ch):
                skipped_nav += 1
                continue
            chunks_op.append(ch)

        print(f"   → {len(chunks_op)} chunks (sur {len(raw_chunks)} bruts)")

        for i, ch in enumerate(chunks_op):
            all_chunks.append({
                "text": ch,
                "metadata": {
                    "operator": operator,
                    "service":  detect_service(ch),
                    "source":   Path(path).name,
                    "chunk_id": i,
                },
            })
        stats[operator] = len(chunks_op)

    Path("data/processed").mkdir(parents=True, exist_ok=True)
    with open("data/processed/chunks.json", "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 60)
    print(f"✅ {len(all_chunks)} chunks → data/processed/chunks.json")
    print(f"   (ignorés : {skipped_short} trop courts, {skipped_nav} sommaires)")
    print("=" * 60)
    for op, n in stats.items():
        print(f"   - {op:15s} : {n:3d} chunks")

    services = {}
    for c in all_chunks:
        s = c["metadata"]["service"]
        services[s] = services.get(s, 0) + 1
    print("\nPar service :")
    for s, n in sorted(services.items(), key=lambda x: -x[1]):
        print(f"   - {s:15s} : {n:3d} chunks")

if __name__ == "__main__":
    main()
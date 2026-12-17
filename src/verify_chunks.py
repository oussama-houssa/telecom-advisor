# src/verify_chunks.py
import json, re

chunks = json.load(open("data/processed/chunks.json", encoding="utf-8"))
print(f"Total chunks : {len(chunks)}\n")

required = {"operator", "service", "source", "chunk_id"}
missing = [i for i, c in enumerate(chunks) if not required.issubset(c["metadata"].keys())]
print(f"Métadonnées manquantes : {len(missing)}")

for name, pat in {
    "balise OCR <|ref|>": r'<\|',
    "doublon IAM":        r'\b(\w+(?:\s+\w+){0,5})\1\b',
    "doublon devise":     r'DH TTCDH TTC',
}.items():
    hits = sum(1 for c in chunks if re.search(pat, c["text"]))
    print(f"{'✅' if hits == 0 else f'⚠️  {hits} chunks'} {name}")

sizes = [len(c["text"]) for c in chunks]
print(f"\nTaille : min={min(sizes)}, max={max(sizes)}, moyenne={sum(sizes)//len(sizes)}")

price_chunks = sum(1 for c in chunks if "DH" in c["text"] or "dh" in c["text"])
print(f"Chunks avec prix : {price_chunks} ({price_chunks*100//len(chunks)}%)")

ops = set(c["metadata"]["operator"] for c in chunks)
print(f"\nOpérateurs : {ops}")

services = {}
for c in chunks:
    s = c["metadata"]["service"]
    services[s] = services.get(s, 0) + 1
print("\nPar service :")
for s, n in sorted(services.items(), key=lambda x: -x[1]):
    print(f"   - {s:15s} : {n:3d} chunks")

print("\n--- Aperçu 2 chunks 'autre' ---")
autres = [c for c in chunks if c["metadata"]["service"] == "autre"]
for c in autres[:2]:
    print(f"\n[{c['metadata']['operator']} | {c['metadata']['source']}]")
    print(c["text"][:250] + "…")
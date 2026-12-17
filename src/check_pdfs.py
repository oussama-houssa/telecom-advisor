# src/check_pdfs.py  
import pymupdf4llm

for path in ["data/raw/orange_b2b.pdf",
             "data/raw/maroc_telecom_b2b.pdf",
             "data/raw/inwi_b2b.pdf"]:
    print("=" * 60)
    print(path)
    print("=" * 60)
    md = pymupdf4llm.to_markdown(path)
    print(f"Longueur : {len(md)} caractères")
    print(md[:1200])
    print("...\n")
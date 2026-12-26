# Telecom AI Advisor

Assistant intelligent de recommandation des offres télécoms professionnelles (Inwi, Maroc Telecom, Orange Maroc), basé sur une architecture RAG.

## Fonctionnalités
- Chat en français avec historique
- Comparaison des trois opérateurs
- Filtres opérateur et budget mensuel
- Affichage des sources consultées
- Refus si l'information manque : « Information non trouvée dans les catalogues fournis. »

## Technologies
Python, PyMuPDF4LLM, LangChain, ChromaDB, HuggingFace (`paraphrase-multilingual-MiniLM-L12-v2`), Gemini, Streamlit.

## Structure
    data/raw/          Catalogues PDF
    data/processed/    chunks.json
    src/ingest.py      Extraction, nettoyage, découpage
    src/vectorstore.py Indexation ChromaDB
    src/rag.py         Recherche et génération
    src/app.py         Interface Streamlit

## Installation
Prérequis : Python 3.10 ou plus, clé API Google Gemini.

    git clone https://github.com/oussama-houssa/telecom-advisor.git
    cd telecom-advisor
    git checkout member-3
    python -m venv venv
    venv\Scripts\activate            # Linux/macOS : source venv/bin/activate
    pip install -r requirements.txt
    copy .env.example .env           # Linux/macOS : cp .env.example .env

Dans `.env`, renseigner `GOOGLE_API_KEY`. Ne jamais publier ce fichier.

## Utilisation
    python src/ingest.py             # génère chunks.json
    python src/vectorstore.py        # indexe les chunks
    streamlit run src/app.py         # http://localhost:8501

Avant une réindexation, supprimer le dossier `chroma_db/`.

## Scénarios de test
1. Quelles sont les offres mobiles proposées par les trois opérateurs ?
2. Quelles sont les offres data pour entreprises proposées par les trois opérateurs ?
3. Quelle offre recommandez-vous pour une entreprise ayant besoin d'une connexion Internet professionnelle ?

## Limites
- Vérifier les tarifs dans les catalogues officiels.
- Extraction du catalogue Orange partielle.

## Équipe

| Houssa Oussama | Préparation des données |
| Elanbi Khawla | RAG |
| Rebbouh Ali | Application, tests, démo |

Encadrant : M. Dalli — ENSA Safi, 2026/2027.
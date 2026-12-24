from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


OPERATORS = {
    "Orange": "Orange",
    "MarocTelecom": "Maroc Telecom",
    "Inwi": "inwi",
}

GREETINGS = {"hi", "hello", "hey", "bonjour", "bonsoir", "salut", "coucou"}

THEMES = {
    # fond, panneau, texte, accent, texte sur accent
    "Tous": ("#f6f6fa", "#ffffff", "#191724", "#2b2740", "#ffffff"),
    "Orange": ("#000000", "#171717", "#ffffff", "#ff7900", "#000000"),
    "MarocTelecom": ("#fff5f5", "#ffffff", "#2a0508", "#d0021b", "#ffffff"),
    "Inwi": ("#f8f4fc", "#ffffff", "#24053d", "#6a1b9a", "#ffffff"),
}

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;700;800&display=swap');
html, body, .stApp, .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp button, .stApp input {
    font-family: 'Outfit', sans-serif;
}
.stApp {
    color: var(--ink);
    background-color: var(--bg);
    background-image: radial-gradient(color-mix(in srgb, var(--accent) 22%, transparent) 1.5px, transparent 1.5px);
    background-size: 26px 26px;
}
[data-testid="stHeader"], [data-testid="stBottom"] > div { background: var(--bg); }
[data-testid="stSidebar"] { background: var(--panel); border-right: 3px solid var(--accent); }
.stApp h1, .stApp h2, .stApp h3, .stApp label, .stApp label p,
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"] { color: var(--ink); }
[data-testid="stCaptionContainer"] { opacity: .75; }

/* Bannière : ondes réseau */
.hero {
    position: relative; overflow: hidden; isolation: isolate;
    padding: 2.4rem 2rem; margin-bottom: 1.5rem; border-radius: 28px;
    background: var(--accent);
}
.stApp .hero h1, .stApp .hero p, .hero .chip { color: var(--on); position: relative; }
.hero h1 { font-size: clamp(1.9rem, 4vw, 3rem); font-weight: 800; line-height: 1.1; margin: 0 0 .6rem; padding: 0; }
.hero p { max-width: 560px; font-size: 1.05rem; margin: 0 0 1.1rem; }
.chip {
    display: inline-block; margin: 0 .4rem .4rem 0; padding: .3rem .85rem;
    border: 1.5px solid var(--on); border-radius: 99px; font-weight: 500; font-size: .85rem;
}
.wave {
    position: absolute; z-index: -1; right: -60px; top: 50%; width: 120px; height: 120px;
    margin-top: -60px; border: 3px solid var(--on); border-radius: 50%; opacity: 0;
    animation: wave 4.5s ease-out infinite;
}
.wave:nth-child(2) { animation-delay: 1.5s; }
.wave:nth-child(3) { animation-delay: 3s; }
@keyframes wave { from { transform: scale(.3); opacity: .5; } to { transform: scale(4); opacity: 0; } }

/* Composants */
div[data-testid="stChatMessage"], div[data-testid="stExpander"], [data-testid="stForm"] {
    background: var(--panel); border-radius: 18px;
    border: 1px solid color-mix(in srgb, var(--accent) 35%, transparent);
}
div[data-testid="stExpander"] details, div[data-testid="stExpander"] summary { background: var(--panel); color: var(--ink); }
div[data-testid="stChatMessage"] { animation: rise .35s ease-out; }
@keyframes rise { from { opacity: 0; transform: translateY(10px); } }
[data-testid="stAlert"] > div { background: color-mix(in srgb, var(--accent) 14%, var(--panel)); }
.stApp [data-baseweb="input"], .stApp [data-baseweb="base-input"], .stApp [data-baseweb="select"] > div,
[data-testid="stChatInput"] > div, [data-testid="stNumberInput"] button,
[data-baseweb="popover"] ul {
    background: var(--panel); color: var(--ink); border-color: var(--accent);
}
.stApp input, .stApp textarea, [data-baseweb="popover"] li { color: var(--ink); -webkit-text-fill-color: var(--ink); }
.stApp input::placeholder, .stApp textarea::placeholder { -webkit-text-fill-color: color-mix(in srgb, var(--ink) 60%, transparent); }
.stApp button[kind="secondary"], .stApp button[kind="primary"], .stApp button[kind="primaryFormSubmit"] {
    border-radius: 99px; border: 2px solid var(--accent); font-weight: 700;
    background: var(--panel); color: var(--ink); transition: transform .15s;
}
.stApp button[kind="primary"], .stApp button[kind="primaryFormSubmit"] { background: var(--accent); color: var(--on); }
.stApp button[kind^="primary"] p { color: var(--on); }
.stApp button[kind]:hover { transform: scale(1.03); }
.stTabs [data-baseweb="tab"] p { font-weight: 700; }
.stTabs [data-baseweb="tab-highlight"] { background: var(--accent); height: 4px; }
.operator-name {
    font-weight: 800; font-size: 1.1rem; padding: .6rem 1rem; margin-bottom: .75rem;
    border-radius: 12px;
}
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
"""

# Déposez les logos officiels (PNG) dans le dossier assets/
ASSETS = Path(__file__).parent / "assets"
LOGOS = {
    "Orange": ASSETS / "orange.png",
    "MarocTelecom": ASSETS / "maroc_telecom.png",
    "Inwi": ASSETS / "inwi.png",
}


def show_logo(operator: str, width: int = 120) -> None:
    path = LOGOS.get(operator)
    if path and path.is_file():
        st.image(str(path), width=width)


st.set_page_config(
    page_title="Telecom Advisor",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

def build_question(question: str, budget_enabled: bool, max_budget: int) -> str:
    cleaned = question.strip()
    if budget_enabled and not is_greeting(cleaned):
        cleaned += (
            f"\n\nContrainte de budget : recommande uniquement les offres dont "
            f"le prix mensuel indiqué dans les extraits ne dépasse pas "
            f"{max_budget} DH TTC/mois. Si le prix mensuel n'est pas clairement "
            "indiqué, précise qu'il ne peut pas être vérifié."
        )
    return cleaned


def is_greeting(question: str) -> bool:
    return question.strip().casefold().strip(" .,!?") in GREETINGS


def render_sources(sources: list[dict[str, Any]]) -> None:
    if not sources:
        return

    with st.expander(f"📚 Sources consultées · {len(sources)}", expanded=False):
        for index, source in enumerate(sources, start=1):
            operator = OPERATORS.get(
                str(source.get("operator", "")),
                str(source.get("operator", "Opérateur inconnu")),
            )
            st.markdown(f"**{index}. {operator}** · {source.get('service', '—')}")
            st.caption(
                f"{source.get('source', 'Document inconnu')} · "
                f"Extrait {source.get('chunk_id', '—')}"
            )
            excerpt = str(source.get("excerpt", "")).strip()
            if excerpt:
                st.markdown(f"> {excerpt}")
            if index < len(sources):
                st.divider()


def request_answer(question: str, operator_filter: str | None) -> dict[str, Any]:
    if is_greeting(question):
        return {
            "answer": (
                "Bonjour ! Je peux vous aider à trouver des offres, des tarifs "
                "ou des services dans les catalogues télécoms marocains."
            ),
            "sources": [],
            "error": None,
        }

    try:
        from src.rag import ask_advisor

        result = ask_advisor(
            question,
            operator_filter=operator_filter,
            k=6,
        )
        answer = str(result.get("answer", "Aucune réponse retournée."))
        if answer.startswith("Erreur lors de la génération de la réponse :"):
            return {"answer": "", "sources": [], "error": answer}
        return {
            "answer": answer,
            "sources": result.get("sources", []),
            "error": None,
        }
    except Exception as exc:
        return {
            "answer": "",
            "sources": [],
            "error": f"Impossible d’interroger le conseiller : {exc}",
        }


with st.sidebar:
    st.markdown("## 📡 Telecom Advisor")
    st.caption("Votre assistant pour comparer les offres télécoms au Maroc.")
    st.divider()
    st.markdown('<p class="section-label">Filtres de recherche</p>', unsafe_allow_html=True)
    selected_operator = st.selectbox(
        "Opérateur",
        options=["Tous", *OPERATORS.keys()],
        format_func=lambda value: "Tous les opérateurs"
        if value == "Tous"
        else OPERATORS[value],
        help="Dans le chat, limite les résultats à cet opérateur. L’onglet Comparer interroge toujours les trois.",
    )
    show_logo(selected_operator, 160)
    budget_enabled = st.toggle(
        "Appliquer un budget maximum",
        value=False,
        help="Ajoute une contrainte de prix à la question; les tarifs restent fondés sur les documents sources.",
    )
    max_budget = st.number_input(
        "Budget mensuel maximum (DH TTC)",
        min_value=0,
        max_value=50000,
        value=1000,
        step=100,
        disabled=not budget_enabled,
    )
    st.divider()
    st.caption("Les réponses s’appuient uniquement sur les catalogues indexés.")

bg, panel, ink, accent, on = THEMES[selected_operator]
st.markdown(
    f"<style>:root {{--bg:{bg}; --panel:{panel}; --ink:{ink}; --accent:{accent}; --on:{on};}}"
    f"{CSS}</style>",
    unsafe_allow_html=True,
)

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "comparison_results" not in st.session_state:
    st.session_state.comparison_results = None

st.markdown(
    """
    <div class="hero">
      <span class="wave"></span><span class="wave"></span><span class="wave"></span>
      <h1>Trouvez l’offre qui vous convient.</h1>
      <p>Posez votre question, nous cherchons dans les catalogues professionnels.</p>
      <span class="chip">📶 Mobile</span><span class="chip">⚡ Fibre</span><span class="chip">🏢 Entreprises</span>
    </div>
    """,
    unsafe_allow_html=True,
)

chat_tab, compare_tab = st.tabs(["💬  Chat avec historique", "⚖️  Comparer les opérateurs"])

with chat_tab:
    heading, clear_col = st.columns([5, 1])
    with heading:
        st.markdown("### Votre conversation")
        active_filter = (
            "Tous les opérateurs"
            if selected_operator == "Tous"
            else OPERATORS[selected_operator]
        )
        st.caption(f"Filtre actif · {active_filter}")
    with clear_col:
        if st.button("Effacer", use_container_width=True, help="Effacer l’historique de cette conversation"):
            st.session_state.chat_history = []
            st.rerun()

    if not st.session_state.chat_history:
        st.info(
            "Commencez par exemple avec : « Quelles offres fibre sont disponibles "
            "pour une petite entreprise ? »"
        )

    for turn in st.session_state.chat_history:
        with st.chat_message("user"):
            st.markdown(turn["question"])
        with st.chat_message("assistant"):
            if turn.get("error"):
                st.error(turn["error"])
            else:
                st.markdown(turn["answer"])
                render_sources(turn.get("sources", []))

    question = st.chat_input("Posez votre question sur les offres télécoms…")
    if question:
        full_question = build_question(question, budget_enabled, int(max_budget))
        with st.spinner("Recherche dans les catalogues…"):
            result = request_answer(
                full_question,
                None if selected_operator == "Tous" else selected_operator,
            )
        st.session_state.chat_history.append(
            {
                "question": question,
                "answer": result["answer"],
                "sources": result["sources"],
                "error": result.get("error"),
            }
        )
        st.rerun()

with compare_tab:
    st.markdown("### Une question, trois catalogues")
    st.caption(
        "Chaque opérateur est interrogé séparément pour une comparaison plus lisible. "
        "Les filtres de budget de la barre latérale s’appliquent aussi ici."
    )
    with st.form("comparison_form"):
        comparison_question = st.text_input(
            "Que souhaitez-vous comparer ?",
            placeholder="Ex. Quel forfait mobile professionnel offre le plus de data ?",
        )
        compare_submitted = st.form_submit_button(
            "Comparer les 3 opérateurs",
            type="primary",
            use_container_width=True,
        )

    if compare_submitted:
        if not comparison_question.strip():
            st.warning("Saisissez une question avant de lancer la comparaison.")
        else:
            results: dict[str, dict[str, Any]] = {}
            request = build_question(
                comparison_question,
                budget_enabled,
                int(max_budget),
            )
            progress = st.progress(0, text="Préparation de la comparaison…")
            for index, operator in enumerate(OPERATORS):
                progress.progress(
                    index / len(OPERATORS),
                    text=f"Consultation de {OPERATORS[operator]}…",
                )
                results[operator] = request_answer(request, operator)
            progress.progress(1.0, text="Comparaison terminée.")
            st.session_state.comparison_results = {
                "question": comparison_question,
                "results": results,
            }

    comparison = st.session_state.comparison_results
    if comparison:
        st.markdown(f"**Question :** {comparison['question']}")
        columns = st.columns(3)
        for column, operator in zip(columns, OPERATORS):
            result = comparison["results"][operator]
            with column:
                with st.container(border=True):
                    show_logo(operator)
                    st.markdown(
                        f'<div class="operator-name" style="background:{THEMES[operator][3]};'
                        f'color:{THEMES[operator][4]}">{OPERATORS[operator]}</div>',
                        unsafe_allow_html=True,
                    )
                    if result.get("error"):
                        st.error(result["error"])
                    else:
                        st.markdown(result["answer"])
                        render_sources(result.get("sources", []))
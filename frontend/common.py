# =============================================================================
# FRONTEND/COMMON.PY — Elementi condivisi tra le pagine
# =============================================================================
# Prima di questo modulo ogni pagina ripeteva gli stessi blocchi: il preambolo
# di setup (config pagina + tema + sessione + sidebar), il pattern
# spinner/try/except attorno alle chiamate ai servizi, i wrapper della "carta
# pergamena", la resa delle fonti e i selettori con opzione personalizzata.
# Qui vive la versione unica di ciascun blocco: le pagine restano corte e
# una correzione va fatta in un punto solo.
# =============================================================================

import uuid
from contextlib import contextmanager

import streamlit as st

from frontend.i18n import t, SUPPORTED_LANGUAGES, SUPPORTED_SYSTEMS
from frontend.style import apply_theme
from rag.vectorstore import has_any_manual


def init_session() -> None:
    """Inizializza le chiavi di session_state se mancano."""
    if "session_id" not in st.session_state:
        st.session_state["session_id"] = uuid.uuid4().hex
    st.session_state.setdefault("language", "Italiano")
    st.session_state.setdefault("system", "D&D 5e")
    st.session_state.setdefault("unit_system", "imperial")
    st.session_state.setdefault("uploaded_manuals", [])


def render_sidebar() -> str:
    """
    Disegna la sidebar comune: selettori lingua/sistema/unità e stato manuali.
    Ritorna la lingua scelta (il "sistema" resta visibile nella UI ma non serve
    alle pagine: esiste solo D&D 5e).
    """
    with st.sidebar:
        st.markdown("### GrimoireAI")

        lang = st.selectbox(
            t("language", st.session_state["language"]),
            SUPPORTED_LANGUAGES,
            index=SUPPORTED_LANGUAGES.index(st.session_state["language"]),
            key="language",
        )
        st.selectbox(t("system", lang), SUPPORTED_SYSTEMS, key="system")

        # Selettore unità di misura: imperiale (D&D nativo) o metrico.
        # Mostriamo etichette tradotte, ma salviamo il valore canonico.
        unit_labels = [t("unit_imperial", lang), t("unit_metric", lang)]
        unit_values = ["imperial", "metric"]
        current_idx = unit_values.index(st.session_state.get("unit_system", "imperial"))
        chosen = st.radio(t("unit_system", lang), unit_labels, index=current_idx)
        st.session_state["unit_system"] = unit_values[unit_labels.index(chosen)]

        st.markdown("---")
        # Stato dei manuali disponibili per la sessione.
        # Avvolto in try/except: se gli embeddings/Chroma non sono pronti
        # (es. prima esecuzione, GPU non disponibile) la UI non deve crashare.
        try:
            if has_any_manual(st.session_state["session_id"]):
                manuals = st.session_state.get("uploaded_manuals", [])
                if manuals:
                    st.success(f"📖 {t('manuals_available', lang)}: {', '.join(manuals)}")
                else:
                    st.info("📖 SRD")
            else:
                st.warning(t("no_manuals", lang))
        except Exception:
            st.caption("📖 —")

    return lang


def setup_page(title: str, icon: str) -> tuple[str, str]:
    """
    Preambolo comune di OGNI pagina: config + tema + sessione + sidebar.

    Sostituisce le ~10 righe identiche che aprivano ogni file-pagina.
    NOTA: `import _bootstrap` deve comunque restare la PRIMA riga di ogni
    pagina (sistema il sys.path prima che questo modulo sia importabile).

    Returns:
        (lingua scelta, session_id)
    """
    st.set_page_config(page_title=title, page_icon=icon, layout="wide")
    apply_theme()
    init_session()
    lang = render_sidebar()
    return lang, st.session_state["session_id"]


def run_service(lang: str, fn, *args, **kwargs):
    """
    Esegue una chiamata a un servizio con spinner e gestione errori uniforme.

    Il pattern «spinner → try → st.error» era ripetuto ~11 volte nelle pagine.
    Ritorna il risultato della funzione, oppure None se è fallita (l'errore
    viene mostrato all'utente con st.error, non rilanciato).
    """
    with st.spinner(t("loading", lang)):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            st.error(f"{t('error', lang)}: {e}")
            return None


@contextmanager
def parchment_card():
    """
    Context manager per la "carta pergamena" (il riquadro a tema del risultato).
    Uso:  with parchment_card(): st.markdown(...)
    """
    st.markdown('<div class="parchment-card">', unsafe_allow_html=True)
    try:
        yield
    finally:
        st.markdown('</div>', unsafe_allow_html=True)


def render_sources(items, lang: str) -> None:
    """
    Mostra le fonti dai manuali in un expander: «N — manuale, p. X» + estratto.

    Accetta sia Document di LangChain (con .metadata/.page_content) sia dict
    già preparati {"manual", "page", "text"}: la chat salva dict in cronologia,
    il consulente incantesimi passa i Document direttamente.
    """
    if not items:
        return
    with st.expander(t("sources", lang)):
        for i, src in enumerate(items, 1):
            if isinstance(src, dict):
                manual, page, text = src["manual"], src["page"], src["text"]
            else:
                manual = src.metadata.get("manual", "?")
                page = src.metadata.get("page", "?")
                text = src.page_content[:250] + "..."
            st.markdown(f"**{i}** — {manual}, p. {page}")
            st.text(text)


def render_stat_block(stat: dict) -> None:
    """
    Mostra un blocco statistiche (dict flessibile generato dall'LLM)
    distinguendo numeri, stringhe, liste e sotto-dizionari.
    Usato per NPC, mostri e bestiario delle campagne.
    """
    scalars = {k: v for k, v in stat.items() if isinstance(v, (int, float))}
    strings = {k: v for k, v in stat.items() if isinstance(v, str)}
    lists = {k: v for k, v in stat.items() if isinstance(v, list)}
    dicts = {k: v for k, v in stat.items() if isinstance(v, dict)}

    if scalars:
        cols = st.columns(min(len(scalars), 6))
        for i, (k, v) in enumerate(scalars.items()):
            cols[i % len(cols)].metric(k.upper(), v)

    for k, v in strings.items():
        st.markdown(f"**{k.capitalize()}:** {v}")

    for k, items in lists.items():
        st.markdown(f"**{k.capitalize()}:**")
        for item in items:
            if isinstance(item, dict):
                title = item.get("name") or item.get("type") or ""
                rest = "  ·  ".join(f"*{ik}:* {iv}" for ik, iv in item.items() if ik != "name")
                st.markdown(f"- **{title}** — {rest}")
            else:
                st.markdown(f"- {item}")

    for k, sub in dicts.items():
        with st.expander(f"**{k.capitalize()}**"):
            for sk, sv in sub.items():
                st.markdown(f"**{sk}:** {sv}")


def choice_with_custom(label: str, names: list[str], lang: str, key: str,
                       allow_none: bool = False) -> str:
    """
    Selectbox con opzione "personalizzata" (testo libero) ed eventuale "nessuna".

    Il pattern era ripetuto 5 volte tra Giocatore e Dungeon Master per razza,
    classe e sottoclasse. Ritorna il valore scelto, il testo digitato per
    l'opzione personalizzata, o "" per "nessuna".
    """
    options = ([t("none_option", lang)] if allow_none else []) \
        + names + [t("custom_option", lang)]
    choice = st.selectbox(label, options, key=key)
    if choice == t("custom_option", lang):
        return st.text_input(f"{label} ✏️", key=f"{key}_custom")
    if allow_none and choice == t("none_option", lang):
        return ""
    return choice

# =============================================================================
# FRONTEND/COMMON.PY — Elementi condivisi tra le pagine
# =============================================================================
# Evita di duplicare in ogni pagina la sidebar (selettore lingua + stato dei
# manuali) e l'inizializzazione della sessione.
# =============================================================================

import uuid

import streamlit as st

from frontend.i18n import t, SUPPORTED_LANGUAGES, SUPPORTED_SYSTEMS
from rag.vectorstore import has_any_manual


def init_session() -> None:
    """Inizializza le chiavi di session_state se mancano."""
    if "session_id" not in st.session_state:
        st.session_state["session_id"] = uuid.uuid4().hex
    st.session_state.setdefault("language", "Italiano")
    st.session_state.setdefault("system", "D&D 5e")
    st.session_state.setdefault("unit_system", "imperial")
    st.session_state.setdefault("uploaded_manuals", [])


def render_sidebar() -> tuple[str, str]:
    """
    Disegna la sidebar comune: selettore lingua e sistema.
    Ritorna (language, system) aggiornati.
    """
    with st.sidebar:
        st.markdown("### GrimoireAI")

        lang = st.selectbox(
            t("language", st.session_state["language"]),
            SUPPORTED_LANGUAGES,
            index=SUPPORTED_LANGUAGES.index(st.session_state["language"]),
            key="language",
        )
        system = st.selectbox(
            t("system", lang),
            SUPPORTED_SYSTEMS,
            key="system",
        )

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

    return lang, system

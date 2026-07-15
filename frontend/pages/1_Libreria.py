# =============================================================================
# FRONTEND/PAGES/1_LIBRERIA.PY — Caricamento dei manuali PDF
# =============================================================================
# L'utente carica i propri manuali. Vengono elaborati (chunk + embeddings) e
# indicizzati nel vectorstore della sessione, pronti per arricchire le
# generazioni e la chat.
# =============================================================================

import _bootstrap  # noqa

import streamlit as st

from frontend.style import apply_theme
from frontend.common import init_session, render_sidebar
from frontend.i18n import t
from rag.ingestion import ingest_pdf_bytes
from rag.vectorstore import reset_session

st.set_page_config(page_title="Libreria — GrimoireAI", page_icon="📚", layout="wide")
apply_theme()

init_session()
lang, system = render_sidebar()
session_id = st.session_state["session_id"]

st.title(t("library_title", lang))
st.markdown(t("library_desc", lang))
st.markdown("---")

# -----------------------------------------------------------------------------
# Caricamento PDF
# -----------------------------------------------------------------------------
uploaded = st.file_uploader(t("upload_pdf", lang), type=["pdf"], accept_multiple_files=True)

if uploaded:
    for file in uploaded:
        # Evita di reindicizzare un manuale già caricato in questa sessione
        if file.name in st.session_state["uploaded_manuals"]:
            continue
        with st.spinner(f"{t('processing', lang)} ({file.name})"):
            try:
                n = ingest_pdf_bytes(file.getvalue(), file.name, session_id)
                st.session_state["uploaded_manuals"].append(file.name)
                st.success(f"✓ {t('indexed_ok', lang)}: {file.name} ({n} chunk)")
            except Exception as e:
                st.error(f"{t('error', lang)}: {e}")

# -----------------------------------------------------------------------------
# Manuali già caricati + reset
# -----------------------------------------------------------------------------
st.markdown("---")
manuals = st.session_state.get("uploaded_manuals", [])
if manuals:
    st.markdown(f"### {t('uploaded_manuals', lang)}")
    for m in manuals:
        st.markdown(f"- 📖 {m}")

    if st.button(t("reset_session", lang), type="secondary"):
        reset_session(session_id)
        st.session_state["uploaded_manuals"] = []
        st.rerun()
else:
    st.info(t("no_manuals", lang))

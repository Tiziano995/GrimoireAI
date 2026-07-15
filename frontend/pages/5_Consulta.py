# =============================================================================
# FRONTEND/PAGES/5_CONSULTA.PY — Consulta i PDF dei manuali (forma originale)
# =============================================================================
# Mostra i PDF (SRD + caricati) nella loro impaginazione ORIGINALE: ogni pagina
# viene renderizzata come immagine con PyMuPDF, con navigazione pagina per pagina.
# Include una RICERCA testuale che trova le pagine contenenti una parola e vi
# salta direttamente.
# =============================================================================

import _bootstrap  # noqa

import streamlit as st

from frontend.style import apply_theme
from frontend.common import init_session, render_sidebar
from frontend.i18n import t
from services import manual_reader

st.set_page_config(page_title="Consulta — GrimoireAI", page_icon="📖", layout="wide")
apply_theme()

init_session()
lang, system = render_sidebar()

st.session_state.setdefault("consulta_page", 1)
st.session_state.setdefault("consulta_query", "")

st.title(t("consulta_title", lang))
st.markdown(t("consulta_desc", lang))
st.markdown("---")

# -----------------------------------------------------------------------------
# Elenco dei PDF disponibili
# -----------------------------------------------------------------------------
pdfs = manual_reader.list_pdfs()
if not pdfs:
    st.info(t("no_manuals_browse", lang))
    st.stop()

labels = [p["label"] for p in pdfs]
chosen_label = st.selectbox(t("select_manual", lang), labels, key="consulta_pdf")
chosen = next(p for p in pdfs if p["label"] == chosen_label)
pdf_path = chosen["path"]
total = manual_reader.page_count(pdf_path)

# -----------------------------------------------------------------------------
# RICERCA — trova la pagina che contiene una parola e saltaci
# -----------------------------------------------------------------------------
with st.form("consulta_search_form"):
    fc1, fc2 = st.columns([4, 1])
    with fc1:
        query_input = st.text_input(t("search_manual", lang),
                                    value=st.session_state["consulta_query"],
                                    label_visibility="collapsed",
                                    placeholder=t("search_manual", lang))
    with fc2:
        submitted = st.form_submit_button(t("search_btn", lang), use_container_width=True)
if submitted:
    st.session_state["consulta_query"] = query_input.strip()

query = st.session_state["consulta_query"]
if query:
    matches = manual_reader.search_pdf(pdf_path, query)
    if not matches:
        st.warning(t("no_results", lang))
    else:
        st.caption(f"🔎 {len(matches)} {t('results_found', lang)}")
        opts = [f"{t('page_label', lang)} {m['page']} — {m['snippet']}" for m in matches]
        gc1, gc2 = st.columns([4, 1])
        with gc1:
            sel = st.selectbox(t("go_to_page", lang), opts, key="consulta_match",
                               label_visibility="collapsed")
        with gc2:
            if st.button(t("go_btn", lang), use_container_width=True):
                # Salta alla pagina scelta (prima che il number_input sia creato)
                st.session_state["consulta_page"] = matches[opts.index(sel)]["page"]

st.markdown("---")

# -----------------------------------------------------------------------------
# Barra di controllo: pagina · zoom · download
# -----------------------------------------------------------------------------
# Clamp della pagina corrente all'intervallo valido del PDF selezionato.
st.session_state["consulta_page"] = min(max(1, int(st.session_state["consulta_page"])), total)

c_page, c_zoom, c_dl = st.columns([2, 1, 1])
with c_page:
    page = st.number_input(
        f"{t('page_label', lang)} (1–{total})",
        min_value=1, max_value=total, step=1, key="consulta_page",
    )
with c_zoom:
    zoom_label = st.selectbox(t("zoom", lang), ["100%", "130%", "160%", "200%"],
                              index=1, key="consulta_zoom")
    dpi = {"100%": 100, "130%": 130, "160%": 160, "200%": 200}[zoom_label]
with c_dl:
    st.markdown("&nbsp;", unsafe_allow_html=True)
    st.download_button(
        t("download_pdf", lang),
        data=manual_reader.get_pdf_bytes(pdf_path),
        file_name=f"{chosen_label.split('· ')[-1].strip()}.pdf",
        mime="application/pdf",
    )

st.caption(f"{t('page_label', lang)} {int(page)} / {total}")

# -----------------------------------------------------------------------------
# Rendering della pagina (impaginazione originale)
# -----------------------------------------------------------------------------
try:
    img = manual_reader.render_page(pdf_path, int(page) - 1, dpi=dpi)
    left, mid, right = st.columns([1, 3, 1])
    with mid:
        st.image(img, use_container_width=True)
except Exception as e:
    st.error(f"{t('error', lang)}: {e}")

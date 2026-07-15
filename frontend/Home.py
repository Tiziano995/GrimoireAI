# =============================================================================
# FRONTEND/HOME.PY — Pagina di avvio di GrimoireAI
# =============================================================================
# Punto di ingresso dell'app (streamlit run frontend/Home.py).
# Inizializza la sessione e presenta lingua, sistema e navigazione.
# =============================================================================

import _bootstrap  # noqa

import streamlit as st

from frontend.style import apply_theme
from frontend.common import init_session, render_sidebar
from frontend.i18n import t

st.set_page_config(page_title="GrimoireAI", page_icon="📖", layout="wide")
apply_theme()

init_session()
lang, system = render_sidebar()

# -----------------------------------------------------------------------------
# Contenuto principale
# -----------------------------------------------------------------------------
st.title("📖 GrimoireAI")
st.markdown(f"### {t('app_tagline', lang)}")
st.markdown("---")

st.markdown(f"## {t('home_welcome', lang)}")
st.markdown(t("home_choose", lang))
st.success(t("session_ready", lang))

# Schede di navigazione
st.markdown("---")
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    st.markdown(f"#### {t('nav_library', lang)}")
    st.caption(t("library_desc", lang))
with c2:
    st.markdown(f"#### {t('nav_player', lang)}")
    st.caption(t("tab_character", lang))
with c3:
    st.markdown(f"#### {t('nav_dm', lang)}")
    st.caption(t("tab_campaign", lang) + " · " + t("tab_npc", lang))
with c4:
    st.markdown(f"#### {t('nav_consulta', lang)}")
    st.caption(t("consulta_desc", lang))
with c5:
    st.markdown(f"#### {t('nav_chat', lang)}")
    st.caption(t("chat_desc", lang))

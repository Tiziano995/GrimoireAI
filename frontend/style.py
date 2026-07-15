# =============================================================================
# FRONTEND/STYLE.PY — Tema grafico di GrimoireAI
# =============================================================================
# Applica uno stile "fantasy/pergamena" coerente a tutte le pagine.
# Importato da ogni pagina con:  from frontend.style import apply_theme
# =============================================================================

import streamlit as st

_CSS = """
<style>
/* Sfondo e colori principali */
.stApp {
    background: linear-gradient(135deg, #f5efe0 0%, #ece0c8 100%);
}

/* Titoli in stile medievale */
h1, h2, h3 {
    color: #5a3a1a;
    font-family: 'Georgia', serif;
}

/* Card a pergamena per i contenuti generati */
.parchment-card {
    background: #fdf8ec;
    border: 1px solid #c8a96a;
    border-radius: 10px;
    padding: 1.5rem;
    box-shadow: 0 2px 8px rgba(120, 80, 40, 0.15);
    margin-bottom: 1rem;
}

/* Bottoni primari */
.stButton > button {
    border-radius: 8px;
    font-weight: 600;
}

/* Metriche (caratteristiche) */
[data-testid="stMetricValue"] {
    color: #5a3a1a;
    font-size: 1.4rem;
}

/* Blocco per la lettura dei manuali (pagina Consulta) */
.manual-page {
    background: #fdf8ec;
    color: #3a2a1a;
    border: 1px solid #c8a96a;
    border-radius: 10px;
    padding: 1.4rem 1.7rem;
    box-shadow: 0 2px 8px rgba(120, 80, 40, 0.15);
    font-family: 'Georgia', serif;
    line-height: 1.6;
    white-space: pre-wrap;
}
.manual-page mark {
    background: #e8c98a;
    color: #3a2a1a;
    padding: 0 2px;
    border-radius: 3px;
}
</style>
"""


def apply_theme() -> None:
    """Inietta il CSS del tema nella pagina corrente."""
    st.markdown(_CSS, unsafe_allow_html=True)

# =============================================================================
# FRONTEND/_BOOTSTRAP.PY — Correzione del percorso di importazione
# =============================================================================
# Problema: Streamlit avvia i file dentro frontend/, quindi Python non "vede"
# i pacchetti nella radice del progetto (rag, services, schemas, data).
# Soluzione: aggiungiamo la radice del progetto a sys.path.
#
# Ogni pagina importa questo modulo per PRIMA cosa:  import _bootstrap  # noqa
# =============================================================================

import sys
from pathlib import Path

# frontend/_bootstrap.py → frontend/ → radice progetto
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

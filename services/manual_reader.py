# =============================================================================
# SERVICES/MANUAL_READER.PY — Accesso ai PDF dei manuali (SRD + caricati)
# =============================================================================
# Serve alla sezione "Consulta Manuali": permette di sfogliare i PDF nella loro
# forma ORIGINALE (impaginazione reale), pagina per pagina.
#
# Come funziona:
# - I PDF del SRD stanno in data/manuals/srd/.
# - I PDF caricati dall'utente vengono salvati in data/manuals/uploaded/.
# - Ogni pagina viene renderizzata come immagine PNG con PyMuPDF (fitz): così si
#   vede il layout originale del manuale, velocemente (una pagina alla volta).
# =============================================================================

import re
from functools import lru_cache
from pathlib import Path

import fitz  # PyMuPDF

from rag.config import PROJECT_ROOT, settings

# Cartella dove salviamo i PDF caricati dall'utente (per poterli riconsultare).
UPLOAD_DIR = PROJECT_ROOT / "data" / "manuals" / "uploaded"


def _slug(text: str) -> str:
    """Nome file sicuro a partire dal nome del manuale."""
    s = re.sub(r"[^a-zA-Z0-9._-]+", "_", text.strip()).strip("_")
    return s or "manuale"


# =============================================================================
# SALVATAGGIO DEL PDF CARICATO
# =============================================================================
def save_uploaded_pdf(file_bytes: bytes, filename: str) -> Path:
    """Salva su disco un PDF caricato, così resta consultabile in futuro."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    name = _slug(Path(filename).stem) + ".pdf"
    path = UPLOAD_DIR / name
    path.write_bytes(file_bytes)
    print(f"[MANUAL_READER] PDF salvato: {path.name}")
    return path


# =============================================================================
# ELENCO DEI PDF DISPONIBILI
# =============================================================================
def _pretty_label(stem: str, source: str) -> str:
    """Etichetta leggibile per il menu (senza underscore, con badge sorgente)."""
    clean = stem.replace("_", " ").replace("-", " ").strip()
    badge = "📘 SRD" if source == "srd" else "📄 Caricato"
    return f"{badge} · {clean}"


def list_pdfs() -> list[dict]:
    """
    Elenca i PDF consultabili.
    Ritorna una lista di dict: {"label": str, "path": str, "source": str}
    ordinata: prima i manuali caricati, poi il SRD.
    """
    items: list[dict] = []

    # SRD (su disco)
    srd_dir = settings.srd_manual_path
    if srd_dir.exists():
        for pdf in sorted(srd_dir.glob("*.pdf")):
            items.append({
                "label": _pretty_label(pdf.stem, "srd"),
                "path": str(pdf), "source": "srd",
            })

    # Caricati dall'utente
    if UPLOAD_DIR.exists():
        for pdf in sorted(UPLOAD_DIR.glob("*.pdf")):
            items.append({
                "label": _pretty_label(pdf.stem, "uploaded"),
                "path": str(pdf), "source": "uploaded",
            })

    # Prima i caricati, poi il SRD
    items.sort(key=lambda x: (x["source"] != "uploaded", x["label"]))
    return items


# =============================================================================
# RENDERING DELLE PAGINE (impaginazione originale)
# =============================================================================
@lru_cache(maxsize=32)
def page_count(pdf_path: str) -> int:
    """Numero di pagine del PDF."""
    with fitz.open(pdf_path) as doc:
        return doc.page_count


@lru_cache(maxsize=64)
def render_page(pdf_path: str, page_index: int, dpi: int = 130) -> bytes:
    """
    Renderizza una pagina (0-based) come immagine PNG con l'impaginazione reale.
    In cache: rivedere una pagina già vista è immediato.
    """
    with fitz.open(pdf_path) as doc:
        page = doc[page_index]
        pix = page.get_pixmap(dpi=dpi)
        return pix.tobytes("png")


@lru_cache(maxsize=4)
def get_pdf_bytes(pdf_path: str) -> bytes:
    """
    Restituisce i byte del PDF (per il pulsante di download).
    In cache: Streamlit riesegue la pagina a ogni interazione e senza cache
    rileggeremmo l'INTERO file da disco a ogni rerun solo per il download_button.
    """
    return Path(pdf_path).read_bytes()


# =============================================================================
# RICERCA TESTUALE (trova la pagina che contiene una parola)
# =============================================================================
@lru_cache(maxsize=8)
def _pages_text(pdf_path: str) -> tuple:
    """
    Testo di ogni pagina del PDF (cache). Serve alla ricerca.
    Usiamo pypdf (non PyMuPDF) perché su alcuni PDF l'estrazione testo di
    PyMuPDF produce caratteri corrotti, mentre pypdf resta pulita.
    """
    from pypdf import PdfReader
    reader = PdfReader(pdf_path)
    return tuple((page.extract_text() or "") for page in reader.pages)


def search_pdf(pdf_path: str, keyword: str, context_chars: int = 160) -> list[dict]:
    """
    Cerca una parola nel PDF (substring, case-insensitive).

    Returns:
        Lista di {"page": int (1-based), "snippet": str} per ogni pagina che
        contiene il termine, con un estratto attorno alla prima occorrenza.
    """
    kw = keyword.strip().lower()
    if not kw:
        return []
    out = []
    for i, text in enumerate(_pages_text(pdf_path)):
        pos = text.lower().find(kw)
        if pos == -1:
            continue
        start = max(0, pos - context_chars // 2)
        end = min(len(text), pos + len(keyword) + context_chars // 2)
        snippet = text[start:end].replace("\n", " ").strip()
        snippet = ("…" if start > 0 else "") + snippet + ("…" if end < len(text) else "")
        out.append({"page": i + 1, "snippet": snippet})
    return out

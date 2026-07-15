# =============================================================================
# RAG/INGESTION.PY — Elaborazione dei PDF e indicizzazione nei vectorstore
# =============================================================================
# Il flusso di "ingestione" di un manuale:
#   1. PARSING   — estrae il testo da ogni pagina del PDF (pypdf).
#   2. CHUNKING  — divide il testo in pezzi sovrapposti. Perché?
#        - Un manuale intero è troppo lungo per stare in un prompt.
#        - Cercando, vogliamo recuperare solo i paragrafi pertinenti.
#        - L'overlap (sovrapposizione) evita di "tagliare" una regola a metà.
#   3. INDEXING  — calcola gli embeddings dei chunk e li salva in Chroma.
#
# Due punti di ingresso:
#   - ingest_pdf_bytes()  → per i PDF caricati dall'utente (sessione).
#   - ingest_srd_folder() → per indicizzare il SRD di base una volta sola.
# =============================================================================

import tempfile
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag.config import settings
from rag.vectorstore import (
    get_base_vectorstore,
    get_session_vectorstore,
    BASE_COLLECTION,
)


def _make_splitter() -> RecursiveCharacterTextSplitter:
    """Crea il suddivisore di testo con i parametri dal .env."""
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        # Prova a spezzare prima sui paragrafi, poi righe, poi spazi: così i
        # chunk seguono la struttura naturale del testo invece di tagliare a caso.
        separators=["\n\n", "\n", ". ", " ", ""],
    )


def _load_and_split(pdf_path: Path, manual_name: str) -> list[Document]:
    """
    Carica un PDF, lo divide in chunk e aggiunge metadati (nome manuale, pagina).
    """
    loader = PyPDFLoader(str(pdf_path))
    pages = loader.load()  # un Document per pagina

    splitter = _make_splitter()
    chunks = splitter.split_documents(pages)

    # Arricchiamo i metadati: utile per citare le fonti nel frontend.
    for chunk in chunks:
        chunk.metadata["manual"] = manual_name
        # PyPDFLoader mette già "page" nei metadati (0-based): lo rendiamo 1-based.
        if "page" in chunk.metadata:
            chunk.metadata["page"] = chunk.metadata["page"] + 1

    return chunks


# =============================================================================
# INGESTIONE DI UN MANUALE CARICATO DALL'UTENTE
# =============================================================================
def ingest_pdf_bytes(file_bytes: bytes, filename: str, session_id: str) -> int:
    """
    Indicizza un PDF caricato dall'utente nella collection della sessione.

    Args:
        file_bytes: Contenuto binario del PDF (da st.file_uploader).
        filename: Nome del file, usato come etichetta del manuale.
        session_id: Sessione in cui salvare l'indice.

    Returns:
        Numero di chunk indicizzati.
    """
    manual_name = Path(filename).stem
    print(f"[INGESTION] Elaborazione '{manual_name}' per sessione {session_id[:8]}...")

    # Salva il PDF originale su disco, così resta consultabile nella sezione
    # "Consulta Manuali" (visualizzazione dell'impaginazione reale).
    try:
        from services.manual_reader import save_uploaded_pdf
        save_uploaded_pdf(file_bytes, filename)
    except Exception as e:
        print(f"[INGESTION] Impossibile salvare il PDF per la consulta: {e}")

    # PyPDFLoader vuole un percorso su disco: scriviamo un file temporaneo.
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = Path(tmp.name)

    try:
        chunks = _load_and_split(tmp_path, manual_name)
        if not chunks:
            print(f"[INGESTION] Nessun testo estratto da '{manual_name}'.")
            return 0
        vs = get_session_vectorstore(session_id)
        vs.add_documents(chunks)
        print(f"[INGESTION] '{manual_name}': {len(chunks)} chunk indicizzati.")
        return len(chunks)
    finally:
        tmp_path.unlink(missing_ok=True)  # rimuove il file temporaneo


# =============================================================================
# INGESTIONE DEL MANUALE SRD DI BASE (una sola volta)
# =============================================================================
def ingest_srd_folder(force: bool = False) -> int:
    """
    Indicizza tutti i PDF nella cartella SRD nella collection di base.
    Da eseguire una volta sola (es. con uno script di setup).

    Args:
        force: Se True, reindicizza anche se la collection di base è già piena.

    Returns:
        Numero totale di chunk indicizzati (0 se già presente o cartella vuota).
    """
    base_vs = get_base_vectorstore()

    # Se la base è già popolata e non forziamo, saltiamo.
    try:
        existing = base_vs._collection.count()
    except Exception:
        existing = 0
    if existing > 0 and not force:
        print(f"[INGESTION] SRD già indicizzato ({existing} chunk). Salto.")
        return 0

    if force and existing > 0:
        base_vs.delete_collection()
        # Il factory è cachato (lru_cache): senza cache_clear() riavremmo la
        # STESSA istanza appena cancellata invece di una collection nuova.
        get_base_vectorstore.cache_clear()
        base_vs = get_base_vectorstore()  # ricrea la collection vuota

    srd_dir = settings.srd_manual_path
    pdf_files = sorted(srd_dir.glob("*.pdf"))
    if not pdf_files:
        print(f"[INGESTION] Nessun PDF in {srd_dir}. Aggiungi il SRD e riprova.")
        return 0

    total = 0
    for pdf_path in pdf_files:
        chunks = _load_and_split(pdf_path, f"SRD - {pdf_path.stem}")
        if chunks:
            base_vs.add_documents(chunks)
            total += len(chunks)
            print(f"[INGESTION] SRD '{pdf_path.name}': {len(chunks)} chunk.")

    print(f"[INGESTION] SRD di base indicizzato: {total} chunk totali "
          f"(collection '{BASE_COLLECTION}').")
    return total

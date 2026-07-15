# =============================================================================
# RAG/VECTORSTORE.PY — Gestione dei database vettoriali (Chroma)
# =============================================================================
# ARCHITETTURA A DUE LIVELLI (la scelta di design chiave del progetto):
#
#   1. COLLECTION DI BASE ("base_srd")
#      Contiene il manuale SRD open-source, indicizzato UNA volta sola.
#      È condivisa da tutte le sessioni: il "pavimento" di regole sempre
#      disponibile, così il programma non è mai vuoto.
#
#   2. COLLECTION PER SESSIONE ("session_<id>")
#      Contiene i manuali che l'utente carica nella sua sessione.
#      Separata per ogni utente, arricchisce e ha priorità sulla base.
#
# Quando cerchiamo informazioni (search), interroghiamo ENTRAMBE le collection
# e uniamo i risultati: prima i manuali dell'utente, poi il SRD di base.
#
# Perché Chroma?
# - Database vettoriale locale, nessun server esterno da avviare.
# - Persistente su disco: l'indice sopravvive ai riavvii.
# =============================================================================

from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.documents import Document

from rag.config import settings
from rag.embeddings import get_embeddings

# Nome della collection condivisa che ospita il manuale SRD.
BASE_COLLECTION = "base_srd"


def _persist_dir() -> str:
    """Percorso (stringa) della cartella persistente di Chroma."""
    path = settings.vectorstore_path
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


# I factory qui sotto sono CACHATI con lru_cache (stesso pattern di rag/llm.py
# e rag/embeddings.py): costruire un oggetto Chroma significa aprire il database
# persistente su disco, e prima della cache lo facevamo a OGNI ricerca — anche
# 8-10 volte per una singola generazione di scheda. Con la cache l'oggetto viene
# creato una volta sola e riusato; ingestion.py usa gli stessi factory, quindi
# inserimenti e ricerche condividono la STESSA istanza (nessuna incoerenza).
# ATTENZIONE: chi cancella una collection (reset_session qui sotto, o il
# re-index forzato del SRD in ingestion.py) DEVE svuotare la cache con
# .cache_clear(), altrimenti resterebbe cachato un oggetto che punta a una
# collection che non esiste più.
@lru_cache(maxsize=1)
def get_base_vectorstore() -> Chroma:
    """
    Ritorna il vectorstore della collection di base (SRD).
    Condiviso da tutte le sessioni. Cachato: una sola istanza per processo.
    """
    return Chroma(
        collection_name=BASE_COLLECTION,
        embedding_function=get_embeddings(),
        persist_directory=_persist_dir(),
    )


@lru_cache(maxsize=32)
def get_session_vectorstore(session_id: str) -> Chroma:
    """
    Ritorna il vectorstore dedicato a una sessione utente.
    Cachato per session_id: una sola istanza per sessione.

    Args:
        session_id: Identificatore univoco della sessione.
    """
    return Chroma(
        collection_name=f"session_{session_id}",
        embedding_function=get_embeddings(),
        persist_directory=_persist_dir(),
    )


def _count(vs: Chroma) -> int:
    """Numero di documenti indicizzati in un vectorstore (0 se vuoto/errore)."""
    try:
        return vs._collection.count()
    except Exception:
        return 0


def search(session_id: str, query: str, k: int | None = None) -> list[Document]:
    """
    Cerca i chunk più pertinenti alla query nei manuali disponibili.

    Strategia: interroga prima i manuali dell'utente (sessione), poi il SRD
    di base, e unisce i risultati eliminando i duplicati. I documenti della
    sessione hanno priorità (compaiono per primi).

    Args:
        session_id: Sessione da cui leggere i manuali dell'utente.
        query: Testo della ricerca.
        k: Numero massimo di chunk da restituire (default da config).

    Returns:
        Lista di Document ordinata per rilevanza, con priorità ai manuali utente.
    """
    k = k or settings.retrieval_k

    results: list[Document] = []
    seen: set[str] = set()

    def _add_from(vs: Chroma, source_label: str) -> None:
        """Aggiunge i risultati di un vectorstore evitando i duplicati."""
        if _count(vs) == 0:
            return
        for doc in vs.similarity_search(query, k=k):
            fingerprint = doc.page_content[:120]
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            # Etichettiamo la provenienza, utile per mostrare le fonti.
            doc.metadata.setdefault("source_layer", source_label)
            results.append(doc)

    # 1) Prima i manuali caricati dall'utente (priorità).
    _add_from(get_session_vectorstore(session_id), "utente")
    # 2) Poi il SRD di base.
    _add_from(get_base_vectorstore(), "srd")

    # Limita al numero richiesto (i primi sono i più rilevanti/prioritari).
    return results[:k]


def has_any_manual(session_id: str) -> bool:
    """
    True se è disponibile almeno un manuale (di sessione o SRD di base).
    Serve al frontend per avvisare l'utente quando non c'è alcuna fonte.
    """
    if _count(get_session_vectorstore(session_id)) > 0:
        return True
    return _count(get_base_vectorstore()) > 0


def reset_session(session_id: str) -> None:
    """
    Cancella tutti i manuali indicizzati di una sessione (non tocca il SRD).
    """
    vs = get_session_vectorstore(session_id)
    try:
        vs.delete_collection()
        print(f"[VECTORSTORE] Sessione {session_id[:8]} azzerata.")
    except Exception as e:
        print(f"[VECTORSTORE] Impossibile azzerare la sessione: {e}")
    finally:
        # Svuota la cache dei factory: l'istanza cachata punta alla collection
        # appena cancellata; al prossimo uso ne verrà creata una fresca.
        get_session_vectorstore.cache_clear()

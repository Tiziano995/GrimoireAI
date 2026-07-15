# =============================================================================
# RAG/EMBEDDINGS.PY — Modello di embeddings per la ricerca semantica
# =============================================================================
# Cosa sono gli embeddings?
# - Trasformano un testo in un vettore di numeri (es. 1024 dimensioni).
# - Testi con significato simile producono vettori vicini nello spazio.
# - Così possiamo cercare "quali paragrafi del manuale parlano di X?"
#   confrontando i vettori invece delle parole esatte.
#
# Perché BAAI/bge-m3?
# - È multilingua: capisce italiano, inglese, spagnolo, ecc. nello stesso spazio.
#   Quindi una domanda in italiano trova paragrafi in un manuale inglese.
# - Alta qualità su testi lunghi e tecnici (perfetto per i manuali di gioco).
#
# Perché @lru_cache?
# - Il modello pesa centinaia di MB e va caricato in memoria/GPU UNA volta sola.
#   lru_cache garantisce che venga creato al primo uso e poi riutilizzato.
# =============================================================================

from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings

from rag.config import settings


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    """
    Ritorna il modello di embeddings configurato, caricato una sola volta.

    Returns:
        Istanza HuggingFaceEmbeddings pronta per indicizzare e cercare.
    """
    print(
        f"[EMBEDDINGS] Caricamento {settings.embedding_model} "
        f"su {settings.embedding_device}... (può richiedere qualche secondo)"
    )
    embeddings = HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        model_kwargs={"device": settings.embedding_device},
        # normalize_embeddings=True migliora la qualità della similarità coseno,
        # raccomandato per i modelli della famiglia BGE.
        encode_kwargs={"normalize_embeddings": True},
    )
    print("[EMBEDDINGS] Modello pronto.")
    return embeddings

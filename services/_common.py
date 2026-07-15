# =============================================================================
# SERVICES/_COMMON.PY — Helper condivisi dai generatori
# =============================================================================
# Prima di questo modulo, ogni generatore (scheda, NPC, mostro, campagna)
# ripeteva gli stessi blocchi di codice: raccolta del contesto RAG, istruzione
# sulle unità di misura, normalizzazione della sottoclasse, regola di lingua.
# Copiare il codice funziona finché non va CORRETTO: una modifica andava
# replicata a mano in 4 file, con il rischio di dimenticarne uno (è successo:
# la conversione metrica mancava nelle campagne). Qui vive la versione unica.
#
# Il nome inizia con "_" per convenzione: è un modulo interno del pacchetto
# services, non un servizio da chiamare direttamente dal frontend.
# =============================================================================

from rag.vectorstore import search

# I valori-segnaposto che il frontend può passare come "sottoclasse" quando
# l'utente non ne ha scelta una vera. Vanno trattati come "nessuna sottoclasse".
_SUBCLASS_PLACEHOLDERS = (
    "Nessuna", "Nessuna / Non ancora disponibile", "Altro (personalizzato)"
)


def normalize_subclass(subclass: str) -> str:
    """
    Normalizza la sottoclasse: i segnaposto del frontend diventano stringa vuota.
    Così i prompt non contengono frasi tipo "Sottoclasse: Nessuna".
    """
    if subclass and subclass not in _SUBCLASS_PLACEHOLDERS:
        return subclass
    return ""


def gather_context(session_id: str | None, queries: list[str], k: int = 2,
                   limit: int = 5) -> str:
    """
    Raccoglie dai manuali (RAG) il contesto per un prompt di generazione.

    Esegue una ricerca per ogni query e unisce i chunk trovati, eliminando i
    duplicati (query diverse spesso recuperano lo stesso paragrafo).

    Args:
        session_id: Sessione da cui leggere i manuali (None → nessun contesto).
        queries: Le ricerche da eseguire sui manuali.
        k: Chunk per singola query.
        limit: Tetto TOTALE di chunk nel contesto. Basso di proposito: con i
            modelli locali serve lasciare budget di token per il JSON di output
            (contesto troppo grande → output troncato/vuoto).

    Returns:
        I chunk uniti in un unico testo, separati da riga vuota.
    """
    if not session_id:
        return ""
    seen, chunks = set(), []
    for q in queries:
        for doc in search(session_id, q, k=k):
            # Impronta sui primi 80 caratteri: sufficiente a riconoscere lo
            # stesso chunk recuperato da query diverse.
            fp = doc.page_content[:80]
            if fp not in seen:
                seen.add(fp)
                chunks.append(doc.page_content)
    return "\n\n".join(chunks[:limit])


def unit_block(unit_system: str) -> str:
    """
    Blocco "unità di misura" pronto da inserire nel prompt.
    Per 'metric' è l'istruzione seguita da riga vuota; per 'imperial' è vuoto
    (i manuali D&D usano già le unità imperiali, non serve dire nulla).
    """
    # Import locale per evitare il ciclo units ↔ _common se in futuro units
    # avesse bisogno di questi helper.
    from services.units import unit_instruction
    part = unit_instruction(unit_system)
    return f"{part}\n\n" if part else ""


def language_rule(language: str) -> str:
    """
    La regola di lingua condivisa da tutti i prompt di generazione: i NOMI
    propri di gioco restano in inglese (sono i termini con cui i giocatori li
    trovano nei manuali), il testo descrittivo va nella lingua dell'utente.
    """
    return (
        f"LINGUA: i NOMI propri di gioco (incantesimi, capacità, azioni, "
        f"oggetti — es. 'Fireball', 'Multiattack') restano in inglese: "
        f"'Fireball' NON diventa 'Palla di Fuoco'. Le DESCRIZIONI e il testo "
        f"narrativo sono in {language}."
    )

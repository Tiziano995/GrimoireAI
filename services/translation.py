# =============================================================================
# SERVICES/TRANSLATION.PY — Traduzione di testi dai manuali
# =============================================================================
# Traduce un testo nella lingua scelta, preservando la terminologia tecnica di
# gioco (nomi di incantesimi, capacità, classi restano nella lingua originale).
# =============================================================================

from rag.llm import get_llm


def translate(text: str, target_language: str = "Italiano") -> str:
    """
    Traduce un testo nella lingua di destinazione, mantenendo i termini tecnici.

    Args:
        text: Testo da tradurre.
        target_language: Lingua di destinazione.

    Returns:
        Il testo tradotto.
    """
    print(f"[TRANSLATION] → {target_language} ({len(text)} caratteri)")

    prompt = (
        f"Traduci il seguente testo in {target_language}. "
        f"Mantieni nella lingua ORIGINALE i nomi propri tecnici di gioco "
        f"(nomi di incantesimi, capacità, classi, oggetti: es. 'Fireball', "
        f"'Sneak Attack'). Traduci tutto il resto in modo naturale e scorrevole. "
        f"Restituisci SOLO la traduzione, senza commenti.\n\n"
        f"TESTO:\n{text}"
    )

    response = get_llm().invoke(prompt)
    return response.content if hasattr(response, "content") else str(response)

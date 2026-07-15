# =============================================================================
# SERVICES/SPELL_ADVISOR.PY — Consulente di incantesimi (RAG)
# =============================================================================
# Risponde a domande sugli incantesimi consultando i manuali (sessione + SRD).
# A differenza della chat generica, è specializzato: il prompt è orientato a
# spiegare effetti, scelte tattiche e regole di lancio.
# =============================================================================

from rag.llm import get_llm
from rag.vectorstore import search


def explain_spells(session_id: str, question: str, language: str = "Italiano") -> dict:
    """
    Risponde a una domanda sugli incantesimi basandosi sui manuali.

    Returns:
        {"answer": str, "context": list[Document]}
    """
    print(f"[SPELL_ADVISOR] {question[:70]}")

    docs = search(session_id, question, k=5)
    context = "\n\n".join(d.page_content for d in docs)

    prompt = (
        f"Sei un esperto di incantesimi per giochi di ruolo da tavolo. "
        f"Rispondi alla domanda usando ESCLUSIVAMENTE le informazioni nel "
        f"contesto seguente, estratto dai manuali. Se l'informazione non c'è, "
        f"dillo invece di inventare. Spiega in modo chiaro effetti, livelli e "
        f"uso tattico.\n\n"
        f"Rispondi in {language}.\n\n"
        f"CONTESTO DAI MANUALI:\n{context}\n\n"
        f"DOMANDA: {question}"
    )

    response = get_llm().invoke(prompt)
    answer = response.content if hasattr(response, "content") else str(response)
    return {"answer": answer, "context": docs}

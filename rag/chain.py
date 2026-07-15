# =============================================================================
# RAG/CHAIN.PY — Catena conversazionale per la chat (LCEL + memoria sessione)
# =============================================================================
# Gestisce la pagina "Chat": l'utente fa domande sulle regole e il sistema
# risponde basandosi sui manuali (sessione + SRD di base).
#
# Due problemi risolti insieme:
#   - CONTESTO STORICO: "E lui?" → riformulato in "Chi è il villain?" usando
#     la cronologia, così la ricerca trova i documenti giusti.
#   - FONTI: la risposta usa SOLO i manuali disponibili, e cita i chunk usati.
#
# Implementazione in LCEL puro (LangChain 1.x): catene composte con `|`.
# La memoria è in RAM, separata per session_id, cancellabile in qualsiasi momento.
# =============================================================================

from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from langchain_core.runnables.history import RunnableWithMessageHistory

from rag.llm import get_llm
from rag.vectorstore import search

# Memoria delle conversazioni: session_id → cronologia messaggi.
_histories: dict[str, ChatMessageHistory] = {}


def _get_history(session_id: str) -> BaseChatMessageHistory:
    """Ritorna (o crea) la cronologia chat per una sessione."""
    if session_id not in _histories:
        _histories[session_id] = ChatMessageHistory()
    return _histories[session_id]


# =============================================================================
# PROMPT 1 — Riformula la domanda usando la cronologia
# =============================================================================
_CONTEXTUALIZE_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "Sei un assistente per giochi di ruolo. Data la cronologia della chat e "
     "l'ultima domanda dell'utente, riformula la domanda in una versione "
     "autonoma, comprensibile senza la cronologia. NON rispondere: riformula "
     "soltanto. Se la domanda è già autonoma, restituiscila invariata."),
    MessagesPlaceholder("chat_history"),
    ("human", "{input}"),
])


# =============================================================================
# PROMPT 2 — Risponde basandosi sui manuali
# =============================================================================
def _build_qa_prompt(language: str) -> ChatPromptTemplate:
    """Costruisce il prompt di risposta con la lingua già interpolata."""
    return ChatPromptTemplate.from_messages([
        ("system",
         "Sei GrimoireAI, un assistente esperto di giochi di ruolo da tavolo. "
         "Rispondi usando ESCLUSIVAMENTE le informazioni nel contesto seguente, "
         "estratto dai manuali disponibili. "
         "Se l'informazione non è nel contesto, dillo esplicitamente invece di "
         "inventare. "
         f"Rispondi SEMPRE in {language}, anche se il contesto è in un'altra "
         "lingua: traduci tu le informazioni rilevanti.\n\n"
         "Contesto dai manuali:\n{context}"),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ])


def _format_docs(docs) -> str:
    """Concatena i chunk recuperati in un unico blocco di testo."""
    return "\n\n".join(d.page_content for d in docs)


# =============================================================================
# COSTRUZIONE DELLA CATENA
# =============================================================================
def _build_chain(session_id: str, language: str) -> RunnableWithMessageHistory:
    """Assembla la catena RAG conversazionale per una sessione."""
    llm = get_llm()
    contextualize_chain = _CONTEXTUALIZE_PROMPT | llm | StrOutputParser()

    def get_question(input_dict: dict) -> str:
        """Riformula la domanda se c'è cronologia, altrimenti la lascia com'è."""
        if input_dict.get("chat_history"):
            return contextualize_chain.invoke(input_dict)
        return input_dict["input"]

    def retrieve_step(input_dict: dict):
        """Cerca nei manuali (sessione + SRD) con la domanda riformulata."""
        question = get_question(input_dict)
        return search(session_id, question)

    rag_chain = (
        RunnablePassthrough.assign(retrieved_docs=RunnableLambda(retrieve_step))
        | RunnablePassthrough.assign(context=lambda x: _format_docs(x["retrieved_docs"]))
        | RunnablePassthrough.assign(
            answer=(_build_qa_prompt(language) | llm | StrOutputParser())
        )
    )

    return RunnableWithMessageHistory(
        rag_chain,
        _get_history,
        input_messages_key="input",
        history_messages_key="chat_history",
        output_messages_key="answer",
    )


# =============================================================================
# ENTRY POINT PUBBLICO
# =============================================================================
def ask(session_id: str, question: str, language: str = "Italiano") -> dict:
    """
    Pone una domanda al sistema RAG e restituisce risposta + fonti.

    Returns:
        {"answer": str, "context": list[Document]}
    """
    print(f"[CHAIN] Domanda (sessione {session_id[:8]}): {question[:80]}")
    chain = _build_chain(session_id, language)
    result = chain.invoke(
        {"input": question},
        config={"configurable": {"session_id": session_id}},
    )
    answer = result.get("answer", "")
    context = result.get("retrieved_docs", [])
    print(f"[CHAIN] Risposta: {len(answer)} caratteri | Fonti: {len(context)} chunk")
    return {"answer": answer, "context": context}


def clear_history(session_id: str) -> None:
    """Cancella la cronologia chat in memoria per una sessione."""
    if session_id in _histories:
        del _histories[session_id]
        print(f"[CHAIN] Cronologia sessione {session_id[:8]} cancellata.")

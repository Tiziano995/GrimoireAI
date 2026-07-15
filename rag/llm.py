# =============================================================================
# RAG/LLM.PY — Creazione del client del modello linguistico
# =============================================================================
# GrimoireAI può parlare con due "cervelli":
#   1. LM Studio (locale): un modello come qwen3-9b che gira sul tuo PC.
#      Espone un'API compatibile con quella di OpenAI, quindi possiamo usare
#      lo stesso client ChatOpenAI puntandolo a localhost.
#   2. OpenAI (cloud): i modelli ufficiali di OpenAI (richiede chiave API).
#
# Perché @lru_cache?
# - Creare il client è leggero, ma vogliamo riusare la stessa istanza in tutta
#   l'app invece di ricrearla ad ogni chiamata. lru_cache la memorizza.
#
# NOTA su qwen3: questi modelli hanno una modalità "thinking" (ragionamento).
# Tramite l'API di LM Studio il ragionamento è gestito dal server; noi riceviamo
# la risposta finale. Se in futuro servisse disattivarlo, si fa lato LM Studio.
# =============================================================================

from functools import lru_cache

from langchain_openai import ChatOpenAI

from rag.config import settings


@lru_cache(maxsize=1)
def get_llm() -> ChatOpenAI:
    """
    Ritorna il client LLM configurato in base al backend scelto nel .env.

    Returns:
        Istanza ChatOpenAI pronta all'uso (LangChain).
    """
    if settings.llm_backend == "lmstudio":
        # -------------------------------------------------------------------
        # LM STUDIO — modello locale via API OpenAI-compatibile
        # -------------------------------------------------------------------
        # api_key è obbligatoria dal client ma LM Studio la ignora: usiamo un
        # valore segnaposto. base_url punta al server locale di LM Studio.
        # -------------------------------------------------------------------
        print(f"[LLM] Connessione a LM Studio ({settings.lm_studio_base_url})")
        return ChatOpenAI(
            base_url=settings.lm_studio_base_url,
            api_key="lm-studio",  # segnaposto, LM Studio non la verifica
            model=settings.llm_model,
            temperature=settings.llm_temperature,
        )

    # -----------------------------------------------------------------------
    # OPENAI — modello cloud ufficiale
    # -----------------------------------------------------------------------
    if not settings.openai_api_key:
        raise ValueError(
            "LLM_BACKEND=openai ma OPENAI_API_KEY è vuota nel file .env."
        )
    print(f"[LLM] Connessione a OpenAI (modello {settings.llm_model})")
    return ChatOpenAI(
        base_url="https://api.openai.com/v1",
        api_key=settings.openai_api_key,
        model=settings.llm_model,
        temperature=settings.llm_temperature,
    )


def llm_text(response) -> str:
    """
    Estrae il TESTO dalla risposta dell'LLM.

    LangChain restituisce un oggetto messaggio (AIMessage) con il testo in
    `.content`; in alcuni percorsi può arrivare una stringa semplice. Questo
    helper uniforma i due casi — prima era copiato in tre servizi diversi.
    """
    return response.content if hasattr(response, "content") else str(response)

# =============================================================================
# FRONTEND/PAGES/4_CHAT.PY — Chat libera con i manuali
# =============================================================================
# L'utente fa domande sulle regole; l'AI risponde basandosi sui manuali
# disponibili (sessione + SRD), mantenendo la cronologia della conversazione.
# =============================================================================

import _bootstrap  # noqa

import streamlit as st

from frontend.common import setup_page, run_service, render_sources
from frontend.i18n import t
from rag.chain import ask, clear_history

lang, session_id = setup_page("Chat — GrimoireAI", "💬")

st.session_state.setdefault("chat_messages", [])

st.title(t("chat_title", lang))
st.markdown(t("chat_desc", lang))

# Pulsante nuova chat
if st.button(t("new_chat", lang), type="secondary"):
    clear_history(session_id)
    st.session_state["chat_messages"] = []
    st.rerun()

# Mostra la cronologia
for msg in st.session_state["chat_messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        render_sources(msg.get("sources"), lang)

# Input dell'utente
prompt = st.chat_input(t("chat_placeholder", lang))
if prompt:
    st.session_state["chat_messages"].append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        result = run_service(lang, ask, session_id, prompt, lang)
        if result:
            answer = result["answer"]
            st.markdown(answer)

            # Prepara le fonti come dict: la cronologia deve essere
            # serializzabile e stabile anche dopo il rerun.
            sources = [
                {
                    "manual": d.metadata.get("manual", "?"),
                    "page": d.metadata.get("page", "?"),
                    "text": d.page_content[:250] + "...",
                }
                for d in result.get("context", [])
            ]
            render_sources(sources, lang)

            st.session_state["chat_messages"].append({
                "role": "assistant", "content": answer, "sources": sources,
            })

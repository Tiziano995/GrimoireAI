# =============================================================================
# FRONTEND/PAGES/4_CHAT.PY — Chat libera con i manuali
# =============================================================================
# L'utente fa domande sulle regole; l'AI risponde basandosi sui manuali
# disponibili (sessione + SRD), mantenendo la cronologia della conversazione.
# =============================================================================

import _bootstrap  # noqa

import streamlit as st

from frontend.style import apply_theme
from frontend.common import init_session, render_sidebar
from frontend.i18n import t
from rag.chain import ask, clear_history

st.set_page_config(page_title="Chat — GrimoireAI", page_icon="💬", layout="wide")
apply_theme()

init_session()
lang, system = render_sidebar()
session_id = st.session_state["session_id"]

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
        if msg.get("sources"):
            with st.expander(t("sources", lang)):
                for i, src in enumerate(msg["sources"], 1):
                    st.markdown(f"**{i}** — {src['manual']}, p. {src['page']}")
                    st.text(src["text"])

# Input dell'utente
prompt = st.chat_input(t("chat_placeholder", lang))
if prompt:
    st.session_state["chat_messages"].append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner(t("loading", lang)):
            try:
                result = ask(session_id, prompt, lang)
                answer = result["answer"]
                st.markdown(answer)

                # Prepara le fonti per la cronologia
                sources = [
                    {
                        "manual": d.metadata.get("manual", "?"),
                        "page": d.metadata.get("page", "?"),
                        "text": d.page_content[:250] + "...",
                    }
                    for d in result.get("context", [])
                ]
                if sources:
                    with st.expander(t("sources", lang)):
                        for i, src in enumerate(sources, 1):
                            st.markdown(f"**{i}** — {src['manual']}, p. {src['page']}")
                            st.text(src["text"])

                st.session_state["chat_messages"].append({
                    "role": "assistant", "content": answer, "sources": sources,
                })
            except Exception as e:
                st.error(f"{t('error', lang)}: {e}")

import streamlit as st

from .. import assistant
from ..ui.components import title


def render(db, user):
    title("AI Assistant", "Informational only. It cannot know what anyone is actually feeling.")
    name = assistant.provider()
    share = user["preferences"]["share_ai_context"]
    if not name:
        st.info("No AI API key is configured, so the offline guide is answering.")
    else:
        st.info(f"Your messages are sent to {name}. Detection results are "
                f"{'included' if share else 'not included (change this in Settings)'}. "
                "Images and account details are never sent, so avoid typing personal information.")
    faces = (st.session_state.get("last_result") or {}).get("faces")
    if not faces:
        latest = db.list_detections(user["_id"])
        faces = latest[0]["faces"] if latest else None

    history = st.session_state.setdefault("chat", [])
    picked = st.pills("Suggested questions", assistant.SUGGESTIONS, key=f"suggest_{len(history)}")
    for message in history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                st.caption(message["source"])
    question = st.chat_input("Ask about your results", max_chars=800) or picked
    if question:
        with st.chat_message("user"):
            st.markdown(question)
        with st.spinner("Thinking…"):
            answer, source = assistant.reply(question, faces, history, share)
        history += [{"role": "user", "content": question, "source": source},
                    {"role": "assistant", "content": answer, "source": source}]
        st.rerun()
    if history and st.button("Clear conversation"):
        st.session_state["chat"] = []
        st.rerun()

import streamlit as st

from .. import auth, config, stats
from ..ui.components import kpis, title
from .common import tz_name


def _when(value):
    return f"{value.astimezone(stats.zone(tz_name())):%d %b %Y, %H:%M}" if value else "—"


def profile(db, user):
    title("Profile")
    st.text_input("Email", user["email"], disabled=True)
    kpis([("Account created", _when(user.get("created_at"))), ("Last login", _when(user.get("last_login"))),
          ("Saved scans", len(db.list_detections(user["_id"])))])
    with st.form("profile"):
        name = st.text_input("Full name", user["name"], max_chars=80)
        if st.form_submit_button("Save name", type="primary"):
            try:
                db.update_name(user["_id"], auth.clean_name(name))
            except auth.AuthError as error:
                st.error(str(error))
            else:
                st.rerun()


def settings(db, user):
    title("Settings")
    current = user["preferences"]
    with st.form("settings"):
        new = {
            "voice": st.toggle("Voice response after analysis", current["voice"]),
            "mtcnn_fallback": st.toggle("MTCNN fallback when OpenCV finds no face", current["mtcnn_fallback"]),
            "share_ai_context": st.toggle("Share latest detection results with the external AI service", current["share_ai_context"]),
            "report_period": st.selectbox("Default report period", config.REPORT_PERIODS,
                                          index=config.REPORT_PERIODS.index(current["report_period"])),
        }
        if st.form_submit_button("Save settings", type="primary"):
            db.update_preferences(user["_id"], new)
            st.session_state["saved"] = True
            st.rerun()
    if st.session_state.pop("saved", False):
        st.success("Settings saved.")
    st.subheader("System")
    if config.demo_mode():
        st.warning("Database: in-memory demo mode")
    elif db.healthy():
        st.success("MongoDB connection healthy")
    else:
        st.error("MongoDB is not reachable")
    st.subheader("Account security")
    st.markdown(f"- Passwords are stored as Argon2id hashes\n- {auth.MAX_ATTEMPTS} login attempts per "
                f"15 minutes\n- Sessions expire after {config.SESSION_IDLE_SECONDS // 60} minutes of inactivity\n"
                "- Reloading the browser tab signs you out")

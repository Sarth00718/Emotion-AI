import logging
import time

import streamlit as st

from emotionai import config, detection
from emotionai.ui import theme
from emotionai.views import account, assistant, auth_pages, history, insights, landing, overview, studio
from emotionai.views.common import get_db, logout

st.set_page_config(page_title="EmotionAI", page_icon="◉", layout="wide")
theme.apply()
detection.warm_up()
log = logging.getLogger("emotionai")


def main():
    try:
        db = get_db()
    except Exception:
        log.exception("Database connection failed")
        st.error("The database is unavailable. Check MONGODB_URI in your .env file, then reload.")
        st.stop()

    user = None
    if st.session_state.get("user_id"):
        if time.time() - st.session_state.get("last_seen", 0) > config.SESSION_IDLE_SECONDS:
            logout("Your session expired. Please sign in again.")
        else:
            st.session_state["last_seen"] = time.time()
            user = db.public_user(st.session_state["user_id"])
            if not user:
                logout()

    if config.demo_mode():
        st.caption("Demo mode: data is held in memory and is lost when the app stops.")

    if not user:
        view = st.session_state.get("route", "landing")
        page = st.navigation(
            [st.Page(lambda: auth_pages.render(db) if view != "landing" else landing.render(),
                     title="EmotionAI", url_path="home", default=True)], position="hidden")
        page.run()
        return

    specs = [
        ("overview", "Overview", ":material/dashboard:", overview.render),
        ("studio", "Emotion Studio", ":material/center_focus_strong:", studio.render),
        ("history", "Detection History", ":material/history:", history.render),
        ("analytics", "Analytics", ":material/monitoring:", insights.analytics),
        ("assistant", "AI Assistant", ":material/forum:", assistant.render),
        ("achievements", "Achievements", ":material/emoji_events:", insights.achievements_page),
        ("reports", "Reports", ":material/description:", insights.reports_page),
        ("profile", "Profile", ":material/person:", account.profile),
        ("settings", "Settings", ":material/settings:", account.settings),
    ]
    pages = {}
    for key, title, icon, render in specs:
        pages[key] = st.Page(lambda render=render: render(db, user), title=title, icon=icon,
                             url_path=key, default=key == "overview")
    st.session_state["pages"] = pages
    current = st.navigation(list(pages.values()))
    with st.sidebar:
        if st.button("Logout", icon=":material/logout:", width="stretch"):
            logout()
            st.rerun()
    current.run()


main()

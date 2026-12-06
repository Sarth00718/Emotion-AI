import logging

import streamlit as st

from .. import auth
from ..ui.components import html
from .common import goto, sign_in

log = logging.getLogger("emotionai")


def render(db):
    registering = st.session_state.get("route") == "register"
    _, middle, _ = st.columns([1, 1.4, 1])
    with middle:
        st.button("← Back to home", on_click=goto, args=("landing",), type="tertiary")
        html('<div class="ea-logo">Emotion<b>AI</b></div>')
        st.subheader("Create your account" if registering else "Welcome back")
        if notice := st.session_state.pop("notice", ""):
            st.info(notice)
        (_register if registering else _login)(db)


def _attempt(action):
    try:
        with st.spinner("Please wait…"):
            user_id = action()
    except auth.AuthError as error:
        st.error(str(error))
    except Exception:
        log.exception("Authentication failed unexpectedly")
        st.error("Something went wrong. Please try again.")
    else:
        sign_in(user_id)
        st.rerun()


def _login(db):
    with st.form("login"):
        email = st.text_input("Email", max_chars=254)
        password = st.text_input("Password", type="password", max_chars=128)
        sent = st.form_submit_button("Log in", type="primary", width="stretch")
    if sent:
        _attempt(lambda: auth.login(db, email, password))
    st.button("New here? Create an account", on_click=goto, args=("register",), type="tertiary")


def _register(db):
    # No st.form here, so the strength indicator updates when the field is committed.
    name = st.text_input("Full name", max_chars=80)
    email = st.text_input("Email", max_chars=254)
    password = st.text_input("Password", type="password", max_chars=128,
                             help="At least 8 characters with a letter and a number.")
    if password:
        score, label = auth.password_strength(password)
        st.progress(score / 4, text=f"Password strength: {label}")
    confirm = st.text_input("Confirm password", type="password", max_chars=128)
    if st.button("Create account", type="primary", width="stretch"):
        def action():
            auth.register(db, name, email, password, confirm)
            return auth.login(db, email, password)
        _attempt(action)
    st.button("Already registered? Sign in", on_click=goto, args=("login",), type="tertiary")

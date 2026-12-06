import time
from datetime import datetime

import streamlit as st

from .. import db as database
from .. import stats


@st.cache_resource(show_spinner=False)
def get_db():
    return database.connect()


def tz_name() -> str:
    try:
        return st.context.timezone or "UTC"
    except Exception:
        return "UTC"


def today():
    return datetime.now(stats.zone(tz_name())).date()


def sign_in(user_id: str):
    st.session_state.clear()  # nothing carries over between accounts
    st.session_state.update(user_id=user_id, last_seen=time.time())


def logout(message: str = ""):
    st.session_state.clear()
    if message:
        st.session_state.update(route="login", notice=message)


def goto(route: str):
    st.session_state["route"] = route


def period_picker(key: str, default: str = "Weekly"):
    """Returns inclusive (start, end) local dates, or None while a range is incomplete."""
    from .. import config
    period = st.segmented_control("Period", config.REPORT_PERIODS, default=default, key=f"{key}_period") or default
    custom = None
    if period == "Custom":
        chosen = st.date_input("Date range", (today(), today()), key=f"{key}_range")
        if len(chosen) != 2:
            st.info("Choose both a start and an end date.")
            return None
        custom = tuple(chosen)
    return stats.period_dates(period, today(), custom)

from datetime import timedelta

import pandas as pd
import streamlit as st

from .. import achievements, stats
from ..ui import charts
from ..ui.components import empty, kpis, title
from .common import today, tz_name


def render(db, user):
    initials = "".join(p[0] for p in user["name"].split()[:2]).upper()
    title(f"Hello, {user['name'].split()[0].replace('[', '').replace('*', '')}",
          f"{today():%A, %d %B %Y} · Signed in as {initials}")
    sessions = db.list_detections(user["_id"])
    frame = stats.faces_frame(sessions, tz_name())
    info = stats.summary(frame)
    kpis([("Total scans", info["sessions"]), ("Happy faces", info["happy"]), ("Sad faces", info["sad"]),
          ("Most frequent", (info["top"] or "—").title()),
          ("Average confidence", "—" if info["confidence"] is None else f"{info['confidence']:.0%}")])

    pages = st.session_state["pages"]
    for column, (label, key) in zip(st.columns(3), [("Analyze an image", "studio"), ("View analytics", "analytics"),
                                                    ("Create a report", "reports")]):
        if column.button(label, width="stretch", type="primary" if key == "studio" else "secondary"):
            st.switch_page(pages[key])

    unlocked = len(db.unlocked(user["_id"]))
    st.progress(unlocked / len(achievements.ACHIEVEMENTS),
                text=f"Achievements: {unlocked} of {len(achievements.ACHIEVEMENTS)} unlocked")

    if frame.empty:
        empty("No analyses yet. Open Emotion Studio to run your first one.")
        return
    days = [today() - timedelta(days=i) for i in range(6, -1, -1)]
    per_day = frame.drop_duplicates("session_id")["date"].value_counts()
    weekly = pd.DataFrame({"date": pd.to_datetime(days), "sessions": [int(per_day.get(d, 0)) for d in days]})
    left, right = st.columns(2)
    with left:
        charts.distribution(frame, "ov_dist")
    with right:
        charts.activity(weekly, "ov_week", "Last 7 days")
    charts.trend(stats.trend(frame), "ov_trend")

    st.subheader("Recent activity")
    recent = frame.head(8)[["time", "source", "face_id", "expression", "confidence"]].copy()
    recent["confidence"] = recent["confidence"].map("{:.0%}".format)
    st.dataframe(recent, hide_index=True, width="stretch")

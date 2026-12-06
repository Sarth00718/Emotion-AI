"""Analytics, achievements and reports."""
from html import escape

import streamlit as st

from .. import achievements, reports, stats
from ..ui import charts
from ..ui.components import empty, html, kpis, title
from .common import period_picker, tz_name


def _frame_for(db, user, start, end):
    low, high = stats.utc_bounds(start, end, tz_name())
    return stats.faces_frame(db.list_detections(user["_id"], low, high), tz_name())


def analytics(db, user):
    title("Analytics", "Sessions count scans; faces count each person detected in a scan.")
    chosen = period_picker("an")
    if not chosen:
        return
    frame = _frame_for(db, user, *chosen)
    if frame.empty:
        empty("No analyses in this period.")
        return
    info = stats.summary(frame)
    kpis([("Sessions", info["sessions"]), ("Faces", info["faces"]), ("Most frequent", info["top"].title()),
          ("Average confidence", f"{info['confidence']:.0%}")])
    left, right = st.columns(2)
    with left:
        charts.distribution(frame, "an_dist")
        charts.confidence(frame, "an_conf")
    with right:
        charts.frequency(frame, "an_freq")
        charts.timeline(frame, "an_time")
    weekly = st.segmented_control("Trend grouping", ["Daily", "Weekly"], default="Daily") == "Weekly"
    charts.trend(stats.trend(frame, weekly), "an_trend", f"{'Weekly' if weekly else 'Daily'} trend")


def achievements_page(db, user):
    title("Achievements", "Milestones earned from your saved scans.")
    achievements.evaluate(db, user["_id"], tz_name())
    values = achievements.metrics(db.list_detections(user["_id"]), tz_name())
    unlocked = db.unlocked(user["_id"])
    cards = []
    for key, icon, name, description, metric, target in achievements.ACHIEVEMENTS:
        done = key in unlocked
        progress = target if done else min(values[metric], target)
        status = (f"Unlocked {unlocked[key].astimezone(stats.zone(tz_name())):%d %b %Y}" if done
                  else f"🔒 {progress} / {target}")
        cards.append(f'<div class="ea-card {"" if done else "ea-locked"}"><div class="ea-value">{icon}</div>'
                     f'<h4>{escape(name)}</h4><div class="ea-muted">{escape(description)}<br>{status}</div>'
                     f'<div class="ea-bar"><i style="width:{progress / target:.0%}"></i></div></div>')
    st.progress(len(unlocked) / len(achievements.ACHIEVEMENTS), text=f"{len(unlocked)} of 8 unlocked")
    html('<div class="ea-grid">' + "".join(cards) + "</div>")


def reports_page(db, user):
    title("Reports", "Export your own results as CSV or PDF.")
    chosen = period_picker("rp", user["preferences"]["report_period"])
    if not chosen:
        return
    start, end = chosen
    frame = _frame_for(db, user, start, end)
    if frame.empty:
        empty("No analyses in this period, so there is nothing to export.")
        return
    info = stats.summary(frame)
    kpis([("Sessions", info["sessions"]), ("Faces", info["faces"]), ("Most frequent", info["top"].title()),
          ("Average confidence", f"{info['confidence']:.0%}")])
    charts.frequency(frame, "rp_freq")
    left, right = st.columns(2)
    stem = f"emotionai_{start:%Y%m%d}_{end:%Y%m%d}"
    left.download_button("Download CSV", reports.to_csv(frame), f"{stem}.csv", "text/csv", width="stretch")
    right.download_button("Download PDF", reports.to_pdf(frame, user["name"], start, end, tz_name()),
                          f"{stem}.pdf", "application/pdf", type="primary", width="stretch")

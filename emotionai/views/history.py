import streamlit as st

from .. import config, stats
from ..ui.components import empty, title
from .common import tz_name

PAGE_SIZE = 10


def render(db, user):
    title("Detection History", "Your saved scans, newest first.")
    a, b, c = st.columns(3)
    dates = a.date_input("Date range (optional)", value=[])
    expressions = b.multiselect("Expression", config.EMOTIONS, format_func=str.title)
    source = c.selectbox("Detection type", ["All", "upload", "webcam"], format_func=str.title)
    search = st.text_input("Search", placeholder="Date, expression, source… e.g. happy or 05 Dec", max_chars=60).strip().lower()

    start = end = None
    if len(dates) == 2:
        start, end = stats.utc_bounds(dates[0], dates[1], tz_name())
    sessions = db.list_detections(user["_id"], start, end, None if source == "All" else source)
    tz = stats.zone(tz_name())

    def label(s):
        found = ", ".join(sorted({f["dominant"] for f in s["faces"]}))
        return f"{s['created_at'].astimezone(tz):%d %b %Y, %H:%M} · {s['source']} · {s['face_count']} face(s) · {found}"

    if expressions:
        sessions = [s for s in sessions if any(f["dominant"] in expressions for f in s["faces"])]
    if search:
        sessions = [s for s in sessions if search in label(s).lower()]

    if not sessions:
        empty("No records match.")
    else:
        pages = (len(sessions) - 1) // PAGE_SIZE + 1
        page = st.number_input("Page", 1, pages, 1) if pages > 1 else 1
        st.caption(f"{len(sessions)} session(s)")
        for s in sessions[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]:
            with st.expander(label(s)):
                rows = [{"Face": f["face_id"], "Dominant": f["dominant"], "Confidence": f"{f['confidence']:.1%}",
                         **{e.title(): f"{f['scores'][e]:.0%}" for e in config.EMOTIONS}} for f in s["faces"]]
                st.dataframe(rows, hide_index=True, width="stretch")
                st.caption(f"Detector: {s.get('detector', '—')}")
                if st.button("Delete this record", key=f"del_{s['_id']}"):
                    db.delete_detection(user["_id"], s["_id"])
                    st.rerun()

    st.divider()
    with st.expander("Clear all history"):
        st.write("This permanently deletes all your scans. Unlocked achievements are kept.")
        sure = st.checkbox("I understand this cannot be undone")
        if st.button("Delete all my history", disabled=not sure):
            db.clear_history(user["_id"])
            st.session_state.pop("last_result", None)
            st.rerun()

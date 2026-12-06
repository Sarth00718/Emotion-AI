"""Pure calculations over detection documents. 'Session' = one saved scan; a scan may hold several faces."""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd

COLUMNS = ["session_id", "time", "date", "source", "detector", "face_id", "expression", "confidence"]


def zone(name) -> ZoneInfo:
    try:
        return ZoneInfo(name or "UTC")
    except Exception:
        return ZoneInfo("UTC")


def faces_frame(sessions: list, tz_name: str = "UTC") -> pd.DataFrame:
    tz = zone(tz_name)
    rows = []
    for s in sessions:
        local = s["created_at"].astimezone(tz)
        for f in s["faces"]:
            rows.append([str(s["_id"]), local.replace(tzinfo=None), local.date(), s["source"],
                         s.get("detector", ""), f["face_id"], f["dominant"], f["confidence"]])
    return pd.DataFrame(rows, columns=COLUMNS)


def summary(frame: pd.DataFrame) -> dict:
    if frame.empty:
        return {"sessions": 0, "faces": 0, "happy": 0, "sad": 0, "top": None, "confidence": None}
    counts = frame["expression"].value_counts()
    return {
        "sessions": int(frame["session_id"].nunique()), "faces": len(frame),
        "happy": int(counts.get("happy", 0)), "sad": int(counts.get("sad", 0)),
        "top": counts.index[0], "confidence": float(frame["confidence"].mean()),
    }


def period_dates(period: str, today: date, custom=None):
    """Inclusive (start, end) local dates."""
    if period == "Daily":
        return today, today
    if period == "Weekly":
        return today - timedelta(days=6), today
    if period == "Monthly":
        return today - timedelta(days=29), today
    start, end = custom
    return (start, end) if start <= end else (end, start)


def utc_bounds(start: date, end: date, tz_name: str = "UTC"):
    """[start 00:00, end+1 00:00) in local time, converted to UTC."""
    tz = zone(tz_name)
    low = datetime.combine(start, time.min, tz)
    high = datetime.combine(end + timedelta(days=1), time.min, tz)
    return low.astimezone(timezone.utc), high.astimezone(timezone.utc)


def trend(frame: pd.DataFrame, weekly: bool = False) -> pd.DataFrame:
    """Face counts per expression per day (or per week starting Monday)."""
    if frame.empty:
        return pd.DataFrame(columns=["bucket", "expression", "faces"])
    days = pd.to_datetime(frame["date"])
    bucket = days - pd.to_timedelta(days.dt.weekday, unit="D") if weekly else days
    return frame.assign(bucket=bucket).groupby(["bucket", "expression"]).size().reset_index(name="faces")

"""Eight milestones. Unlocks are permanent; a unique index prevents duplicates."""
from . import stats

ACHIEVEMENTS = [
    ("first_scan", "🎯", "First Scan", "Complete your first saved analysis.", "sessions", 1),
    ("ten_scans", "🔟", "Getting Started", "Complete 10 saved analyses.", "sessions", 10),
    ("fifty_scans", "🚀", "Power Analyst", "Complete 50 saved analyses.", "sessions", 50),
    ("hundred_faces", "👥", "Hundred Faces", "Analyze 100 faces in total.", "faces", 100),
    ("group_shot", "📸", "Group Shot", "Analyze 3 or more faces in one image.", "max_faces", 3),
    ("explorer", "🌈", "Full Spectrum", "Record all seven expression categories.", "categories", 7),
    ("both_inputs", "🔀", "Both Lenses", "Use both webcam and upload.", "sources", 2),
    ("streak", "📅", "Seven Days", "Analyze on 7 different days.", "days", 7),
]


def metrics(sessions: list, tz_name: str = "UTC") -> dict:
    tz = stats.zone(tz_name)
    faces = [f for s in sessions for f in s["faces"]]
    return {
        "sessions": len(sessions),
        "faces": len(faces),
        "max_faces": max((len(s["faces"]) for s in sessions), default=0),
        "categories": len({f["dominant"] for f in faces}),
        "sources": len({s["source"] for s in sessions}),
        "days": len({s["created_at"].astimezone(tz).date() for s in sessions}),
    }


def evaluate(db, user_id, tz_name: str = "UTC") -> list:
    """Unlock anything newly earned and return the new titles."""
    values = metrics(db.list_detections(user_id), tz_name)
    return [title for key, _, title, _, metric, target in ACHIEVEMENTS
            if values[metric] >= target and db.unlock(user_id, key)]

import os
from dotenv import load_dotenv

load_dotenv()

EMOTIONS = ["angry", "disgust", "fear", "happy", "sad", "surprise", "neutral"]
EMOTION_COLORS = {
    "angry": "#F87171", "disgust": "#A3E635", "fear": "#C084FC", "happy": "#FBBF24",
    "sad": "#60A5FA", "surprise": "#22D3EE", "neutral": "#94A3B8",
}
REPORT_PERIODS = ["Daily", "Weekly", "Monthly", "Custom"]
DEFAULT_PREFERENCES = {
    "voice": False,
    "mtcnn_fallback": True,
    "share_ai_context": False,
    "report_period": "Weekly",
}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 20_000_000
SESSION_IDLE_SECONDS = 30 * 60


def env(name: str, default: str = "") -> str:
    return os.getenv(name, "").strip() or default


def demo_mode() -> bool:
    return env("EMOTIONAI_DEMO") == "1"

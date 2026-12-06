"""pyttsx3 speech rendered to WAV so it plays in the user's browser."""
import os
import subprocess
import sys
import tempfile

_SCRIPT = "import sys,pyttsx3\ne=pyttsx3.init()\ne.save_to_file(sys.argv[1], sys.argv[2])\ne.runAndWait()\n"


def summary_text(faces: list) -> str:
    parts = [f"Face {f['face_id']} shows a {f['dominant']} expression" for f in faces]
    return f"{len(faces)} face{'s' if len(faces) != 1 else ''} analyzed. " + ". ".join(parts) + "."


def synthesize(text: str):
    """Returns WAV bytes, or None if no speech engine is available."""
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "speech.wav")
        try:
            subprocess.run([sys.executable, "-c", _SCRIPT, text, path], check=True, timeout=20, capture_output=True)
            with open(path, "rb") as handle:
                data = handle.read()
        except (OSError, subprocess.SubprocessError):
            return None
    return data if len(data) > 44 else None

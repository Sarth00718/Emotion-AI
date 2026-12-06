"""Informational assistant. External requests never contain images, names, emails or account IDs."""
import re

import requests

from . import config

SYSTEM_PROMPT = (
    "You are EmotionAI's informational guide to facial expression analysis results. The seven categories are "
    "angry, disgust, fear, happy, sad, surprise and neutral. Scores are model estimates about visible facial "
    "appearance. Never claim to know what a person actually feels or intends, never diagnose, and keep answers short."
)
SUGGESTIONS = [
    "What expressions were detected?", "Explain my latest analysis.", "What does neutral expression mean?",
    "Compare the detected expressions.", "Explain my confidence scores.",
]
CAVEAT = "This describes visible expression only, not how anyone actually feels."
_PROVIDERS = [("GEMINI_API_KEY", "Gemini"), ("OPENAI_API_KEY", "OpenAI"), ("GROQ_API_KEY", "Groq")]
_MEANINGS = {
    "angry": "features such as lowered brows or tightened lips",
    "disgust": "features such as a wrinkled nose or raised upper lip",
    "fear": "features such as widened eyes and a tense mouth",
    "happy": "features such as raised mouth corners",
    "sad": "features such as lowered mouth corners",
    "surprise": "features such as raised brows and an open mouth",
    "neutral": "a relaxed face where no other category scores strongly",
}


def _configured_providers():
    return [name for variable, name in _PROVIDERS if config.env(variable)]


def provider():
    configured = _configured_providers()
    return configured[0] if configured else None


def redact(text: str) -> str:
    """Best effort: strips email addresses and long digit sequences (not names)."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[email removed]", str(text))
    return re.sub(r"\+?\d[\d\s().-]{7,}\d", "[number removed]", text)


def build_context(faces) -> str:
    if not faces:
        return "No analysis is available."
    return "Latest analysis:\n" + "\n".join(
        f"Face {f['face_id']}: dominant {f['dominant']}; " + ", ".join(f"{e} {f['scores'][e]:.0%}" for e in config.EMOTIONS)
        for f in faces)


def offline_reply(question: str, faces) -> str:
    q = question.lower()
    asked = [e for e in config.EMOTIONS if e in q]
    if asked and ("mean" in q or "what is" in q):
        e = asked[0]
        return f"**{e.title()}** is the label the model gives to {_MEANINGS[e]}. {CAVEAT}"
    if not faces:
        return "There is no analysis in this session yet. Run one in Emotion Studio, or ask what a category means."
    if "confidence" in q or "score" in q:
        lines = [f"- Face {f['face_id']}: {f['dominant']} scored {f['confidence']:.0%}" for f in faces]
        return ("A score is how strongly the model favoured a category for that face. It is not a measure of "
                "accuracy or of feeling intensity.\n\n" + "\n".join(lines))
    if "compare" in q:
        if len(faces) == 1:
            ranked = sorted(faces[0]["scores"].items(), key=lambda kv: -kv[1])[:3]
            return "One face was detected. Its top categories: " + ", ".join(f"{e} {v:.0%}" for e, v in ranked) + f". {CAVEAT}"
        return "\n".join(f"- Face {f['face_id']}: {f['dominant']} ({f['confidence']:.0%})" for f in faces) + f"\n\n{CAVEAT}"
    if any(w in q for w in ("detected", "latest", "explain", "analysis", "expression")):
        lines = [f"- Face {f['face_id']}: **{f['dominant']}** ({f['confidence']:.0%})" for f in faces]
        return f"{len(faces)} face(s) in your latest analysis:\n" + "\n".join(lines) + f"\n\n{CAVEAT}"
    return "I am the offline guide. Ask about your latest analysis, confidence scores, or what a category means."


def _external(name: str, system: str, messages: list) -> str:
    if name == "Gemini":
        model = config.env("AI_MODEL", "gemini-3.5-flash-lite")
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": config.env("GEMINI_API_KEY")}, timeout=30,
            json={"systemInstruction": {"parts": [{"text": system}]},
                  "contents": [{"role": "model" if m["role"] == "assistant" else "user",
                                "parts": [{"text": m["content"]}]} for m in messages]})
        response.raise_for_status()
        return response.json()["candidates"][0]["content"]["parts"][0]["text"]
    url, key, default = {
        "OpenAI": ("https://api.openai.com/v1/chat/completions", "OPENAI_API_KEY", "gpt-4o-mini"),
        "Groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY", "openai/gpt-oss-20b"),
    }[name]
    response = requests.post(url, headers={"Authorization": f"Bearer {config.env(key)}"}, timeout=30,
                             json={"model": config.env("AI_MODEL", default),
                                   "messages": [{"role": "system", "content": system}] + messages})
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


def reply(question: str, faces, history: list, share_context: bool):
    """Returns (answer, source). Detection data leaves the app only when share_context is True."""
    providers = _configured_providers()
    if not providers:
        return offline_reply(question, faces), "Offline guide"
    for name in providers:
        system = SYSTEM_PROMPT
        messages = []
        if share_context:
            system += "\n\n" + build_context(faces)
            # Offline answers may quote results, so only provider turns are replayed.
            messages = [{"role": m["role"], "content": redact(m["content"])}
                        for m in history[-6:] if m.get("source") == name]
        messages.append({"role": "user", "content": redact(question)})
        try:
            # Drop markdown images so a reply can never make the browser call out to a third party.
            return re.sub(r"!\[[^\]]*\](\([^)]*\)|\[[^\]]*\])", "", _external(name, system, messages)), name
        except Exception:
            continue
    # Never surface provider errors: they can include request details.
    return offline_reply(question, faces), "Offline guide (AI service unavailable)"

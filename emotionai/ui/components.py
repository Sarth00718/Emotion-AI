from html import escape

import streamlit as st

from .. import config

_EMOTION_ICONS = {
    "angry": "😠", "disgust": "😒", "fear": "😨", "happy": "😄",
    "sad": "😢", "surprise": "😮", "neutral": "😐",
}


def html(markup: str):
    st.markdown(markup, unsafe_allow_html=True)


def title(text: str, subtitle: str = ""):
    st.title(text)
    if subtitle:
        st.caption(subtitle)


def cards(items):
    """items: (heading, body) pairs. All text is escaped."""
    html('<div class="ea-grid">' + "".join(
        f'<div class="ea-card"><h4>{escape(h)}</h4><div class="ea-muted">{escape(b)}</div></div>'
        for h, b in items) + "</div>")


def kpis(items):
    html('<div class="ea-grid ea-kpis">' + "".join(
        f'<div class="ea-card"><div class="ea-muted">{escape(label)}</div><div class="ea-value">{escape(str(value))}</div></div>'
        for label, value in items) + "</div>")


def empty(message: str):
    html(f'<div class="ea-card"><div class="ea-muted">{escape(message)}</div></div>')


def badge(emotion: str) -> str:
    """Return an HTML pill badge for an emotion."""
    color = config.EMOTION_COLORS.get(emotion, "#00D4FF")
    icon = _EMOTION_ICONS.get(emotion, "◉")
    return (f'<span style="display:inline-block;padding:2px 10px;border-radius:999px;'
            f'background:{color}22;border:1px solid {color};color:{color};'
            f'font-size:0.82rem;font-weight:600;">{icon} {escape(emotion.title())}</span>')

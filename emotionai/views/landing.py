import streamlit as st

from ..ui.components import cards, html
from .common import goto

# Original abstract illustration of a face-analysis frame.
VISUAL = """<svg class="ea-visual" viewBox="0 0 420 340" role="img" aria-label="Illustration of facial analysis">
<g fill="none" stroke="#00D4FF" stroke-width="2.5">
<path d="M90 70V40h40M290 40h40v30M330 270v30h-40M130 300H90v-30"/>
<ellipse cx="210" cy="170" rx="82" ry="108" stroke-opacity=".55"/>
<path d="M170 140q14-10 28 0M222 140q14-10 28 0M210 152v38l-10 8M178 224q32 22 64 0" stroke="#8B5CF6"/></g>
<g fill="#00D4FF"><circle cx="184" cy="146" r="3"/><circle cx="236" cy="146" r="3"/><circle cx="200" cy="198" r="3"/>
<circle cx="178" cy="224" r="3"/><circle cx="242" cy="224" r="3"/><circle cx="210" cy="62" r="3"/><circle cx="210" cy="278" r="3"/></g>
<rect class="ea-scan" x="100" y="70" width="220" height="2" fill="#00D4FF" opacity=".7"/>
<g class="ea-float" font-family="Inter,sans-serif" font-size="12" fill="#E8ECF6">
<rect x="6" y="92" width="94" height="34" rx="10" fill="#101629" stroke="#8B5CF6" stroke-opacity=".6"/><text x="24" y="113">7 categories</text>
<rect x="318" y="190" width="98" height="34" rx="10" fill="#101629" stroke="#00D4FF" stroke-opacity=".6"/><text x="338" y="211">Multi-face</text></g></svg>"""


def render():
    left, sign, start = st.columns([6, 1.2, 1.4], vertical_alignment="center")
    with left:
        html('<div class="ea-nav"><span class="ea-logo">Emotion<b>AI</b></span><a href="#home" target="_self">Home</a>'
             '<a href="#features" target="_self">Features</a><a href="#how" target="_self">How It Works</a>'
             '<a href="#tech" target="_self">Technology</a><a href="#about" target="_self">About</a></div>')
    sign.button("Sign In", key="nav_in", on_click=goto, args=("login",), width="stretch")
    start.button("Get Started", key="nav_up", type="primary", on_click=goto, args=("register",), width="stretch")

    html('<div id="home"></div>')
    copy, art = st.columns([1.15, 1])
    with copy:
        html('<div class="ea-hero">Understand Expressions.<br><span>Explore Emotional Patterns.</span></div>'
             '<p class="ea-muted" style="font-size:1.1rem">Experience intelligent facial expression analysis powered by computer vision and AI.</p>')
        a, b = st.columns(2)
        a.button("Start Analyzing", type="primary", on_click=goto, args=("register",), width="stretch")
        html_link = '<a href="#features" target="_self" class="ea-chip" style="color:#E8ECF6;text-decoration:none;padding:10px 22px">Explore Features</a>'
        with b:
            html(html_link)
    with art:
        html(VISUAL)

    cards([("AI-powered analysis", "Facial expression classification with computer vision."),
           ("Seven categories", "Angry, disgust, fear, happy, sad, surprise and neutral."),
           ("Multi-face detection", "Each detected face is scored independently."),
           ("Private cloud history", "Results are scoped to your account.")])

    html('<div class="ea-h2" id="features">Features</div>')
    cards([("Webcam and image analysis", "Capture a snapshot or upload a JPEG or PNG."),
           ("Multi-face detection", "A numbered box and score card for every face."),
           ("AI emotion assistant", "Ask about your latest results."),
           ("Interactive analytics", "Distribution, trends and confidence charts."),
           ("Personal history", "Filter, inspect and delete your records."),
           ("Voice feedback", "Optional spoken summary of a result."),
           ("Reports and exports", "Download CSV or PDF for any period."),
           ("Secure authentication", "Argon2id password hashing and login rate limiting.")])

    html('<div class="ea-h2" id="how">How It Works</div>')
    cards([("Step 1", "Capture or upload an image."), ("Step 2", "AI detects faces."),
           ("Step 3", "Seven expression categories are scored."), ("Step 4", "Explore results and analytics.")])

    html('<div class="ea-h2" id="tech">Technology</div>' + "".join(
        f'<span class="ea-chip">{n}</span>' for n in
        ["Python", "Streamlit", "OpenCV", "FER", "TensorFlow", "MTCNN", "Plotly", "MongoDB Atlas", "Argon2id"]))

    html('<div class="ea-h2" id="about">Privacy and security</div>')
    cards([("Images are not stored", "Only numeric results and face positions are saved."),
           ("Your data stays yours", "Every query is filtered by your account."),
           ("Careful AI sharing", "Detection results are sent to an external AI service only if you enable it. Images never are."),
           ("Honest limits", "Results describe visible expressions, not what someone actually feels.")])

    html('<div class="ea-h2">Ready to explore expressions?</div>')
    st.button("Create your account", type="primary", on_click=goto, args=("register",))
    st.divider()
    st.caption("EmotionAI · Facial expression analysis for information and learning. Not a medical or psychological tool.")

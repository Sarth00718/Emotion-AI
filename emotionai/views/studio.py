import logging
import secrets

import streamlit as st

from .. import achievements, config, detection, voice
from ..ui import charts
from ..ui.components import badge, html, title
from .common import tz_name

log = logging.getLogger("emotionai")


def _studio_header():
    col_title, col_status = st.columns([4, 1])
    with col_title:
        title("Emotion Studio", "Images are processed in memory and never saved. Only the results are stored.")
    with col_status:
        ready = detection.is_ready()
        color = "#10B981" if ready else "#F59E0B"
        label = "Model ready" if ready else "Warming up…"
        html(f'<div style="text-align:right;padding-top:14px;"><span style="display:inline-block;padding:4px 12px;'
             f'border-radius:999px;background:{color}22;border:1px solid {color};color:{color};'
             f'font-size:0.8rem;font-weight:600;">● {label}</span></div>')


def render(db, user):
    _studio_header()
    mode = st.segmented_control("Input", ["Upload image", "Webcam"], default="Upload image") or "Upload image"
    if mode == "Webcam":
        source, file = "webcam", st.camera_input("Capture a snapshot")
    else:
        source, file = "upload", st.file_uploader("JPEG or PNG, up to 5 MB", type=["jpg", "jpeg", "png"])

    context_tag = st.text_input("Context tag (optional)", placeholder="e.g. Before meeting, Morning check-in")
    if not file:
        st.info("Add an image to begin. Make sure you have permission from anyone in it.")
        return

    data = file.getvalue()
    digest = detection.image_digest(data)
    try:
        image = detection.load_image(data)
    except detection.ImageError as error:
        st.error(str(error))
        return

    preview = st.empty()
    result = st.session_state.get("last_result")
    if not result or result["digest"] != digest:
        result = None
        preview.image(image, channels="BGR", caption="Preview", width="stretch")

    if st.button("Analyze", type="primary"):
        try:
            with st.spinner("Detecting faces and scoring expressions…"):
                faces, detector = detection.analyze(image, user["preferences"]["mtcnn_fallback"])
        except Exception:
            log.exception("Analysis failed")
            st.error("The analysis could not be completed. Please try another image.")
            return
        key = f"{st.session_state.setdefault('visit_id', secrets.token_hex(8))}:{digest}"
        saved = False
        try:
            saved = db.save_detection(user["_id"], source, detector, faces, key)
            if saved:
                for name in achievements.evaluate(db, user["_id"], tz_name()):
                    st.toast(f"Achievement unlocked: {name}", icon="🏆")
        except Exception:
            log.exception("Saving the result failed")
            st.warning("The result is shown below but could not be saved.")
        else:
            if faces and not saved:
                st.info("This image was already analyzed in this session, so it was not saved again.")
        result = {"digest": digest, "faces": faces, "detector": detector, "audio": None, "context": context_tag.strip()}
        if faces and user["preferences"]["voice"]:
            result["audio"] = voice.synthesize(voice.summary_text(faces)) or b""
        st.session_state["last_result"] = result

    if not result:
        return
    faces = result["faces"]
    if faces:
        preview.empty()
    if not faces:
        st.warning("No face was detected. Try a clearer, front-facing, well-lit image.")
        return
    st.image(detection.annotate(image, faces), width="stretch",
             caption=f"{len(faces)} face(s) · detector: {result['detector']}"
             + (f" · tag: {result['context']}" if result.get("context") else ""))
    if result["audio"]:
        st.audio(result["audio"], format="audio/wav", autoplay=False)
    elif result["audio"] == b"":
        st.caption("Voice feedback is unavailable: no speech engine was found on the server.")
    chart_type = st.segmented_control("Chart view", ["Bar", "Radar"], default="Bar") or "Bar"
    for start in range(0, len(faces), 2):
        for column, face in zip(st.columns(2), faces[start:start + 2]):
            with column.container(border=True):
                c_thumb, c_meta = st.columns([1, 2])
                c_thumb.image(detection.crop_face(image, face["box"]), width="stretch")
                with c_meta:
                    html(f"<strong>Face {face['face_id']}</strong> &nbsp; {badge(face['dominant'])}")
                    st.metric("Confidence", f"{face['confidence']:.1%}")
                if chart_type == "Radar":
                    charts.radar(face, f"face_radar_{face['face_id']}")
                else:
                    charts.scores(face, f"face_{face['face_id']}")
    summary_md = "\n".join(
        [f"# EmotionAI Session Summary",
         f"- Detector: {result['detector']}",
         f"- Context: {result.get('context') or 'None'}",
         ""] + [f"- Face {f['face_id']}: {f['dominant'].title()} ({f['confidence']:.1%})" for f in faces]
    )
    st.download_button("Download summary (.md)", summary_md, file_name="emotionai-summary.md", mime="text/markdown")
    st.caption("Scores describe visible expression only, not how a person actually feels.")

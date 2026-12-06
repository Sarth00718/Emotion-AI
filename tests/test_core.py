import io
from datetime import date, datetime, timedelta, timezone

import cv2
import numpy as np
import pytest
from PIL import Image

from emotionai import achievements, assistant, auth, config, detection, reports, stats

PASSWORD = "Sample-pass-1"


def face(emotion="happy", number=1, confidence=0.9):
    scores = {e: 0.0 for e in config.EMOTIONS}
    scores[emotion] = confidence
    return {"face_id": number, "box": [0, 0, 10, 10], "dominant": emotion, "confidence": confidence, "scores": scores}


def make_user(db, email="a@example.com"):
    return auth.register(db, "Test User", email, PASSWORD, PASSWORD)


def test_register_and_login(db):
    uid = make_user(db)
    assert db.users.find_one()["password_hash"].startswith("$argon2id$")
    assert PASSWORD not in str(db.users.find_one())
    assert "password_hash" not in db.public_user(uid)
    assert auth.login(db, "A@Example.com", PASSWORD) == uid


@pytest.mark.parametrize("name,email,password,confirm", [
    ("A", "a@example.com", PASSWORD, PASSWORD), ("Test", "bad", PASSWORD, PASSWORD),
    ("Test", "a@example.com", "short1", "short1"), ("Test", "a@example.com", "nodigitshere", "nodigitshere"),
    ("Test", "a@example.com", PASSWORD, "other-pass-1")])
def test_registration_validation(db, name, email, password, confirm):
    with pytest.raises(auth.AuthError):
        auth.register(db, name, email, password, confirm)


def test_duplicate_email_and_rate_limit(db):
    make_user(db)
    with pytest.raises(auth.AuthError):
        make_user(db)
    for _ in range(auth.MAX_ATTEMPTS):
        with pytest.raises(auth.AuthError, match="Incorrect"):
            auth.login(db, "a@example.com", "wrong-pass-1")
    with pytest.raises(auth.AuthError, match="Too many"):
        auth.login(db, "a@example.com", PASSWORD)


def test_user_isolation_and_duplicates(db):
    a, b = make_user(db), make_user(db, "b@example.com")
    assert db.save_detection(a, "upload", "opencv", [face()], "k1")
    assert not db.save_detection(a, "upload", "opencv", [face()], "k1")
    assert db.save_detection(b, "upload", "opencv", [face()], "k1")
    record = db.list_detections(a)[0]
    assert len(db.list_detections(a)) == 1
    assert not db.delete_detection(b, record["_id"])
    db.clear_history(b)
    assert len(db.list_detections(a)) == 1
    assert db.delete_detection(a, record["_id"])


def test_empty_result_not_saved(db):
    assert not db.save_detection(make_user(db), "upload", "opencv", [], "k")


def test_counts_filters_and_timezone(db):
    uid = make_user(db)
    late = datetime(2026, 12, 4, 20, 0, tzinfo=timezone.utc)  # 05 Dec 01:30 in India
    db.save_detection(uid, "upload", "opencv", [face(), face("sad", 2, 0.5)], "k1", at=late)
    db.save_detection(uid, "webcam", "mtcnn", [face()], "k2", at=late - timedelta(days=10))
    info = stats.summary(stats.faces_frame(db.list_detections(uid), "Asia/Kolkata"))
    assert (info["sessions"], info["faces"], info["happy"], info["sad"], info["top"]) == (2, 3, 2, 1, "happy")
    assert info["confidence"] == pytest.approx((0.9 + 0.5 + 0.9) / 3)
    low, high = stats.utc_bounds(date(2026, 12, 5), date(2026, 12, 5), "Asia/Kolkata")
    assert len(db.list_detections(uid, low, high)) == 1
    assert len(db.list_detections(uid, source="webcam")) == 1
    assert stats.period_dates("Weekly", date(2026, 12, 5))[0] == date(2026, 11, 29)


def test_achievements_not_duplicated(db):
    uid = make_user(db)
    db.save_detection(uid, "upload", "opencv", [face(number=i) for i in (1, 2, 3)], "k")
    assert achievements.evaluate(db, uid) == ["First Scan", "Group Shot"]
    assert achievements.evaluate(db, uid) == []
    assert len(achievements.ACHIEVEMENTS) == 8
    db.clear_history(uid)
    assert len(db.unlocked(uid)) == 2


def test_exports(db):
    uid = make_user(db)
    db.save_detection(uid, "upload", "opencv", [face()], "k")
    frame = stats.faces_frame(db.list_detections(uid))
    assert b"confidence_percent" in reports.to_csv(frame)
    for data in (frame, frame.iloc[0:0]):
        pdf = reports.to_pdf(data, "<b>Odd & name", date(2026, 12, 1), date(2026, 12, 5), "UTC")
        assert pdf.startswith(b"%PDF")
    assert reports._safe_cell("=1+1") == "'=1+1"


def test_assistant_privacy(monkeypatch):
    for key in ("GEMINI_API_KEY", "OPENAI_API_KEY", "GROQ_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    answer, source = assistant.reply("Explain my latest analysis.", [face()], [], False)
    assert source == "Offline guide" and "happy" in answer
    sent = {}
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(assistant, "_external", lambda n, s, m: sent.update(system=s, messages=m) or "ok")
    old = [{"role": "assistant", "content": "Face 1 happy", "source": "Groq"}]
    assistant.reply("mail me at x@y.com", [face()], old, False)
    assert "Latest analysis" not in sent["system"] and len(sent["messages"]) == 1
    assert "x@y.com" not in sent["messages"][0]["content"]
    assistant.reply("hi", [face()], old, True)
    assert "Latest analysis" in sent["system"] and len(sent["messages"]) == 2

    def boom(*_):
        raise RuntimeError("secret detail")
    monkeypatch.setattr(assistant, "_external", boom)
    answer, source = assistant.reply("hi", None, [], False)
    assert "secret" not in answer and "unavailable" in source


@pytest.mark.parametrize("data", [b"", b"not an image", b"x" * (config.MAX_UPLOAD_BYTES + 1)])
def test_bad_images(data):
    with pytest.raises(detection.ImageError):
        detection.load_image(data)


def test_gif_rejected():
    buffer = io.BytesIO()
    Image.new("RGB", (10, 10)).save(buffer, "GIF")
    with pytest.raises(detection.ImageError):
        detection.load_image(buffer.getvalue())


def _sample():
    skdata = pytest.importorskip("skimage.data")
    return cv2.cvtColor(skdata.astronaut(), cv2.COLOR_RGB2BGR)


def test_real_multi_face_detection():
    image = _sample()
    faces, detector = detection.analyze(np.hstack([image, image]))
    assert detector == "opencv" and [f["face_id"] for f in faces] == [1, 2]
    assert all(set(f["scores"]) == set(config.EMOTIONS) for f in faces)
    assert detection.analyze(np.zeros((300, 300, 3), np.uint8))[0] == []


def test_mtcnn_fallback(monkeypatch):
    image = _sample()
    boxes = detection._mtcnn_boxes(image)  # real MTCNN
    assert len(boxes) == 1
    model = detection._fer_model()
    original = model.detect_emotions
    monkeypatch.setattr(model, "detect_emotions",
                        lambda img, face_rectangles=None: [] if face_rectangles is None
                        else original(img, face_rectangles=face_rectangles))
    faces, detector = detection.analyze(image, True)
    assert detector == "mtcnn" and len(faces) == 1
    assert detection.analyze(image, False)[0] == []

"""Drives the real Streamlit script against an in-memory database."""
import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("EMOTIONAI_DEMO", "1")
    return AppTest.from_file("../app.py", default_timeout=60).run()


def click(at, label):
    next(b for b in at.button if b.label == label).click().run()


def test_register_then_logout(app):
    assert not app.exception
    click(app, "Get Started")
    for box, value in zip(app.text_input, ["Ui Tester", "ui@example.com", "Sample-pass-1", "Sample-pass-1"]):
        box.input(value)
    click(app, "Create account")
    assert not app.exception
    assert app.session_state["user_id"]
    assert app.title[0].value == "Hello, Ui"
    click(app, "Logout")
    assert "user_id" not in app.session_state

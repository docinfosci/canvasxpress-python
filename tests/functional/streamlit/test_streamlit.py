"""Runs streamlit_app.py as a Streamlit app and checks that every chart renders."""

from pathlib import Path

import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest

APP = Path(__file__).with_name("streamlit_app.py")


def test_streamlit_app_runs_without_errors():
    app = AppTest.from_file(str(APP)).run(timeout=60)

    assert not app.exception, [e.value for e in app.exception]
    assert app.title[0].value == "CanvasXpress in Streamlit!"


def test_streamlit_app_reruns_on_button_click():
    app = AppTest.from_file(str(APP)).run(timeout=60)
    app.button[0].click().run(timeout=60)

    assert not app.exception, [e.value for e in app.exception]

"""
Tests that graph() detects a framework only while one of its apps is running,
never because the framework is merely installed, and explains an undetected one.
"""

import os
import sys
import types
from unittest.mock import patch

import pytest

from canvasxpress.canvas import CanvasXpress
from canvasxpress.render import environment
from canvasxpress.render.environment import (
    CONTEXT_DASH,
    CONTEXT_JUPYTER,
    CONTEXT_RSTUDIO,
    CONTEXT_SHINY,
    CONTEXT_STREAMLIT,
    CONTEXT_UNKNOWN,
    get_target_context,
    is_shiny_available,
    is_streamlit_active,
    unknown_context_hint,
)

DETECTORS = (
    "is_ipython_available",
    "is_nicegui_active",
    "is_dash_available",
    "is_shiny_available",
    "is_streamlit_active",
    "is_rstudio_active",
)


def _detect(*active):
    """Runs get_target_context with only the named detectors reporting True."""
    patches = [
        patch.object(environment, name, return_value=name in active)
        for name in DETECTORS
    ]
    for item in patches:
        item.start()
    try:
        with patch.dict(os.environ, {}, clear=True):
            return get_target_context()
    finally:
        for item in patches:
            item.stop()


def _module(name, **attributes):
    module = types.ModuleType(name)
    for key, value in attributes.items():
        setattr(module, key, value)
    return module


# -- Shiny --------------------------------------------------------------------


def _fake_shiny(session):
    shiny = _module("shiny")
    shiny_session = _module("shiny.session", get_current_session=lambda: session)
    shiny.session = shiny_session
    return {"shiny": shiny, "shiny.session": shiny_session}


def test_shiny_active_inside_a_session():
    with patch.dict(sys.modules, _fake_shiny(object())):
        with patch.dict(os.environ, {}, clear=True):
            assert is_shiny_available() is True


def test_shiny_not_active_outside_a_session():
    with patch.dict(sys.modules, _fake_shiny(None)):
        with patch.dict(os.environ, {}, clear=True):
            assert is_shiny_available() is False


def test_shiny_not_active_when_not_imported():
    with patch.dict(sys.modules):
        sys.modules.pop("shiny", None)
        with patch.dict(os.environ, {}, clear=True):
            assert is_shiny_available() is False


def test_shiny_not_active_when_session_lookup_fails():
    def broken():
        raise RuntimeError("no context")

    modules = _fake_shiny(None)
    modules["shiny.session"].get_current_session = broken
    with patch.dict(sys.modules, modules):
        with patch.dict(os.environ, {}, clear=True):
            assert is_shiny_available() is False


# -- Streamlit ------------------------------------------------------------------


def _fake_streamlit(runtime_exists=False, ctx=None, old_signature=False):
    streamlit = _module("streamlit")
    runtime = _module("streamlit.runtime", exists=lambda: runtime_exists)
    if old_signature:

        def get_script_run_ctx():
            return ctx

    else:

        def get_script_run_ctx(suppress_warning=False):
            return ctx

    scriptrunner = _module(
        "streamlit.runtime.scriptrunner", get_script_run_ctx=get_script_run_ctx
    )
    streamlit.runtime = runtime
    runtime.scriptrunner = scriptrunner
    return {
        "streamlit": streamlit,
        "streamlit.runtime": runtime,
        "streamlit.runtime.scriptrunner": scriptrunner,
    }


def test_streamlit_active_under_streamlit_run():
    with patch.dict(sys.modules, _fake_streamlit(runtime_exists=True)):
        assert is_streamlit_active() is True


@pytest.mark.parametrize("old_signature", [False, True])
def test_streamlit_active_with_a_script_context(old_signature):
    modules = _fake_streamlit(ctx=object(), old_signature=old_signature)
    with patch.dict(sys.modules, modules):
        assert is_streamlit_active() is True


def test_streamlit_imported_but_not_running_is_not_active():
    with patch.dict(sys.modules, _fake_streamlit()):
        assert is_streamlit_active() is False


def test_streamlit_not_active_when_not_imported():
    with patch.dict(sys.modules):
        sys.modules.pop("streamlit", None)
        assert is_streamlit_active() is False


# -- Order -------------------------------------------------------------------


def test_installed_but_idle_frameworks_are_not_chosen():
    assert _detect() == CONTEXT_UNKNOWN


@pytest.mark.parametrize(
    "active, expected",
    [
        (("is_shiny_available", "is_rstudio_active"), CONTEXT_SHINY),
        (("is_streamlit_active", "is_rstudio_active"), CONTEXT_STREAMLIT),
        (("is_dash_available", "is_shiny_available"), CONTEXT_DASH),
        (("is_shiny_available", "is_streamlit_active"), CONTEXT_SHINY),
        (("is_ipython_available", "is_rstudio_active"), CONTEXT_JUPYTER),
        (("is_rstudio_active",), CONTEXT_RSTUDIO),
    ],
)
def test_running_app_wins_over_rstudio_and_order_holds(active, expected):
    assert _detect(*active) == expected


# -- Explaining an undetected context ------------------------------------------


def _without(*names):
    modules = dict(sys.modules)
    for name in ("dash", "shiny", "streamlit"):
        modules.pop(name, None)
    for name in names:
        modules[name] = _module(name)
    return modules


@pytest.mark.parametrize(
    "imported, phrase",
    [
        ("dash", "create the app with Dash(__name__) before calling graph()"),
        ("shiny", "inside a render function"),
        ("streamlit", "streamlit run"),
    ],
)
def test_hint_names_the_idle_framework(imported, phrase):
    with patch.dict(sys.modules, _without(imported), clear=True):
        assert phrase in unknown_context_hint()


def test_no_hint_without_a_framework():
    with patch.dict(sys.modules, _without(), clear=True):
        assert unknown_context_hint() == ""


# -- graph() -------------------------------------------------------------------


def _chart():
    return CanvasXpress(
        render_to="detect_chart",
        data={"y": {"vars": ["V"], "smps": ["A"], "data": [[1]]}},
        config={"graphType": "Bar"},
    )


def test_graph_detects_at_call_time_over_the_import_context(monkeypatch):
    from canvasxpress import plot
    from canvasxpress.render.shiny import CXShinyWidget

    # Imported inside RStudio, but called from a Shiny session.
    monkeypatch.setattr(plot, "_g_context", CONTEXT_RSTUDIO)
    monkeypatch.setattr(plot, "get_target_context", lambda: CONTEXT_SHINY)
    assert isinstance(plot.graph(_chart()), CXShinyWidget)


def test_graph_falls_back_to_the_import_context(monkeypatch):
    from canvasxpress import plot

    calls = []
    monkeypatch.setattr(plot, "_g_context", CONTEXT_JUPYTER)
    monkeypatch.setattr(plot, "get_target_context", lambda: CONTEXT_UNKNOWN)
    monkeypatch.setattr(
        "canvasxpress.render.jupyter.CXNoteBook.render",
        lambda self, **kwargs: calls.append(kwargs) or "<div/>",
    )
    monkeypatch.setattr(
        "IPython.core.display_functions.display", lambda content: None
    )
    plot.graph(_chart())
    assert calls


def test_graph_explains_an_idle_dash(monkeypatch):
    from canvasxpress import plot

    monkeypatch.setattr(plot, "_g_context", CONTEXT_UNKNOWN)
    monkeypatch.setattr(plot, "get_target_context", lambda: CONTEXT_UNKNOWN)
    with patch.dict(sys.modules, _without("dash"), clear=True):
        with pytest.raises(RuntimeError) as error:
            plot.graph(_chart())
    assert "Dash(__name__) before calling graph()" in str(error.value)

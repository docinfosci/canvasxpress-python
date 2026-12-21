"""
Tests for NiceGUI support: the platform gate (`require_nicegui_support`), NiceGUI
detection, `graph()` dispatch, and the `CXNiceGUIElement` renderer.

NiceGUI 4 needs Python 3.11+, but these tests must also run on Python 3.8 in CI,
so the renderer is exercised against a stand-in for NiceGUI's `Element`. A test
with the real NiceGUI runs where it is installed.
"""

import logging
import os
import sys
import types
from unittest.mock import patch

import pytest

from canvasxpress.canvas import CanvasXpress
from canvasxpress.render import environment
from canvasxpress.render.environment import (
    CANVASXPRESS_TARGET_CONTEXT,
    CONTEXT_NICEGUI,
    CONTEXT_STREAMLIT,
    NICEGUI_MIN_PYTHON,
    NICEGUI_MIN_VERSION,
    VALID_CONTEXTS,
    CXUnsupportedPlatformError,
    get_target_context,
    is_nicegui_active,
    require_nicegui_support,
)
from canvasxpress.util.cx_logger import LOGGER_NAME

RENDERER = "canvasxpress.render.nicegui"


def _chart(render_to="nicegui_chart"):
    return CanvasXpress(
        render_to=render_to,
        data={"y": {"vars": ["V"], "smps": ["A", "B"], "data": [[1, 2]]}},
        config={"graphType": "Bar"},
        width=400,
        height=300,
    )


@pytest.fixture
def supported(monkeypatch):
    """A platform the NiceGUI renderer supports."""
    monkeypatch.setattr(
        environment, "sys", types.SimpleNamespace(version_info=(3, 13, 2))
    )
    monkeypatch.setattr(environment, "_nicegui_version", lambda: "4.2.0")


def _platform(monkeypatch, python, nicegui):
    monkeypatch.setattr(environment, "sys", types.SimpleNamespace(version_info=python))
    monkeypatch.setattr(environment, "_nicegui_version", lambda: nicegui)


# -- The platform gate ---------------------------------------------------------


def test_gate_constants():
    assert NICEGUI_MIN_PYTHON == (3, 11)
    assert NICEGUI_MIN_VERSION == (4, 0)


def test_unsupported_platform_error_is_a_runtime_error_not_an_import_error():
    # A generic `except ImportError` must not hide it.
    assert issubclass(CXUnsupportedPlatformError, RuntimeError)
    assert not issubclass(CXUnsupportedPlatformError, ImportError)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("4.2.0", (4, 2, 0)),
        ("4.2.0rc1", (4, 2, 0)),
        ("3.0", (3, 0)),
        ("10.1.dev3", (10, 1)),
        ("4rc1", (4,)),
        ("dev", ()),
    ],
)
def test_version_tuple(text, expected):
    assert environment._version_tuple(text) == expected


def test_gate_passes_on_supported_platform(supported):
    require_nicegui_support()


@pytest.mark.parametrize(
    "python, nicegui, problems",
    [
        ((3, 8, 18), "4.2.0", ["Python 3.8.18 is older than the required 3.11"]),
        ((3, 10, 12), "4.2.0", ["Python 3.10.12 is older than the required 3.11"]),
        ((3, 13, 2), "2.24.0", ["nicegui 2.24.0 is older than the required 4.0"]),
        ((3, 13, 2), None, ["nicegui is not installed"]),
        (
            (3, 8, 18),
            "2.24.0",
            [
                "Python 3.8.18 is older than the required 3.11",
                "nicegui 2.24.0 is older than the required 4.0",
            ],
        ),
    ],
)
def test_gate_raises_and_logs_on_unsupported_platform(
    monkeypatch, caplog, python, nicegui, problems
):
    _platform(monkeypatch, python, nicegui)

    with caplog.at_level(logging.ERROR, logger=LOGGER_NAME):
        with pytest.raises(CXUnsupportedPlatformError) as error:
            require_nicegui_support()

    message = str(error.value)
    assert "requires Python 3.11+ and nicegui>=4.0" in message
    assert 'install "canvasxpress[nicegui]"' in message
    for problem in problems:
        assert problem in message

    # Logged as well, so that it is seen even if a caller swallows the error.
    assert [record.getMessage() for record in caplog.records] == [message]
    assert caplog.records[0].levelno == logging.ERROR


def test_nicegui_version_reports_installed_or_none():
    version = environment._nicegui_version()
    try:
        import nicegui  # noqa: F401
    except Exception:
        installed = False
    else:
        installed = True

    assert (version is not None) == installed


def test_nicegui_version_none_when_not_installed():
    from importlib import metadata

    def missing(name):
        raise metadata.PackageNotFoundError(name)

    with patch.object(metadata, "version", missing):
        assert environment._nicegui_version() is None


# -- Detection -----------------------------------------------------------------


def _fake_nicegui(monkeypatch, stack, script_mode=False):
    nicegui = types.ModuleType("nicegui")
    core = types.ModuleType("nicegui.core")
    core.script_mode = script_mode
    slot = types.ModuleType("nicegui.slot")

    class Slot:
        @staticmethod
        def get_stack():
            return stack

    slot.Slot = Slot
    nicegui.core = core
    nicegui.slot = slot
    monkeypatch.setitem(sys.modules, "nicegui", nicegui)
    monkeypatch.setitem(sys.modules, "nicegui.core", core)
    monkeypatch.setitem(sys.modules, "nicegui.slot", slot)


def test_nicegui_is_a_valid_context():
    assert CONTEXT_NICEGUI == "nicegui"
    assert CONTEXT_NICEGUI in VALID_CONTEXTS


def test_not_active_when_nicegui_not_imported(monkeypatch):
    monkeypatch.delitem(sys.modules, "nicegui", raising=False)
    assert is_nicegui_active() is False


def test_active_while_a_page_is_built(monkeypatch):
    _fake_nicegui(monkeypatch, stack=["slot"])
    assert is_nicegui_active() is True


def test_active_in_a_nicegui_script(monkeypatch):
    _fake_nicegui(monkeypatch, stack=[], script_mode=True)
    assert is_nicegui_active() is True


def test_not_active_outside_a_page(monkeypatch):
    _fake_nicegui(monkeypatch, stack=[])
    assert is_nicegui_active() is False


def test_not_active_when_nicegui_is_unusable(monkeypatch):
    # An incompatible NiceGUI without nicegui.slot is not detected, and does
    # not break detection of other contexts.
    monkeypatch.setitem(sys.modules, "nicegui", types.ModuleType("nicegui"))
    monkeypatch.setitem(sys.modules, "nicegui.slot", None)
    assert is_nicegui_active() is False


def test_target_context_detects_nicegui_before_streamlit(monkeypatch):
    _fake_nicegui(monkeypatch, stack=["slot"])
    with patch.dict(os.environ, {}, clear=True), patch(
        "canvasxpress.render.environment.is_ipython_available", return_value=False
    ), patch(
        "canvasxpress.render.environment.is_streamlit_available", return_value=True
    ):
        assert get_target_context() == CONTEXT_NICEGUI


def test_target_context_from_environment():
    with patch.dict(os.environ, {CANVASXPRESS_TARGET_CONTEXT: "nicegui"}):
        assert get_target_context() == CONTEXT_NICEGUI


# -- graph() -------------------------------------------------------------------


def test_graph_raises_on_unsupported_platform(monkeypatch):
    from canvasxpress import plot

    monkeypatch.delitem(sys.modules, RENDERER, raising=False)
    monkeypatch.setattr(plot, "_g_context", CONTEXT_NICEGUI)
    _platform(monkeypatch, (3, 8, 18), None)

    with pytest.raises(CXUnsupportedPlatformError):
        plot.graph(_chart())

    # A failed import is not cached, so every attempt complains.
    assert RENDERER not in sys.modules
    with pytest.raises(CXUnsupportedPlatformError):
        plot.graph(_chart())


def test_graph_redetects_nicegui_after_import(monkeypatch):
    # The context seen when canvasxpress.plot is imported, before any page is
    # built, is Streamlit where it is installed; graph() looks again.
    from canvasxpress import plot

    monkeypatch.setattr(plot, "_g_context", CONTEXT_STREAMLIT)
    monkeypatch.setattr(plot, "get_target_context", lambda: CONTEXT_NICEGUI)

    fake = types.ModuleType(RENDERER)
    calls = []
    fake.plot = lambda canvas, **kwargs: calls.append((canvas, kwargs)) or "element"
    monkeypatch.setitem(sys.modules, RENDERER, fake)

    chart = _chart()
    assert plot.graph(chart, fill_to_width=True) == "element"
    assert calls == [(chart, {"fill_to_width": True, "fill_to_height": False})]


# -- The renderer, against a stand-in for NiceGUI ---------------------------------


class _FakeElement:
    """Records what CXNiceGUIElement asks of NiceGUI's Element."""

    registrations = []

    def __init_subclass__(cls, component=None, dependencies=(), **kwargs):
        super().__init_subclass__(**kwargs)
        _FakeElement.registrations.append((component, list(dependencies)))

    def __init__(self):
        self._props = {}
        self.styles = []
        self.updates = 0

    def style(self, text):
        self.styles.append(text)
        return self

    def update(self):
        self.updates += 1


@pytest.fixture
def renderer(monkeypatch, supported):
    """canvasxpress.render.nicegui, imported against the stand-in NiceGUI."""
    nicegui = types.ModuleType("nicegui")
    element = types.ModuleType("nicegui.element")
    element.Element = _FakeElement
    nicegui.element = element
    monkeypatch.setitem(sys.modules, "nicegui", nicegui)
    monkeypatch.setitem(sys.modules, "nicegui.element", element)
    monkeypatch.delitem(sys.modules, RENDERER, raising=False)
    _FakeElement.registrations = []

    import importlib

    module = importlib.import_module(RENDERER)
    yield module
    sys.modules.pop(RENDERER, None)


def test_renderer_import_raises_on_unsupported_platform(monkeypatch):
    monkeypatch.delitem(sys.modules, RENDERER, raising=False)
    _platform(monkeypatch, (3, 10, 12), "4.2.0")

    import importlib

    with pytest.raises(CXUnsupportedPlatformError):
        importlib.import_module(RENDERER)
    assert RENDERER not in sys.modules


def test_element_registers_component_and_shared_scripts(renderer):
    [(component, dependencies)] = _FakeElement.registrations
    resources = renderer._RESOURCES
    assert component == resources / "canvasxpress_nicegui.js"
    assert dependencies == [
        resources / "canvasxpress-loader.js",
        resources / "canvasxpress-fill.js",
    ]
    for path in [component, *dependencies]:
        assert path.is_file()


def test_chart_props(renderer):
    props = renderer.chart_props(_chart(), fill_to_width=True)

    assert props["target_id"] == "nicegui_chart"
    placeholder = props["placeholder_id"]
    assert placeholder.startswith("cXplaceholder")
    assert placeholder in props["canvas"]
    assert placeholder in props["js"]
    assert "nicegui_chart" not in props["canvas"]
    assert props["js_url"] == CanvasXpress.js_library_url()
    assert props["css_url"] == CanvasXpress.css_library_url()
    assert props["license_url"] is None
    assert (props["width"], props["height"]) == (400, 300)
    assert props["fill_to_width"] is True
    assert props["fill_to_height"] is False


def test_chart_props_pins_an_anonymous_chart_id(renderer):
    chart = CanvasXpress(data={"y": {"vars": ["V"], "smps": ["A"], "data": [[1]]}})
    props = renderer.chart_props(chart)
    # The placeholder was derived from the target ID captured once.
    assert props["placeholder_id"].startswith("cXplaceholder")
    assert props["target_id"]


def test_chart_props_rejects_non_canvas(renderer):
    with pytest.raises(TypeError):
        renderer.chart_props("not a chart")


def test_element_keeps_configured_size_by_default(renderer):
    chart = _chart()
    element = renderer.CXNiceGUIElement(chart)

    assert element.canvas is chart
    assert element._props["chart"]["target_id"] == "nicegui_chart"
    assert element.styles == []


def test_element_fill_styles(renderer):
    element = renderer.CXNiceGUIElement(
        _chart(), fill_to_width=True, fill_to_height=True
    )
    assert element.styles == ["width: 100%; align-self: stretch", "height: 100%"]
    assert element._props["chart"]["fill_to_width"] is True
    assert element._props["chart"]["fill_to_height"] is True


def test_element_rejects_non_canvas(renderer):
    with pytest.raises(TypeError):
        renderer.CXNiceGUIElement(None)


def test_assigning_canvas_redraws_with_same_fill(renderer):
    element = renderer.CXNiceGUIElement(_chart(), fill_to_width=True)
    other = _chart("other_chart")

    element.canvas = other

    assert element.canvas is other
    assert element._props["chart"]["target_id"] == "other_chart"
    assert element._props["chart"]["fill_to_width"] is True
    assert element.updates == 1


def test_assigning_non_canvas_keeps_chart(renderer):
    chart = _chart()
    element = renderer.CXNiceGUIElement(chart)
    with pytest.raises(TypeError):
        element.canvas = "not a chart"
    assert element.canvas is chart
    assert element.updates == 0


def test_plot(renderer):
    element = renderer.plot(_chart(), fill_to_height=True)
    assert isinstance(element, renderer.CXNiceGUIElement)
    assert element._props["chart"]["fill_to_height"] is True
    assert renderer.plot(None) is None


# -- The real NiceGUI ----------------------------------------------------------


@pytest.mark.skipif(
    sys.version_info < (3, 11), reason="NiceGUI 4 requires Python 3.11+"
)
def test_renderer_registers_with_real_nicegui():
    pytest.importorskip("nicegui")
    from nicegui import dependencies

    from canvasxpress.render.nicegui import CXNiceGUIElement

    assert CXNiceGUIElement.component.tag == "nicegui-canvasxpress_nicegui"
    names = {library.name for library in CXNiceGUIElement.exposed_libraries}
    assert {"canvasxpress-loader", "canvasxpress-fill"} <= names
    assert any(
        library.name == "canvasxpress-loader"
        for library in dependencies.libraries.values()
    )

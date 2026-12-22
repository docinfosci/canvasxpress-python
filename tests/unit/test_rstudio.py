"""Tests for CanvasXpress HTML rendering (RStudio/HTML context)."""

import sys
import types
from unittest.mock import MagicMock, patch

import pytest

from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.rstudio import CXHtml, reticulate_r, show_in_rstudio_viewer

CX_EXAMPLE = CanvasXpress(
    render_to="rstudio-test-1",
    data={
        "y": {
            "data": [[1, 2, 3], [4, 5, 6]],
            "vars": ["A", "B"],
            "smps": ["s1", "s2", "s3"],
        }
    },
    config={"graphType": "Heatmap"},
)


class TestCxHtmlInit:
    """Test CXHtml.__init__ constructor."""

    def test_accepts_single_canvasxpress(self):
        html = CXHtml(CX_EXAMPLE)
        assert html.canvas == CX_EXAMPLE

    def test_accepts_list_of_canvasxpress(self):
        html = CXHtml([CX_EXAMPLE])
        # CXRenderable unwraps single-element lists to the single object
        assert html.canvas == CX_EXAMPLE

    def test_accepts_none(self):
        html = CXHtml(None)
        assert html.canvas is None

    def test_raises_for_non_canvasxpress(self):
        with pytest.raises(TypeError):
            CXHtml("not a chart")

    def test_raises_for_invalid_in_list(self):
        with pytest.raises(TypeError):
            CXHtml([CX_EXAMPLE, "bad"])


class TestCxHtmlRender:
    """Test CXHtml.render() method."""

    def test_render_returns_html_object(self):
        html = CXHtml(CX_EXAMPLE)
        result = html.render()
        # Returns IPython.display.HTML object
        assert hasattr(result, "data") or hasattr(result, "_repr_html_")

    def test_render_html_contains_chart(self):
        html = CXHtml(CX_EXAMPLE)
        result = html.render()
        # The HTML should contain the CanvasXpress chart
        html_data = result.data if hasattr(result, "data") else str(result)
        assert "CanvasXpress" in html_data or "canvasxpress" in html_data.lower()

    def test_render_with_none_canvas(self):
        html = CXHtml(None)
        result = html.render()
        # Should return HTML object even with None canvas
        assert hasattr(result, "data") or hasattr(result, "_repr_html_")

    def test_render_with_multiple_charts(self):
        second = CanvasXpress(
            render_to="rstudio-test-2",
            data={"y": {"data": [[1, 2], [3, 4]]}},
        )
        html = CXHtml([CX_EXAMPLE, second])
        result = html.render()
        assert hasattr(result, "data") or hasattr(result, "_repr_html_")

    def test_render_with_columns(self):
        html = CXHtml(CX_EXAMPLE)
        result = html.render(columns=2)
        assert hasattr(result, "data") or hasattr(result, "_repr_html_")

    def test_render_with_debug(self):
        """Test that debug=True returns HTML and debug code."""
        html = CXHtml(CX_EXAMPLE)
        result = html.render(debug=True)
        # Returns HTML object
        assert hasattr(result, "data") or hasattr(result, "_repr_html_")

    def test_render_fragment_failure_raises_runtime_error(self):
        with patch("canvasxpress.render.rstudio.CXHtmlDocument") as mock_document:
            mock_document.return_value.fragment.side_effect = OSError("boom")
            with pytest.raises(RuntimeError, match="Cannot create output cell"):
                CXHtml(CX_EXAMPLE).render()


class TestCxHtmlDisplayCanvasxpressHeader:
    """Test CXHtml.display_canvasxpress_header method."""

    def test_returns_html_string(self):
        html = CXHtml(CX_EXAMPLE)
        result = html.display_canvasxpress_header()
        assert isinstance(result, str)

    def test_header_contains_css(self):
        html = CXHtml(CX_EXAMPLE)
        result = html.display_canvasxpress_header()
        assert "stylesheet" in result.lower() or "css" in result.lower()

    def test_header_contains_js(self):
        html = CXHtml(CX_EXAMPLE)
        result = html.display_canvasxpress_header()
        assert "script" in result.lower() or "js" in result.lower()


class TestCxHtmlDisplayDebugCode:
    """Test CXHtml.display_debug_code method."""

    def test_display_debug_code_returns_prettified_html(self):
        html = CXHtml(CX_EXAMPLE)
        result = html.display_debug_code("<div><p>test</p></div>")
        assert isinstance(result, str)
        # BeautifulSoup prettify adds indentation
        assert "\n" in result or "  " in result

    def test_display_debug_code_handles_script_tags(self):
        html = CXHtml(CX_EXAMPLE)
        result = html.display_debug_code('<script>console.log("hello");</script>')
        assert isinstance(result, str)
        assert "script" in result.lower()


class TestCxHtmlGetChartDisplayCode:
    """Test CXHtml.get_chart_display_code method."""

    def test_single_chart(self):
        html = CXHtml(CX_EXAMPLE)
        code = html.get_chart_display_code(columns=1)
        assert isinstance(code, str)
        assert len(code) > 0

    def test_multiple_columns(self):
        html = CXHtml(CX_EXAMPLE)
        code = html.get_chart_display_code(columns=3)
        assert isinstance(code, str)

    def test_none_canvas_returns_empty_table(self):
        html = CXHtml(None)
        code = html.get_chart_display_code(columns=1)
        assert isinstance(code, str)
        assert "<table>" in code or code == ""


class TestCxHtmlDisplayCharts:
    """Test CXHtml.display_charts method."""

    def test_display_charts_returns_code(self):
        html = CXHtml(CX_EXAMPLE)
        code = "<div>test</div>"
        result = html.display_charts(code, output_file=None)
        assert result == code

    def test_display_charts_with_output_file(self, tmp_path):
        html = CXHtml(CX_EXAMPLE)
        code = "<div>test</div>"
        output_file = tmp_path / "test_output.html"
        result = html.display_charts(code, output_file=str(output_file))
        assert result == code
        assert output_file.exists()
        assert output_file.read_text() == code

    def test_display_charts_with_directory_output(self, tmp_path):
        html = CXHtml(CX_EXAMPLE)
        code = "<div>test</div>"
        result = html.display_charts(code, output_file=str(tmp_path))
        assert result == code
        assert (tmp_path / "anonymous.html").read_text(encoding="utf-8") == code

    def test_render_to_directory_names_page_after_charts(self, tmp_path):
        CXHtml(CX_EXAMPLE).render(output_file=str(tmp_path))
        expected = tmp_path / f"{CX_EXAMPLE.render_to}.html"
        assert [path.name for path in tmp_path.iterdir()] == [expected.name]

    def test_display_charts_write_failure_raises_runtime_error(self, tmp_path):
        html = CXHtml(CX_EXAMPLE)
        output_file = tmp_path / "out" / "chart.html"

        with patch(
            "canvasxpress.render.rstudio.write_html_file",
            side_effect=OSError("disk full"),
        ):
            with pytest.raises(RuntimeError, match="Cannot create output file"):
                html.display_charts("<div>test</div>", output_file=str(output_file))


class TestCxHtmlRenderContent:
    """Test the HTML produced by CXHtml.render()."""

    def test_library_precedes_charts(self):
        result = CXHtml(CX_EXAMPLE).render()
        assert result.data.index(CanvasXpress.js_library_url()) < result.data.index(
            'id="rstudiotest1"'
        )

    def test_charts_keep_order(self):
        second = CanvasXpress(render_to="rstudio_second", data={"y": {"data": [[1]]}})
        result = CXHtml([CX_EXAMPLE, second]).render(columns=2)
        assert result.data.index('id="rstudiotest1"') < result.data.index(
            'id="rstudio_second"'
        )

    def test_output_file_is_standalone_page(self, tmp_path):
        output_file = tmp_path / "chart.html"
        CXHtml(CX_EXAMPLE).render(output_file=str(output_file))
        page = output_file.read_text(encoding="utf-8")
        assert page.startswith("<!DOCTYPE html>")
        assert CanvasXpress.js_library_url() in page
        assert 'id="rstudiotest1"' in page

    def test_get_chart_display_code_excludes_library(self):
        code = CXHtml(CX_EXAMPLE).get_chart_display_code(columns=1)
        assert CanvasXpress.js_library_url() not in code
        assert 'id="rstudiotest1"' in code


class TestCxHtmlFill:
    def test_render_fill(self):
        fixed = CXHtml(CX_EXAMPLE).render().data
        filled = CXHtml(CX_EXAMPLE).render(fill_to_width=True, fill_to_height=True).data
        assert "fillContainer(" not in fixed
        assert '"fillToWidth": true, "fillToHeight": true' in filled

    def test_chart_display_code_fill(self):
        code = CXHtml(CX_EXAMPLE).get_chart_display_code(1, fill_to_height=True)
        assert '"fillToWidth": false, "fillToHeight": true' in code


class TestShowInRStudioViewer:
    def test_raises_without_rpy2(self):
        with patch.dict(sys.modules, {"rpy2": None, "rpy2.robjects": None}):
            with pytest.raises(RuntimeError, match="rpy2"):
                show_in_rstudio_viewer(CX_EXAMPLE)

    def test_opens_page_in_viewer(self):
        fake_robjects = MagicMock()
        fake_rpy2 = types.ModuleType("rpy2")
        fake_rpy2.robjects = fake_robjects

        with patch.dict(
            sys.modules, {"rpy2": fake_rpy2, "rpy2.robjects": fake_robjects}
        ):
            show_in_rstudio_viewer(CX_EXAMPLE, fill_to_width=True, fill_to_height=True)

        page = fake_robjects.globalenv.__setitem__.call_args[0][1]
        assert page.startswith("<!DOCTYPE html>")
        assert "fillContainer" in page
        assert "rstudioapi::viewer" in fake_robjects.r.call_args[0][0]


class R:
    """Stands in for reticulate's `r` object, which calls R from Python."""

    def __init__(self, temp_dir):
        self.temp_dir = temp_dir
        self.parsed = []
        self.shown = []

    def tempfile(self, fileext=""):
        return str(self.temp_dir / f"page{fileext}")

    def parse(self, text):
        self.parsed.append(text)
        return text

    def eval(self, expression):
        assert expression == "rstudioapi::viewer"
        return self.shown.append


class TestShowInRStudioViewerUnderReticulate:
    @pytest.fixture
    def r(self, tmp_path, monkeypatch):
        r = R(tmp_path)
        monkeypatch.setitem(sys.modules, "rpytools", types.ModuleType("rpytools"))
        monkeypatch.setattr(sys.modules["__main__"], "r", r, raising=False)
        return r

    def test_finds_reticulates_r(self, r):
        assert reticulate_r() is r

    def test_not_under_reticulate(self, r, monkeypatch):
        monkeypatch.delitem(sys.modules, "rpytools")
        assert reticulate_r() is None

    def test_ignores_a_script_variable_named_r(self, r, monkeypatch):
        monkeypatch.setattr(sys.modules["__main__"], "r", 5)
        assert reticulate_r() is None

    def test_shows_page_through_reticulate_without_rpy2(self, r, tmp_path):
        with patch.dict(sys.modules, {"rpy2": None, "rpy2.robjects": None}):
            show_in_rstudio_viewer(CX_EXAMPLE, fill_to_width=True)

        page = tmp_path / "page.html"
        assert r.shown == [str(page)]
        assert r.parsed == ["rstudioapi::viewer"]
        html = page.read_text(encoding="utf-8")
        assert html.startswith("<!DOCTYPE html>")
        assert '"fillToWidth": true' in html

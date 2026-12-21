"""
Browser tests of `placeChart()` (canvasxpress-place.js), which creates the charts
of `CXHtmlDocument` in pages that change after they load:

- charts with the same ID in two outputs, as in a notebook, each keep their own;
- a chart whose ID another element already has, as with a Shiny output of the
  same name, is drawn under a unique ID, and released once it is replaced;
- charts swapped in by htmx survive htmx's settle step;
- in every library mode the chart is available as the global `chart_<id>`.

The page is served from a stand-in origin; CanvasXpress and htmx load from their
CDNs, so the tests need network access.
"""

import itertools

import pytest

from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.context import (
    LIBRARY_LOADER,
    LIBRARY_NONE,
    CXHtmlDocument,
    CXLibraryAssets,
)

ORIGIN = "http://cx.test"
HTMX = "https://unpkg.com/htmx.org@2.0.4"

# Per element ID: the drawn charts, whether each canvas has been drawn on, and
# the first value of each chart's data.
STATE = """id => {
  const canvases = Array.from(document.querySelectorAll('canvas'))
    .filter(c => c.id === id || c.id.startsWith(id + '_'))
    .filter(c => !c.id.endsWith('-events'));
  return {
    ids: canvases.map(c => c.id),
    instances: CanvasXpress.instances.map(i => i.target)
      .filter(t => t === id || t.startsWith(id + '_')),
    drawn: canvases.map(c => {
      const pixels = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
      for (let i = 3; i < pixels.length; i += 4) { if (pixels[i]) { return true; } }
      return false;
    }),
    values: canvases.map(c => {
      const chart = CanvasXpress.getObject(c.id);
      return chart && chart.data && chart.data.y ? chart.data.y.data[0][0] : null;
    }),
  };
}"""


def _chart(value: int, render_to: str = "c1") -> CanvasXpress:
    return CanvasXpress(
        render_to=render_to,
        data={"y": {"vars": ["V"], "smps": ["a", "b"], "data": [[value, 5]]}},
        config={"graphType": "Bar"},
        width=300,
        height=200,
    )


def _serve(handler):
    """A route handler that answers with the HTML handler() returns."""

    def fulfill(route, request=None):
        route.fulfill(body=handler(), content_type="text/html")

    return fulfill


def _open(page, body: str, routes=None, head: str = ""):
    html = (
        f"<!DOCTYPE html><html><head>{head}{CXLibraryAssets.current().tags()}"
        f"</head><body>{body}</body></html>"
    )
    page.route(
        f"{ORIGIN}/", lambda route: route.fulfill(body=html, content_type="text/html")
    )
    for path, handler in (routes or {}).items():
        page.route(f"{ORIGIN}{path}", _serve(handler))
    page.goto(f"{ORIGIN}/")
    page.wait_for_function("() => window.CanvasXpress")


def _insert(page, host: str, document: CXHtmlDocument) -> None:
    """Inserts a document's charts into a host element, as a notebook output does."""
    page.evaluate(
        "([host, html, js]) => {"
        " document.getElementById(host).innerHTML = html; (0, eval)(js); }",
        [host, document.layout_html(), document.chart_js()],
    )
    page.wait_for_timeout(300)


def test_same_id_in_two_outputs_keeps_both_charts(page):
    _open(page, '<div id="out1"></div><div id="out2"></div>')

    _insert(page, "out1", CXHtmlDocument(_chart(1)))
    _insert(page, "out2", CXHtmlDocument(_chart(9)))

    state = page.evaluate(STATE, "c1")
    assert state["ids"][0] == "c1"  # The first chart keeps its ID.
    assert state["ids"][1].startswith("c1_")
    assert state["drawn"] == [True, True]
    assert state["values"] == [1, 9]


def test_rerendered_output_keeps_its_id(page):
    _open(page, '<div id="out1"></div>')

    for value in (1, 2, 3):
        _insert(page, "out1", CXHtmlDocument(_chart(value)))

    state = page.evaluate(STATE, "c1")
    assert state["ids"] == ["c1"]
    assert state["instances"] == ["c1"]
    assert state["values"] == [3]


def test_element_with_same_id_does_not_take_the_chart(page):
    # A Shiny output holds its chart in an element with the output's ID.
    _open(page, '<div id="c1"></div>')

    for value in (1, 2, 3):
        _insert(page, "c1", CXHtmlDocument(_chart(value)))

    state = page.evaluate(STATE, "c1")
    assert len(state["ids"]) == 1 and state["ids"][0].startswith("c1_")
    assert state["drawn"] == [True]
    assert state["values"] == [3]
    # The charts that were replaced have been released.
    assert state["instances"] == state["ids"]


@pytest.mark.parametrize("library", [LIBRARY_NONE, LIBRARY_LOADER])
@pytest.mark.parametrize(
    "swap", ["innerHTML", "outerHTML", "innerHTML settle:300ms", "outerHTML swap:100ms"]
)
def test_htmx_swaps_redraw_the_chart(page, swap, library):
    values = itertools.count(1)

    def fragment():
        html = CXHtmlDocument(_chart(next(values)), fill_to_width=True).fragment(
            library
        )
        return f'<div id="host">{html}</div>' if swap.startswith("outerHTML") else html

    _open(
        page,
        f'<button id="go" hx-get="/fragment" hx-target="#host" hx-swap="{swap}">go</button>'
        '<div id="host" style="width: 600px"></div>',
        routes={"/fragment": fragment},
        head=f'<script src="{HTMX}"></script>',
    )

    for expected in (1, 2, 3):
        page.click("#go")
        page.wait_for_function(
            "value => { const c = CanvasXpress.getObject('c1');"
            " return c && c.data && c.data.y && c.data.y.data[0][0] === value; }",
            arg=expected,
            timeout=10000,
        )
        page.wait_for_timeout(400)  # Past htmx's settle step.
        state = page.evaluate(STATE, "c1")
        assert state["ids"] == ["c1"]
        assert state["instances"] == ["c1"]
        assert state["drawn"] == [True], f"swap {expected} left the chart blank"
        # The chart was not shrunk by attributes carried over from the last one.
        assert page.evaluate("document.getElementById('c1').width") >= 590


@pytest.mark.parametrize("library", [LIBRARY_NONE, LIBRARY_LOADER])
def test_chart_is_a_global_variable(page, library):
    _open(page, '<div id="host"></div>')
    page.evaluate(
        "html => { const host = document.getElementById('host');"
        " host.innerHTML = html;"
        " host.querySelectorAll('script').forEach(old => {"
        "  const s = document.createElement('script'); s.text = old.text;"
        "  old.replaceWith(s); }); }",
        CXHtmlDocument(_chart(4)).fragment(library),
    )
    page.wait_for_function("() => window.chart_c1 !== undefined", timeout=10000)
    assert page.evaluate("window.chart_c1 === CanvasXpress.getObject('c1')")

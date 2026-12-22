"""
This module renders CanvasXpress charts in NiceGUI applications.

`CXNiceGUIElement` is a NiceGUI element backed by the Vue component shipped in
`canvasxpress/render/resources/canvasxpress_nicegui.js`, so no separate
JavaScript build or package is required. Charts are drawn in the page's own DOM
and load CanvasXpress with the loader shared by every renderer (see
`canvasxpress.render.context`), so the charts of a page share one copy of the
library and can broadcast to each other.

Every Python release the package supports can use it: the `nicegui` extra
installs the newest NiceGUI the running Python supports, from 2.24 on Python 3.8
to 4.x on Python 3.11+ (see `NICEGUI_EDITIONS`). Importing this module without
NiceGUI, or with a NiceGUI older than 2.24, raises `CXUnsupportedPlatformError`
(see `require_nicegui_support()`).
"""

import hashlib
from pathlib import Path
from typing import Optional

from canvasxpress.render.environment import require_nicegui_support

# Fail loudly before NiceGUI is imported: an unsupported release could fail
# with an unrelated error, or not at all.
require_nicegui_support()

from nicegui.element import Element  # noqa: E402

from canvasxpress.canvas import CanvasXpress  # noqa: E402
from canvasxpress.render.context import CXChartAssets  # noqa: E402

_RESOURCES: Path = Path(__file__).parent / "resources"


def chart_props(
    cx: CanvasXpress,
    fill_to_width: bool = False,
    fill_to_height: bool = False,
) -> dict:
    """
    Provides the `chart` prop of the NiceGUI CanvasXpress component.

    Args:
        cx: The CanvasXpress object to be rendered.
        fill_to_width: Whether the chart follows the width of its container.
        fill_to_height: Whether the chart follows the height of its container.

    Returns:
        A dict with the chart's target ID, the placeholder ID used in the canvas
        element HTML and creation JavaScript, the CanvasXpress library,
        stylesheet and license URLs, the chart's configured width and height,
        and which of them follow the container.

    Raises:
        TypeError: If cx is not a CanvasXpress object.
    """
    if not isinstance(cx, CanvasXpress):
        raise TypeError("cx must be of type CanvasXpress")

    # Captured once because anonymous charts generate a new ID on each access.
    target_id = cx.render_to

    # Rendered with a placeholder ID that the browser replaces with the target
    # ID, or with a unique variant if another chart on the page already uses it.
    # IDs are limited to alphanumerics and "_", so the placeholder is exact.
    placeholder_id = "cXplaceholder" + hashlib.sha1(target_id.encode()).hexdigest()
    chart = CXChartAssets.from_canvas(cx, target_id=placeholder_id)

    return {
        "target_id": target_id,
        "placeholder_id": placeholder_id,
        "canvas": chart.canvas,
        "js": chart.js,
        "js_url": CanvasXpress.js_library_url(),
        "css_url": CanvasXpress.css_library_url(),
        "license_url": chart.license_url,
        "width": chart.width,
        "height": chart.height,
        "fill_to_width": bool(fill_to_width),
        "fill_to_height": bool(fill_to_height),
    }


class CXNiceGUIElement(
    Element,
    component=_RESOURCES / "canvasxpress_nicegui.js",
    dependencies=[
        _RESOURCES / "canvasxpress-loader.js",
        _RESOURCES / "canvasxpress-fill.js",
    ],
):
    """
    A NiceGUI element that draws a CanvasXpress chart.

    Create it inside a NiceGUI page or container, like any other NiceGUI element:

        from nicegui import ui
        from canvasxpress.render.nicegui import CXNiceGUIElement

        @ui.page("/")
        def index():
            CXNiceGUIElement(chart, fill_to_width=True)

    Assign `canvas` to draw a different chart in its place.
    """

    def __init__(
        self,
        cx: CanvasXpress,
        fill_to_width: bool = False,
        fill_to_height: bool = False,
    ):
        """
        Initializes a new CXNiceGUIElement object.

        Args:
            cx: The CanvasXpress object to draw.
            fill_to_width: True to have the chart take the width of the element
                that holds it, such as a NiceGUI card, column or the page, and
                follow it as it changes, rather than keeping its configured
                width. Default is False.
            fill_to_height: True to have the chart take the height of the
                element that holds it and follow it as it changes, rather than
                keeping its configured height. The holding element needs a
                height set by the layout, such as a card with a fixed height;
                one that takes its height from its content leaves the chart at
                its configured height. Default is False.

        Raises:
            TypeError: If cx is not a CanvasXpress object.
        """
        if not isinstance(cx, CanvasXpress):
            raise TypeError("cx must be of type CanvasXpress")

        super().__init__()

        self._fill_to_width: bool = bool(fill_to_width)
        self._fill_to_height: bool = bool(fill_to_height)

        # NiceGUI's layouts align their items to the start, which would size
        # the element to its chart; a filled dimension takes the container's.
        if self._fill_to_width:
            self.style("width: 100%; align-self: stretch")
        if self._fill_to_height:
            self.style("height: 100%")

        self._canvas: CanvasXpress = cx
        self._props["chart"] = chart_props(
            cx, self._fill_to_width, self._fill_to_height
        )

    @property
    def canvas(self) -> CanvasXpress:
        """
        The CanvasXpress object drawn by the element. Assigning another one
        redraws the element with it, keeping the element's fill options.
        """
        return self._canvas

    @canvas.setter
    def canvas(self, value: CanvasXpress) -> None:
        self._props["chart"] = chart_props(
            value, self._fill_to_width, self._fill_to_height
        )
        self._canvas = value
        self.update()


def plot(
    cx: Optional[CanvasXpress],
    fill_to_width: bool = False,
    fill_to_height: bool = False,
) -> Optional[CXNiceGUIElement]:
    """
    Draws a CanvasXpress chart in the NiceGUI page or container being built.
    `canvasxpress.plot.graph()` calls this in a NiceGUI app.

    Args:
        cx: The CanvasXpress object to draw, or None to draw nothing.
        fill_to_width: True to have the chart follow the width of its
            container. See `CXNiceGUIElement`. Default is False.
        fill_to_height: True to have the chart follow the height of its
            container. See `CXNiceGUIElement`. Default is False.

    Returns:
        The new CXNiceGUIElement, or None if cx is None.

    Raises:
        TypeError: If cx is not a CanvasXpress object.
    """
    if cx is None:
        return None

    return CXNiceGUIElement(
        cx, fill_to_width=fill_to_width, fill_to_height=fill_to_height
    )

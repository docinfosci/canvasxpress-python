"""
The minimal NiceGUI app captured by test_platform_nicegui.py: one chart at its
configured size, and one that fills the width of the page.

`graph()` detects the NiceGUI page being built, so no target context is set.

Run with the port in the PORT environment variable.
"""

import os

from nicegui import ui

from canvasxpress.plot import graph
from tests.functional.platform.charts import fill_chart, fixed_chart


@ui.page("/")
def index() -> None:
    ui.label("CanvasXpress in NiceGUI").classes("text-h5")
    graph(fixed_chart())
    graph(fill_chart(), fill_to_width=True)


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        host="127.0.0.1",
        port=int(os.environ["PORT"]),
        title="CanvasXpress platform test",
        reload=False,
        show=False,
        show_welcome_message=False,
    )

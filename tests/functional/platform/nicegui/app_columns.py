"""
The NiceGUI columns app captured by test_platform_nicegui.py: two charts side by
side in a two-column `ui.grid`, each filling the width of its column.

Run with the port in the PORT environment variable.
"""

import os

from nicegui import ui

from canvasxpress.plot import graph
from tests.functional.platform.charts import left_chart, right_chart


@ui.page("/")
def index() -> None:
    ui.label("CanvasXpress in NiceGUI columns").classes("text-h5")
    with ui.grid(columns=2).classes("w-full"):
        with ui.column().classes("min-w-0"):
            graph(left_chart(), fill_to_width=True)
        with ui.column().classes("min-w-0"):
            graph(right_chart(), fill_to_width=True)


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        host="127.0.0.1",
        port=int(os.environ["PORT"]),
        title="CanvasXpress platform test",
        reload=False,
        show=False,
        show_welcome_message=False,
    )

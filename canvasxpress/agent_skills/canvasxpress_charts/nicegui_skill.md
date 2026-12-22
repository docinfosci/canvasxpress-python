# NiceGUI Subskill for CanvasXpress

## Prerequisites

**NiceGUI support works on every Python canvasxpress supports (3.8+), with NiceGUI 2.24 or newer.** Install
canvasxpress with the nicegui extra:

```bash
pip install "canvasxpress[nicegui]"
```

If you use `uv`:
```bash
uv add "canvasxpress[nicegui]"
```

No other package, JavaScript build, or `npm` step is required.

Newer NiceGUI releases drop older Pythons, so the extra installs the newest NiceGUI the running Python supports:

| Python | NiceGUI installed |
|---|---|
| 3.8 | 2.24 (the last line for 3.8) |
| 3.9 | 3.6 |
| 3.10 | 3.19 |
| 3.11+ | 4.x |

The examples here use APIs present in all of them. When a user's project is on an older Python, check NiceGUI
features newer than their edition before suggesting them (`canvasxpress.render.environment.nicegui_edition()` gives
the edition for the running Python).

Without NiceGUI, or with a NiceGUI older than 2.24, drawing a chart in NiceGUI raises
`canvasxpress.render.environment.CXUnsupportedPlatformError` and logs the reason as an `ERROR` on the
`canvasxpress-python` logger. If a user hits that error, tell them to install the extra; do not work around it.

## Core CanvasXpress NiceGUI Usage

### Imports

```python
from nicegui import ui

from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph
```

### How Charts Render in NiceGUI

- Inside a NiceGUI page function (or a NiceGUI script), `graph(cx)` creates a `CXNiceGUIElement` in the container
  being built and returns it, like any other NiceGUI element. No `CANVASXPRESS_TARGET_CONTEXT` is needed: `graph()`
  detects that a NiceGUI page is being built.
- Place charts with NiceGUI's own layout elements: `with ui.card():`, `with ui.row():`, `with ui.column():`,
  `ui.grid(columns=2)`, `ui.left_drawer()`, `ui.tabs()`.
- Charts are drawn in the page's own DOM, not an iframe. The charts of a page share one copy of the CanvasXpress
  library, and charts with the same data broadcast to each other (see `broadcast_skill.md`).
- The CanvasXpress library loads from `CanvasXpress.js_library_url()` (the CanvasXpress CDN by default), so the
  browser needs to reach it.
- Set `width` and `height` on the `CanvasXpress` object, not on `graph()`.
- For a chart that spans its container and redraws as the window resizes, use `graph(cx, fill_to_width=True)`. Add
  `fill_to_height=True` to follow the container's height too; that needs a container whose height is set by the
  layout, such as `ui.card().style("height: 60vh")`. Both are off by default.
- In a `ui.row()`, give each chart's container a share of the row (for example `.classes("flex-1 min-w-0")`), or the
  row sizes it to its content. `ui.grid(columns=2)` with `ui.column().classes("min-w-0")` cells gives equal columns.
- **To change a chart, assign a new `CanvasXpress` object to the element's `canvas` property** from an event handler.
  The chart redraws in place and keeps its `fill_to_width`/`fill_to_height` options. Rebuilding the whole section with
  `@ui.refreshable` also works.
- Give each chart a distinct `render_to`, or omit it for a generated ID. If two charts on one page end up with the
  same ID, the browser gives the second a unique variant.

The element can also be created explicitly, without `graph()`'s context detection:

```python
from canvasxpress.render.nicegui import CXNiceGUIElement

chart = CXNiceGUIElement(cx, fill_to_width=True)
```

## Essential NiceGUI Concepts for CanvasXpress

### 1. Minimal NiceGUI App with CanvasXpress

```python
from nicegui import ui

from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph


@ui.page("/")
def index():
    ui.label("Sales dashboard").classes("text-h5")
    cx = CanvasXpress(
        render_to="sales",
        data={
            "y": {
                "vars": ["Sales"],
                "smps": ["Jan", "Feb", "Mar", "Apr", "May"],
                "data": [[120, 150, 180, 200, 250]],
            }
        },
        config={"graphType": "Bar", "title": "Monthly Sales"},
        width=600,
        height=400,
    )
    graph(cx)  # creates the chart element here, inside the page


ui.run(title="Sales dashboard")
```

Run it with `python app.py`; NiceGUI serves it on http://127.0.0.1:8080 and opens a browser.

**Key documentation:** [NiceGUI pages](https://nicegui.io/documentation/page)

### 2. Updating a Chart from a Control

Keep the element `graph()` returns and assign a new chart to its `canvas` property:

```python
import pandas as pd
from nicegui import ui

from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph

df = pd.DataFrame(
    {"Q1": [12, 18, 9], "Q2": [15, 21, 11], "Q3": [19, 17, 14]},
    index=["North", "South", "West"],
)


def region_chart(region: str) -> CanvasXpress:
    return CanvasXpress(
        render_to="quarterly",
        data={
            "y": {
                "vars": [region],
                "smps": list(df.columns),
                "data": [df.loc[region].tolist()],
            }
        },
        config={"graphType": "Bar", "title": f"{region} sales by quarter"},
        width=600,
        height=400,
    )


@ui.page("/")
def index():
    chart = None

    def show(event):
        chart.canvas = region_chart(event.value)  # redraws in place

    ui.select(list(df.index), value="North", label="Region", on_change=show)
    chart = graph(region_chart("North"), fill_to_width=True)


ui.run()
```

**Key documentation:** [NiceGUI select](https://nicegui.io/documentation/select)

### 3. App Shell with a Header and a Side Menu

```python
from nicegui import ui

from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph


def chart_for(view: str) -> CanvasXpress:
    values = {"Bar": [4, 7, 3, 9], "Line": [2, 5, 8, 6]}[view]
    return CanvasXpress(
        render_to="main_chart",
        data={"y": {"vars": ["Value"], "smps": ["A", "B", "C", "D"], "data": [values]}},
        config={"graphType": view, "title": f"{view} view"},
        width=800,
        height=450,
    )


@ui.page("/")
def index():
    with ui.header().classes("items-center"):
        ui.label("Dashboard").classes("text-h6")

    with ui.left_drawer(bordered=True).classes("bg-grey-1"):
        ui.label("View").classes("text-subtitle2")
        view = ui.radio(["Bar", "Line"], value="Bar")

    with ui.card().classes("w-full"):
        chart = graph(chart_for("Bar"), fill_to_width=True)

    view.on_value_change(lambda e: setattr(chart, "canvas", chart_for(e.value)))


ui.run()
```

**Key documentation:** [NiceGUI page layout](https://nicegui.io/documentation/page_layout)

### 4. Multiple, Coordinated Charts

```python
from nicegui import ui

from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph

data = {
    "y": {
        "vars": ["Gene1", "Gene2"],
        "smps": ["S1", "S2", "S3", "S4"],
        "data": [[5, 8, 3, 9], [2, 6, 7, 4]],
    }
}


@ui.page("/")
def index():
    # Charts share the page's DOM, so charts with the same data broadcast to each
    # other (see broadcast_skill.md).
    with ui.grid(columns=2).classes("w-full"):
        with ui.column().classes("min-w-0"):
            graph(
                CanvasXpress(render_to="bars", data=data, config={"graphType": "Bar"}),
                fill_to_width=True,
            )
        with ui.column().classes("min-w-0"):
            graph(
                CanvasXpress(render_to="heat", data=data, config={"graphType": "Heatmap"}),
                fill_to_width=True,
            )


ui.run()
```

### 5. Chart Events

CanvasXpress events run in the browser, not in Python. They do not trigger NiceGUI event handlers.

```python
from canvasxpress.js.collection import CXEvents
from canvasxpress.js.function import CXEvent

events = CXEvents(
    CXEvent(
        id="click",
        script="t.showInfoSpan(e, '<b>' + o.y.smps[0] + '</b>: ' + o.y.data[0][0]);",
    ),
)
cx = CanvasXpress(render_to="clickable", data=data, config=config, events=events)
graph(cx)
```

See `events_skill.md` for the event catalog and handler patterns.

### 6. Data Export

```python
from nicegui import ui

from canvasxpress.plot import convert_to_reproducible_json, graph


@ui.page("/")
def index():
    cx = region_chart("North")  # region_chart() from example 2
    graph(cx)
    ui.button(
        "Download chart JSON",
        on_click=lambda: ui.download.content(
            convert_to_reproducible_json(cx), "chart.json"
        ),
    )
```

**Key documentation:** [NiceGUI download](https://nicegui.io/documentation/download)

## Key Takeaways

1. **Install `canvasxpress[nicegui]`**; it brings the newest NiceGUI the Python supports (2.24 on 3.8 up to 4.x on
   3.11+). A missing or too old NiceGUI raises `CXUnsupportedPlatformError`; fix the environment rather than working
   around it
2. **Call `graph(cx)` inside a page function** (or a NiceGUI script); it creates the chart element where it is called
3. **Lay charts out with NiceGUI containers** (`ui.card`, `ui.row`, `ui.column`, `ui.grid`, `ui.left_drawer`)
4. **Update a chart by assigning `element.canvas = new_cx`**; it redraws in place and keeps its fill options
5. **Use `fill_to_width=True`** for charts that span a card, column or the page and follow window resizes
6. **Set `width` and `height` on `CanvasXpress`**, not on `graph()`
7. **Charts share the page's DOM**, so charts with the same data broadcast to each other
8. **CanvasXpress events run in the browser**; they do not call NiceGUI handlers

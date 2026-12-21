# Shiny for Python Subskill for CanvasXpress

## Prerequisites

**Ensure canvasxpress is installed with the shiny extra before creating Shiny apps:**

```bash
pip install canvasxpress[shiny]
```

If you use `uv`:
```bash
uv add canvasxpress[shiny]
```

Run an app with `shiny run app.py` (add `--reload` while developing) and open <http://127.0.0.1:8000>.

## Core CanvasXpress Shiny Usage

### Imports

```python
from shiny import App, ui, render, reactive
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph, convert_to_reproducible_json
from canvasxpress.render.shiny import output_canvasxpress
from canvasxpress.js.function import CXEvent
from canvasxpress.js.collection import CXEvents
```

### The Three Rules

A CanvasXpress chart in a Shiny Core app (`App(app_ui, server)`) always has the same three parts:

1. **A placeholder in `app_ui`: `output_canvasxpress(id)`**, from `canvasxpress.render.shiny`. Do not use
   `ui.output_ui(id)`: `output_canvasxpress()` wraps it and also adds the CanvasXpress library and stylesheet to
   the page head (once, however many charts there are). Without it the browser reports
   `CanvasXpress is not defined` and the chart is blank.
2. **A `@render.ui` function with the same name as the placeholder ID** that returns `graph(cx)`. While a Shiny
   session runs the function, `graph()` detects Shiny by itself and returns a `CXShinyWidget` that `@render.ui`
   displays. No environment variable is needed.
3. **Give the output and the chart's `render_to` different IDs.** Both become element `id` attributes in the
   page. If they are the same (e.g. `output_canvasxpress("chart")` with `render_to="chart"`), canvasxpress draws
   the chart under a unique ID such as `chart_<token>` instead, and logs a console warning, so JavaScript that
   looks the chart up by `"chart"` will not find it. (Releases before this fix showed a large empty box.) Use a
   suffix such as `chart_view` for the output and `render_to="chart"` for the chart. Keep every `render_to`
   unique across the page too.

### Rendering CanvasXpress in Shiny

```python
from shiny import App, ui, render
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph
from canvasxpress.render.shiny import output_canvasxpress

app_ui = ui.page_fluid(
    ui.h2("My CanvasXpress Chart"),
    output_canvasxpress("chart_view"),  # output ID: "chart_view"
)


def server(input, output, session):
    @render.ui
    def chart_view():  # same name as the output ID
        cx = CanvasXpress(
            render_to="chart",  # chart ID: "chart", different from "chart_view"
            data={
                "y": {
                    "vars": ["Sales"],
                    "smps": ["Jan", "Feb", "Mar", "Apr", "May"],
                    "data": [[120, 150, 180, 200, 250]],
                }
            },
            config={"graphType": "Bar", "title": "Monthly Sales"},
        )
        return graph(cx)


app = App(app_ui, server)
```

### Context Detection

`graph()` chooses its renderer each time it is called. Inside a Shiny render function (a Shiny session is
active) it returns a `CXShinyWidget`. Two alternatives exist for special cases:

- Set the environment variable `CANVASXPRESS_TARGET_CONTEXT=shiny` to force the Shiny renderer, overriding
  detection (e.g. when other frameworks are also installed and you want to be explicit).
- Skip detection by returning the widget directly:

  ```python
  from canvasxpress.render.shiny import CXShinyWidget

  @render.ui
  def chart_view():
      return CXShinyWidget(cx, fill_to_width=True)
  ```

## Essential Shiny Concepts for CanvasXpress

### 1. Sidebar Controls with Reactive Updates

A render function re-runs automatically whenever an input it reads changes. No `@reactive.effect` is needed (or
allowed) on a render function. Use `ui.page_sidebar()` (or `ui.layout_sidebar()` inside another page) for a
sidebar; `ui.sidebar()` cannot be placed directly in `ui.page_fluid()`.

```python
import numpy as np
import pandas as pd
from shiny import App, ui, render
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph
from canvasxpress.render.shiny import output_canvasxpress

app_ui = ui.page_sidebar(
    ui.sidebar(
        ui.input_slider("n_points", "Number of points", 10, 100, 50),
        ui.input_select("graph_type", "Graph type", ["Scatter2D", "Boxplot", "Heatmap"]),
        ui.input_checkbox("show_legend", "Show legend", True),
        width=300,
    ),
    ui.card(output_canvasxpress("chart_view")),
    title="Reactive Dashboard",
)


def server(input, output, session):
    @render.ui
    def chart_view():
        n = input.n_points()
        df = pd.DataFrame(
            np.random.default_rng(1).normal(size=(n, 3)),
            columns=["A", "B", "C"],
            index=[f"P{i}" for i in range(n)],
        )
        cx = CanvasXpress(
            render_to="chart",
            data=df,
            config={
                "graphType": input.graph_type(),
                "title": f"{input.graph_type()} ({n} points)",
                "showLegend": input.show_legend(),
            },
        )
        # fill_to_width: the chart takes the card's width and redraws when it
        # changes, e.g. when the sidebar is collapsed.
        return graph(cx, fill_to_width=True)


app = App(app_ui, server)
```

### 2. Redraw Only on a Button Click

To redraw only when a button is pressed, put `@reactive.event(input.button)` **below** `@render.ui`. Inputs read
inside the function then no longer trigger a redraw by themselves. `ignore_none=False` also draws the chart once
at startup, before the first click.

```python
from shiny import App, ui, render, reactive
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph
from canvasxpress.render.shiny import output_canvasxpress

app_ui = ui.page_sidebar(
    ui.sidebar(
        ui.input_select("chart_type", "Chart type", ["Bar", "Line", "Area"]),
        ui.input_action_button("draw", "Draw"),
    ),
    ui.card(output_canvasxpress("chart_view")),
    title="Draw on Demand",
)


def server(input, output, session):
    @render.ui
    @reactive.event(input.draw, ignore_none=False)
    def chart_view():
        cx = CanvasXpress(
            render_to="chart",
            data={
                "y": {
                    "vars": ["Revenue", "Cost"],
                    "smps": ["Q1", "Q2", "Q3", "Q4"],
                    "data": [[100, 120, 140, 160], [80, 90, 95, 110]],
                }
            },
            config={"graphType": input.chart_type(), "title": input.chart_type()},
        )
        return graph(cx, fill_to_width=True)


app = App(app_ui, server)
```

### 3. Tabbed Interface and Several Charts

Each chart gets its own output and its own `render_to`, and all of them are distinct.

```python
from shiny import App, ui, render
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph
from canvasxpress.render.shiny import output_canvasxpress

DATA = {
    "y": {
        "vars": ["Gene1", "Gene2", "Gene3"],
        "smps": ["S1", "S2", "S3", "S4"],
        "data": [[10, 12, 15, 11], [5, 7, 6, 9], [20, 18, 22, 25]],
    }
}

app_ui = ui.page_navbar(
    ui.nav_panel("Scatter", ui.card(output_canvasxpress("scatter_view"))),
    ui.nav_panel("Heatmap", ui.card(output_canvasxpress("heatmap_view"))),
    ui.nav_panel("Bar", ui.card(output_canvasxpress("bar_view"))),
    title="Tabbed Dashboard",
)


def server(input, output, session):
    @render.ui
    def scatter_view():
        return graph(
            CanvasXpress(
                render_to="scatter",
                data=DATA,
                config={"graphType": "Scatter2D", "title": "Scatter Plot"},
            ),
            fill_to_width=True,
        )

    @render.ui
    def heatmap_view():
        return graph(
            CanvasXpress(
                render_to="heatmap",
                data=DATA,
                config={"graphType": "Heatmap", "title": "Heatmap"},
            ),
            fill_to_width=True,
        )

    @render.ui
    def bar_view():
        return graph(
            CanvasXpress(
                render_to="bar",
                data=DATA,
                config={"graphType": "Bar", "title": "Bar Chart"},
            ),
            fill_to_width=True,
        )


app = App(app_ui, server)
```

For charts side by side, use `ui.layout_columns(ui.card(output_canvasxpress("left_view")),
ui.card(output_canvasxpress("right_view")))`; with `fill_to_width=True` each takes its column's width.

### 4. Interactive Events Back to Python

CanvasXpress events run in the browser. `Shiny.setInputValue(name, value)` sends a value to the server, where it
is read as `input.<name>()`. For a click, `o.y` holds the clicked `vars`, `smps` and `data`; check `o` first, as a
click on empty space has no data. An input set this way does not exist until the first click, so keep the latest
value in a `reactive.value` that a `@reactive.effect` updates.

```python
from shiny import App, ui, render, reactive
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph
from canvasxpress.render.shiny import output_canvasxpress
from canvasxpress.js.function import CXEvent
from canvasxpress.js.collection import CXEvents

app_ui = ui.page_fluid(
    ui.h2("Click a Point"),
    output_canvasxpress("chart_view"),
    ui.output_text_verbatim("selection"),
)


def server(input, output, session):
    selected = reactive.value(None)

    @reactive.effect
    @reactive.event(input.point_clicked)
    def _remember_click():
        selected.set(input.point_clicked())

    @render.ui
    def chart_view():
        events = CXEvents(
            CXEvent(
                id="click",
                script=(
                    "if (o && o.y) {"
                    " Shiny.setInputValue('point_clicked',"
                    " {vars: o.y.vars, smps: o.y.smps}, {priority: 'event'});"
                    " }"
                ),
            )
        )
        cx = CanvasXpress(
            render_to="chart",
            data={
                "y": {
                    "vars": ["V1", "V2", "V3"],
                    "smps": ["X", "Y"],
                    "data": [[1, 2], [3, 5], [4, 1]],
                }
            },
            config={"graphType": "Scatter2D", "title": "Click Points"},
            events=events,
        )
        return graph(cx)

    @render.text
    def selection():
        clicked = selected()
        if clicked is None:
            return "Click on a data point to see details"
        # JavaScript arrays arrive in Python as tuples.
        return f"Selected: {', '.join(clicked['vars'])} in {', '.join(clicked['smps'])}"


app = App(app_ui, server)
```

`{priority: 'event'}` makes repeated clicks on the same point fire each time. See the `canvasxpress_events` skill
for the event variables (`o`, `e`, `t`) and the other hooks (`dblclick`, `mousemove`, `mouseout`).

### 5. Fill the Height of a Card

`fill_to_height=True` only works where the container's height is set by the layout. In Shiny that is a fillable
card with a height, holding a placeholder created with `fill=True`. Elsewhere the chart keeps its configured
`height`.

```python
from shiny import App, ui, render
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph
from canvasxpress.render.shiny import output_canvasxpress

app_ui = ui.page_fluid(
    ui.card(output_canvasxpress("chart_view", fill=True), height="60vh"),
)


def server(input, output, session):
    @render.ui
    def chart_view():
        cx = CanvasXpress(
            render_to="chart",
            data={
                "y": {
                    "vars": ["Sales"],
                    "smps": ["Jan", "Feb", "Mar"],
                    "data": [[120, 150, 180]],
                }
            },
            config={"graphType": "Bar", "title": "Fills the card"},
        )
        return graph(cx, fill_to_width=True, fill_to_height=True)


app = App(app_ui, server)
```

### 6. Data Export (Download)

Use `ui.download_button(id, label)` in the UI and a `@render.download` function of the same name in the server.
It yields (or returns) the file content; `convert_to_reproducible_json()` returns the chart as a JSON string.

```python
from shiny import App, ui, render
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph, convert_to_reproducible_json
from canvasxpress.render.shiny import output_canvasxpress


def make_chart() -> CanvasXpress:
    return CanvasXpress(
        render_to="chart",
        data={
            "y": {
                "vars": ["Sales"],
                "smps": ["Jan", "Feb", "Mar"],
                "data": [[120, 150, 180]],
            }
        },
        config={"graphType": "Bar", "title": "Your Chart"},
    )


app_ui = ui.page_fluid(
    ui.h2("Export Dashboard"),
    output_canvasxpress("chart_view"),
    ui.download_button("download_json", "Download JSON"),
)


def server(input, output, session):
    @render.ui
    def chart_view():
        return graph(make_chart())

    @render.download(filename="chart.json")
    def download_json():
        yield convert_to_reproducible_json(make_chart())


app = App(app_ui, server)
```

### 7. Complete Shiny Application Template

A navbar page with a sidebar layout on the dashboard tab, a heatmap with optional sample overlays, a data table, and
data loaded once at import (shared by all sessions).

```python
"""
CanvasXpress Shiny Application Template
"""
import pandas as pd
from shiny import App, ui, render
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph
from canvasxpress.render.shiny import output_canvasxpress

# Loaded once, when Shiny imports the app (e.g. pd.read_csv("data.csv", index_col=0)).
df = pd.DataFrame(
    {"S1": [10, 5, 20], "S2": [12, 7, 18], "S3": [15, 6, 22], "S4": [11, 9, 25]},
    index=["Gene1", "Gene2", "Gene3"],
)
# The chart's XYZ data: y holds the values, x one list per sample annotation (in sample order).
chart_data = {
    "y": {"vars": df.index.tolist(), "smps": df.columns.tolist(), "data": df.values.tolist()},
    "x": {"Treatment": ["Control", "Control", "Drug", "Drug"], "Batch": ["A", "B", "A", "B"]},
}

app_ui = ui.page_navbar(
    ui.nav_panel(
        "Dashboard",
        ui.layout_sidebar(
            ui.sidebar(
                ui.input_select("chart_type", "Chart type", ["Heatmap", "Bar", "Line"]),
                ui.input_checkbox("annotations", "Show sample overlays", False),
            ),
            ui.card(output_canvasxpress("main_chart_view")),
        ),
    ),
    ui.nav_panel("Data", ui.output_data_frame("data_table")),
    title="Analytics Dashboard",
)


def server(input, output, session):
    @render.ui
    def main_chart_view():
        config = {
            "graphType": input.chart_type(),
            "title": f"{input.chart_type()} Analysis",
            "showLegend": True,
        }
        if input.annotations():
            config["smpOverlays"] = ["Treatment", "Batch"]

        cx = CanvasXpress(
            render_to="main_chart",
            data=chart_data,
            config=config,
        )
        return graph(cx, fill_to_width=True)

    @render.data_frame
    def data_table():
        return df.reset_index(names="Gene")


app = App(app_ui, server)
```

## Key Takeaways

1. **Always install canvasxpress with the shiny extra** (`pip install canvasxpress[shiny]`) before building Shiny apps
2. **Use `output_canvasxpress(id)`** (from `canvasxpress.render.shiny`) as the placeholder, never `ui.output_ui(id)`:
   it also loads the CanvasXpress library into the page head
3. **Return `graph(cx)` from a `@render.ui` function** named after the placeholder ID; `graph()` detects the running
   Shiny session itself. `CANVASXPRESS_TARGET_CONTEXT=shiny` is only an override, and `CXShinyWidget(cx)` skips
   detection
4. **Give output IDs and `render_to` IDs different names** (e.g. `chart_view` and `chart`), and keep every
   `render_to` unique on the page
5. **Render functions re-run automatically** when the inputs they read change. Never stack `@reactive.effect` on a
   render function; use `@render.ui` over `@reactive.event(input.button)` to redraw only on a button press
6. **Use `ui.page_sidebar()` or `ui.layout_sidebar()`** for sidebars; `ui.sidebar()` is not valid directly inside
   `ui.page_fluid()`
7. **CanvasXpress events reach Python** through `Shiny.setInputValue()` in a `CXEvent` script; react with
   `@reactive.effect` + `@reactive.event(input.name)`
8. **Downloads use `ui.download_button()` with a `@render.download` function**, e.g. yielding
   `convert_to_reproducible_json(cx)`
9. **Use `ui.page_navbar()` / `ui.nav_panel()`** for multi-page applications
10. **Use `graph(cx, fill_to_width=True)`** for a chart that spans its card or column and redraws at the new width as
    the layout resizes (such as when the sidebar collapses). Add `fill_to_height=True` to follow the height of a
    fillable card with a set height, using an `output_canvasxpress(id, fill=True)` placeholder; elsewhere the chart
    keeps its configured `height`

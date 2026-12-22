# CanvasXpress in Shiny for Python

**Build an interactive climate dashboard in under 190 lines of Python.**

![A Warming World, built with Shiny for Python and CanvasXpress](screenshot.png)

This guide walks through [`app.py`](app.py), a Shiny for Python app that tells the story of NASA's
global temperature record since 1880 with two CanvasXpress charts: a set of *warming stripes*, one
coloured stripe per year, and a bar chart of each year's difference from the 1951-1980 average. A
sidebar switches between the globe and each hemisphere, and Shiny's reactivity redraws the charts and
headline numbers.

Along the way it covers how CanvasXpress charts reach a Shiny page, how they take part in Shiny's
reactive graph, how to lay them out in cards, and how to make them follow the size of their container.

- [What you need](#what-you-need)
- [Run the example](#run-the-example)
- [The data](#the-data)
- [Step 1: Load the data](#step-1-load-the-data)
- [Step 2: The warming stripes](#step-2-the-warming-stripes)
- [Step 3: Bars coloured by value](#step-3-bars-coloured-by-value)
- [Step 4: Lay out the page](#step-4-lay-out-the-page)
- [Step 5: Render reactively](#step-5-render-reactively)
- [How it works](#how-it-works)
- [Going further](#going-further)
- [Troubleshooting](#troubleshooting)

## What you need

| | |
|---|---|
| Python | **3.8 or newer** |
| Packages | `canvasxpress[shiny]`, which brings Shiny for Python, and pandas |
| Browser | Any current browser, with access to the CanvasXpress CDN |

```bash
pip install "canvasxpress[shiny]"
```

The example runs unchanged on every Python canvasxpress supports. pip picks the newest Shiny for your
Python: Shiny 1.1 on Python 3.8, and the current release on newer ones. Everything the app uses
(`page_sidebar`, `value_box`, `layout_columns` and cards) is available in all of them.

## Run the example

From a clone of the repository:

```bash
shiny run examples/shiny/app.py
```

Shiny serves the app at <http://127.0.0.1:8000>. Add `--launch-browser` to open it for you, or
`--reload` to restart the app whenever you save a change. Pick a region in the sidebar to redraw the
page.

## The data

[`examples/data/global_temperature.csv`](../data/global_temperature.csv) holds the annual mean surface
temperature anomaly from NASA's [GISTEMP v4](https://data.giss.nasa.gov/gistemp/) analysis, from 1880
to the last complete year, for the globe and each hemisphere. An *anomaly* is the difference from a
baseline, here the 1951-1980 average, in degrees Celsius:

```text
Year,Global,Northern Hemisphere,Southern Hemisphere
1880,-0.17,-0.30,-0.04
...
2025,1.19,1.47,0.90
```

Every example reads this snapshot, so they run offline and look the same each time.
[`refresh_data.py`](../data/refresh_data.py) brings it up to date. See the
[data notes](../data/README.md) for the source and citation.

## Step 1: Load the data

```python
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph
from canvasxpress.render.shiny import output_canvasxpress

DATA = Path(__file__).resolve().parent.parent / "data" / "global_temperature.csv"
REGIONS = ["Global", "Northern Hemisphere", "Southern Hemisphere"]

df = pd.read_csv(DATA)
years = [f"{year} " for year in df["Year"]]
```

`graph()` draws a chart for whichever framework is running, and decides which that is each time it
is called: inside a Shiny render function, a Shiny session is active, so it returns a Shiny widget.

The years become the charts' labels. They are kept as text, with a trailing space, because CanvasXpress
treats sample names that look like numbers as numbers, and its axis labels then start a year early.

The data is read once, when Shiny imports the app. Every session shares it, and only the work that
depends on a session's choices runs per session.

## Step 2: The warming stripes

Warming stripes, devised by climate scientist Ed Hawkins, drop the axes and numbers and keep only
colour: each year is a vertical stripe, blue for cooler and red for warmer. In CanvasXpress this is a
one-row heatmap.

```python
SPECTRUM = [
    "#053061", "#2166ac", "#4393c3", "#92c5de", "#d1e5f0", "#f7f7f7",
    "#fddbc7", "#f4a582", "#d6604d", "#b2182b", "#67001f",
]


def stripes_chart(region: str) -> CanvasXpress:
    return CanvasXpress(
        render_to="stripes",
        data={
            "y": {
                "vars": years,
                "smps": [region],
                "data": [[value] for value in df[region]],
            }
        },
        config={
            "graphType": "Heatmap",
            "colorSpectrum": SPECTRUM,
            "heatmapCellBox": False,
            "showSampleNames": False,
            "showVariableNames": False,
            "showHeatmapIndicator": False,
            "title": f"{region} temperature, {years[0].strip()}-{years[-1].strip()}",
            "subtitle": "Each stripe is one year, from cooler (blue) to warmer (red)",
            "subtitleScaleFontFactor": 0.6,
        },
        width=1000,
        height=200,
    )
```

CanvasXpress data comes in an `x`/`y`/`z` structure. `y` is the numeric matrix: `vars` name its rows,
`smps` its columns, and `data` holds one list per row. A heatmap draws `vars` across and `smps` down,
so each year is a variable with a single value, and the region is the only sample.

| Setting | Effect |
|---|---|
| `colorSpectrum` | The colours from the lowest value to the highest: ColorBrewer's red-blue diverging palette |
| `heatmapCellBox: False` | No outline around each cell, so the stripes touch |
| `showSampleNames`, `showVariableNames: False` | No labels: the colour is the message |
| `showHeatmapIndicator: False` | No colour key |
| `width`, `height` | The chart's size in pixels; the width is overridden when the chart fills its container |

The function is plain Python with no Shiny in it: it takes a region and returns a chart. That keeps
it easy to test, and lets the same function serve every example in this folder.

## Step 3: Bars coloured by value

The bar chart puts numbers to the stripes. Each bar is coloured by its own value, with the same
spectrum, so the two charts read together.

```python
def anomaly_chart(region: str) -> CanvasXpress:
    values = df[region].tolist()
    return CanvasXpress(
        render_to="anomaly",
        data={
            "y": {"vars": ["Anomaly"], "smps": years, "data": [values]},
            "x": {"Anomaly (°C)": values},
        },
        config={
            "graphType": "Bar",
            "colorBy": "Anomaly (°C)",
            "colorSpectrum": SPECTRUM,
            "showLegend": False,
            "smpLabelInterval": 10,
            "title": "Difference from the 1951-1980 average",
            "xAxisTitle": "°C",
            "citation": "Data: NASA GISS Surface Temperature Analysis (GISTEMP v4)",
            "citationScaleFontFactor": 0.6,
        },
        width=1000,
        height=420,
    )
```

Here the years are the samples, so the bars run left to right. `x` holds metadata about the samples:
one list per property, in sample order. `colorBy` names a property to colour by; a numeric property is
mapped onto `colorSpectrum`. `smpLabelInterval: 10` labels every tenth year.

## Step 4: Lay out the page

Shiny for Python has two ways to write an app. **Shiny Express** builds the page from the order of
statements in the file; **Shiny Core** declares the page as a value, `app_ui`, and its behaviour in a
`server` function, then joins them with `App(app_ui, server)`. This example uses Core, for two reasons:

- A CanvasXpress chart needs a placeholder that also brings the CanvasXpress library into the page
  head. `output_canvasxpress()` is that placeholder, and Core is where placeholders are written
  explicitly. Express creates an output's placeholder for you, so the library would have to be added
  separately.
- Keeping the layout apart from the reactive logic makes each easier to read, and it is the style of
  the `canvasxpress_charts` agent skill and the package's own Shiny tests.

```python
app_ui = ui.page_sidebar(
    ui.sidebar(
        ui.input_radio_buttons(
            "region", ui.span("Region", class_="overline"), REGIONS, selected="Global"
        ),
        ui.hr(),
        ui.span("About the data", class_="overline"),
        ui.markdown("Annual mean surface temperature, ..."),
        width=240,
        bg="#ffffff",
    ),
    ui.head_content(ui.tags.style(STYLE)),
    ui.output_ui("tiles"),
    ui.card(output_canvasxpress("stripes_view")),
    ui.card(output_canvasxpress("anomaly_view")),
    title=ui.div(
        ui.h1("A Warming World", class_="app-title"),
        ui.span("NASA's global temperature record, 1880 to today", class_="app-subtitle"),
        class_="d-flex align-items-baseline",
    ),
    window_title="A Warming World",
)
```

`ui.page_sidebar()` gives a page with a title bar, a collapsible sidebar and a main area. The sidebar
holds the menu, a radio group whose value is available to the server as `input.region()`. The main
area holds, top to bottom, an output for the stat tiles and a card for each chart.

`output_canvasxpress(id)` from `canvasxpress.render.shiny` marks where a chart goes. It returns
Shiny's `ui.output_ui(id)` together with `ui.head_content()` that adds the CanvasXpress stylesheet and
script to the page head. Both placeholders add the same head content, and Shiny includes it once.

> **Give outputs and charts different IDs.** An output's `id` and a chart's `render_to` both become
> `id` attributes in the page. Here the outputs are `stripes_view` and `anomaly_view`, and the charts
> `stripes` and `anomaly`. If they were the same, canvasxpress would draw each chart under a unique
> ID such as `stripes_<token>` (and log a warning in the browser console), so JavaScript that looks a
> chart up by its `render_to` would not find it.

Shiny styles pages with [Bootstrap 5](https://getbootstrap.com/) and its card, value box and sidebar
components. The look comes from a short stylesheet, `STYLE`, added to the head: the dark header
(`#0b1f3a`) with a band of the palette under it, a light page background, the palette's blue for the
selected radio button and its red for the headline numbers. Bootstrap classes such as `d-flex` work
too.

## Step 5: Render reactively

The server function runs once for each browser session. Inside it, each function decorated with
`@render.ui` fills the output of the same name:

```python
def server(input, output, session):
    @render.ui
    def tiles():
        return ui.layout_columns(
            *[
                ui.value_box(label, value, ui.p(note, class_="tile-note"), class_="tile")
                for label, value, note in facts(input.region())
            ]
        )

    @render.ui
    def stripes_view():
        return graph(stripes_chart(input.region()), fill_to_width=True)

    @render.ui
    def anomaly_view():
        return graph(anomaly_chart(input.region()), fill_to_width=True)
```

There is no event handler. Each render function reads `input.region()`, and Shiny remembers that it
did: when the radio group changes, Shiny re-runs exactly the functions that read it and replaces their
outputs. Three outputs depend on the region, so all three update together.

In a Shiny app, `graph()` returns a `CXShinyWidget`: an object that `@render.ui` can display, holding
the chart's `<canvas>` and the JavaScript that draws it. `fill_to_width=True` makes each chart take
the width of its card, and redraw whenever that width changes: when the window is resized, and when
the sidebar is collapsed with the arrow at its top. The configured `width` applies only until the
card's width is known; the `height` stays as configured.

`ui.layout_columns()` places the three `ui.value_box()` tiles side by side in equal columns, and
`facts()` supplies their numbers. Building them in the same reactive way as the charts keeps the whole
page in step with the menu.

## How it works

- **From Python to the page.** When a render function returns, Shiny turns the `CXShinyWidget` into
  HTML through its `_repr_html_()` method and sends it to the browser over the session's WebSocket.
  The HTML is a grid cell with the chart's `<canvas>`, followed by a `<script>` that creates the chart
  with `new CanvasXpress(...)`. Shiny inserts it into the output and runs the script.
- **The library is in the page head.** The widget's HTML does not load CanvasXpress itself (library
  mode `LIBRARY_NONE`): `output_canvasxpress()` put the library's `<script>` and stylesheet in the
  head, so it is loaded once, before any chart arrives. Only a chart license, if you set one, is added
  with each chart.
- **Re-rendering.** When an output re-renders, the new script first destroys any chart already
  registered under the same `render_to` ID, then draws the new one. Only the new chart definition
  travels; the library is not loaded again.
- **The page's own DOM.** Charts are drawn directly in the page, not in iframes. They share one copy of
  the CanvasXpress library, from `CanvasXpress.js_library_url()` (the CanvasXpress CDN by default),
  and charts with the same data [broadcast](https://www.canvasxpress.org) selections to each other.
- **Unique IDs.** `render_to` becomes the chart's element ID. Give each chart its own, distinct from
  every output ID. Each output is rendered on its own, so nothing checks one output's IDs against
  another's: keeping them unique is up to the app.
- **Filling the container.** With `fill_to_width` or `fill_to_height`, a small script that ships with
  canvasxpress (`canvasxpress-fill.js`) watches the chart's container with a `ResizeObserver` and
  redraws the chart at the new size after a short pause. This is a canvasxpress-python feature,
  separate from the CanvasXpress `resizable` setting.
- **Detection.** `graph()` checks `CANVASXPRESS_TARGET_CONTEXT` first, and otherwise looks for a
  running app: in a Shiny render function, the active Shiny session. An installed framework that is
  not running an app, such as Streamlit, is never chosen. To create the widget without detection, use
  it directly:

  ```python
  from canvasxpress.render.shiny import CXShinyWidget

  @render.ui
  def stripes_view():
      return CXShinyWidget(stripes_chart(input.region()), fill_to_width=True)
  ```

## Going further

**Fill the height of a card.** `fill_to_height=True` follows the height of a container whose height is
set by the layout. In Shiny that is a fillable card with a height, and the placeholder must take part
in filling, with `fill=True`:

```python
ui.card(output_canvasxpress("anomaly_view", fill=True), height="60vh")

@render.ui
def anomaly_view():
    return graph(anomaly_chart(input.region()), fill_to_width=True, fill_to_height=True)
```

Elsewhere, where a container's height comes from its content, the chart keeps its configured height.

**Side by side.** `ui.layout_columns()` gives equal columns, and a filling chart takes its column's
width:

```python
ui.layout_columns(
    ui.card(output_canvasxpress("left_view")),
    ui.card(output_canvasxpress("right_view")),
)
```

**Share work between outputs.** When several outputs need the same derived data, compute it once in a
`@reactive.calc`. It re-runs only when its own inputs change, and its result is shared:

```python
from shiny import reactive

@reactive.calc
def series():
    return df.set_index("Year")[input.region()]
```

**Click events back to Python.** CanvasXpress events run in the browser. Shiny's JavaScript function
`Shiny.setInputValue()` hands a value back to the server as an input:

```python
from canvasxpress.js.collection import CXEvents
from canvasxpress.js.function import CXEvent

events = CXEvents(
    CXEvent(id="click", script="Shiny.setInputValue('year_clicked', o.y.smps[0]);")
)
cx = CanvasXpress(render_to="anomaly", data=data, config=config, events=events)

# In the server:
@render.text
def clicked():
    return f"You clicked {input.year_clicked()}"
```

**Downloads.** Offer the chart's definition as reproducible JSON with a download button and a
`@render.download` handler of the same name:

```python
from canvasxpress.plot import convert_to_reproducible_json

ui.download_button("download_chart", "Download chart")  # in app_ui

@render.download(filename="chart.json")
def download_chart():
    yield convert_to_reproducible_json(anomaly_chart(input.region()))
```

**Deployment.** `shiny run` takes `--host` and `--port`. A Core app is an ASGI application, `app`, so it
also runs under any ASGI server, and on Posit Connect, shinyapps.io or Hugging Face Spaces; see
Shiny's [deployment guide](https://shiny.posit.co/py/docs/deploy.html).

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `RuntimeError: graph() cannot identify the target context ... no Shiny session is active` | `graph()` was called outside a render function, such as at module level. Call it inside `@render.ui`, or use `CXShinyWidget` directly. Releases before this fix could not detect Shiny at all; with one of those, set `os.environ["CANVASXPRESS_TARGET_CONTEXT"] = "shiny"`. |
| A blank card, and `CanvasXpress is not defined` in the browser console | The library is not in the page. Use `output_canvasxpress(id)`, not `ui.output_ui(id)`, for at least one chart. If it is there, the browser cannot reach the CanvasXpress CDN: allow it, or serve the library yourself and point `CanvasXpress.set_js_library_url()` and `set_css_library_url()` at your copy. |
| The browser console says *Another element has the ID stripes; its chart is drawn as stripes_...* | The output's ID is the same as the chart's `render_to`. The chart still draws, under a unique ID; rename one, such as `output_canvasxpress("stripes_view")` for a chart with `render_to="stripes"`, so that the chart keeps its ID. |
| `fill_to_height` has no effect | The container takes its height from its content. Give the card a height, such as `ui.card(..., height="60vh")`, and use `output_canvasxpress(id, fill=True)`. |
| Two charts show the same thing, or one replaces another | Two charts share a `render_to` ID. Give each its own. |

## Learn more

- [CanvasXpress](https://www.canvasxpress.org): chart types and every configuration setting
- [Shiny for Python documentation](https://shiny.posit.co/py/)
- [canvasxpress for Python](../../README.md): installation, the other frameworks, and the full API
- The `canvasxpress_charts` agent skill's `shiny_skill.md`, for AI coding agents

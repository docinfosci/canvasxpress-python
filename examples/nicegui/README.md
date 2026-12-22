# CanvasXpress in NiceGUI

**Build an interactive climate dashboard in under 160 lines of Python.**

![A Warming World, built with NiceGUI and CanvasXpress](screenshot.png)

This guide walks through [`app.py`](app.py), a NiceGUI app that tells the story of NASA's global
temperature record since 1880 with two CanvasXpress charts: a set of *warming stripes*, one coloured stripe
per year, and a bar chart of each year's difference from the 1951-1980 average. A side menu switches
between the globe and each hemisphere, and the charts and headline numbers redraw in place.

Along the way it covers how CanvasXpress charts live inside a NiceGUI page, how to lay them out, how
to update them from controls, and how to make them follow the size of their container.

- [What you need](#what-you-need)
- [Run the example](#run-the-example)
- [The data](#the-data)
- [Step 1: Load the data](#step-1-load-the-data)
- [Step 2: The warming stripes](#step-2-the-warming-stripes)
- [Step 3: Bars coloured by value](#step-3-bars-coloured-by-value)
- [Step 4: Lay out the page](#step-4-lay-out-the-page)
- [Step 5: Respond to the menu](#step-5-respond-to-the-menu)
- [How it works](#how-it-works)
- [Going further](#going-further)
- [Troubleshooting](#troubleshooting)

## What you need

| | |
|---|---|
| Python | 3.8 or newer; 3.11+ for the current NiceGUI 4 |
| Packages | `canvasxpress[nicegui]`, which brings NiceGUI and pandas |
| Browser | Any current browser, with access to the CanvasXpress CDN |

```bash
pip install "canvasxpress[nicegui]"
```

Newer NiceGUI releases drop older Pythons, so the `nicegui` extra installs the newest NiceGUI your
Python supports: 2.24 on Python 3.8, 3.6 on 3.9, 3.19 on 3.10, and 4.x on 3.11 and newer. This example
runs on all of them. Without a supported NiceGUI, drawing a chart in NiceGUI raises
`CXUnsupportedPlatformError` with the reason, rather than failing somewhere less obvious.

## Run the example

From a clone of the repository:

```bash
python examples/nicegui/app.py
```

NiceGUI serves the app at <http://127.0.0.1:8080> and opens it in your browser. Pick a region in the
side menu to redraw the page.

## The data

[`examples/data/global_temperature.csv`](../data/global_temperature.csv) holds the annual mean surface
temperature anomaly from NASA's [GISTEMP v4](https://data.giss.nasa.gov/gistemp/) analysis, from 1880
to the last complete year, for the globe and each hemisphere. An *anomaly* is the difference from a
baseline, here the 1951-1980 average, in degrees Celsius:

```text
Year,Global,Northern Hemisphere,Southern Hemisphere
1880,-0.17,-0.30,-0.04
...
2024,1.28,1.65,0.92
```

Every example reads this snapshot, so they run offline and look the same each time.
[`refresh_data.py`](../data/refresh_data.py) brings it up to date. See the
[data notes](../data/README.md) for the source and citation.

## Step 1: Load the data

```python
DATA = Path(__file__).resolve().parent.parent / "data" / "global_temperature.csv"
REGIONS = ["Global", "Northern Hemisphere", "Southern Hemisphere"]

df = pd.read_csv(DATA)
years = [f"{year} " for year in df["Year"]]
```

The years become the charts' labels. They are kept as text, with a trailing space, because CanvasXpress
treats sample names that look like numbers as numbers, and its axis labels then start a year early.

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
            "title": f"{region} temperature, 1880-2025",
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

A NiceGUI page is a function decorated with `@ui.page`. Elements created inside it, and inside `with`
blocks of containers, form the page.

```python
@ui.page("/")
def index():
    ui.colors(primary="#2166ac")
    ui.query("body").style("background-color: #f5f7fa")

    with ui.header().classes("items-center bg-[#0b1f3a] q-px-lg"):
        ui.label("A Warming World").classes("text-h5 text-weight-medium")
        ...

    with ui.left_drawer(bordered=True).classes("bg-white q-pa-md").props("width=240"):
        ui.label("Region").classes("text-overline text-grey-7")
        region = ui.radio(REGIONS, value="Global").props("color=primary")
        ...

    with ui.card().classes("w-full"):
        stripes = graph(stripes_chart("Global"), fill_to_width=True)
    with ui.card().classes("w-full"):
        anomaly = graph(anomaly_chart("Global"), fill_to_width=True)
```

`graph()` from `canvasxpress.plot` sees that a NiceGUI page is being built and creates the chart there,
as a `CXNiceGUIElement`, which it returns. Like any NiceGUI element, it goes into the container that is
open: here, a card.

`fill_to_width=True` makes each chart take the width of its card and redraw when the window is resized,
so the page works from a laptop to a wide monitor. The configured `width` applies only until the card's
width is known; the `height` stays as configured.

NiceGUI styles elements with [Tailwind](https://tailwindcss.com/) and [Quasar](https://quasar.dev/)
classes: `w-full` is full width, `q-pa-md` is medium padding, `text-h5` a heading size, and
`bg-[#0b1f3a]` an exact background colour.

## Step 5: Respond to the menu

To change a chart, assign a new `CanvasXpress` object to its element's `canvas` property. The chart
redraws in place, keeping its fill options.

```python
# Inside index(), after the page is laid out:
def show(name: str) -> None:
    for (label, value, note), (a, b, c) in zip(tiles, facts(name)):
        label.text, value.text, note.text = a, b, c
    stripes.canvas = stripes_chart(name)
    anomaly.canvas = anomaly_chart(name)

region.on_value_change(lambda event: show(event.value))
show("Global")
```

NiceGUI runs the handler on the server and sends the changes to the browser over its WebSocket. Only
the changed chart definitions travel; the CanvasXpress library is already loaded.

Rebuilding a section with [`@ui.refreshable`](https://nicegui.io/documentation/refreshable) works too,
and suits sections whose structure changes, not just their content.

## How it works

- **No build step.** `CXNiceGUIElement` is a NiceGUI custom element whose Vue component ships inside the
  canvasxpress package. NiceGUI serves it with the page; there is nothing to `npm install`.
- **The page's own DOM.** Charts are drawn directly in the page, not in iframes. They share one copy of
  the CanvasXpress library, loaded on demand from `CanvasXpress.js_library_url()` (the CanvasXpress CDN
  by default), and charts with the same data
  [broadcast](https://www.canvasxpress.org) selections to each other.
- **Unique IDs.** `render_to` becomes the chart's element ID. Give each chart its own, or leave it out
  for a generated one. If two charts on a page end up with the same ID, the second gets a unique
  variant in the browser.
- **Filling the container.** With `fill_to_width` or `fill_to_height`, the element watches its container
  and redraws the chart at the new size after a short pause. This is a canvasxpress-python feature,
  separate from the CanvasXpress `resizable` setting. `fill_to_height` needs a container whose height
  is set by the layout, such as `ui.card().style("height: 60vh")`.
- **Detection.** `graph()` checks whether a NiceGUI page or script is being built. To create the element
  without detection, use it directly:

  ```python
  from canvasxpress.render.nicegui import CXNiceGUIElement

  chart = CXNiceGUIElement(cx, fill_to_width=True)
  ```

## Going further

**Side by side.** `ui.grid` gives equal columns; `min-w-0` lets each column shrink below its chart's
configured width:

```python
with ui.grid(columns=2).classes("w-full"):
    with ui.column().classes("min-w-0"):
        graph(left, fill_to_width=True)
    with ui.column().classes("min-w-0"):
        graph(right, fill_to_width=True)
```

**Click events.** CanvasXpress events run in the browser, in JavaScript:

```python
from canvasxpress.js.collection import CXEvents
from canvasxpress.js.function import CXEvent

events = CXEvents(
    CXEvent(id="click", script="t.showInfoSpan(e, o.y.smps[0] + ': ' + o.y.data[0][0]);")
)
cx = CanvasXpress(render_to="anomaly", data=data, config=config, events=events)
```

**Downloads.** Offer the chart's definition as reproducible JSON:

```python
from canvasxpress.plot import convert_to_reproducible_json

ui.button(
    "Download chart",
    on_click=lambda: ui.download.content(convert_to_reproducible_json(cx), "chart.json"),
)
```

**Deployment.** `ui.run()` takes `host`, `port`, `title` and `storage_secret`, among others. NiceGUI apps
run anywhere a FastAPI app can; see NiceGUI's [deployment guide](https://nicegui.io/documentation/section_configuration_deployment).

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `CXUnsupportedPlatformError` | NiceGUI is missing or older than 2.24. Run `pip install "canvasxpress[nicegui]"`, which installs the newest NiceGUI your Python supports. |
| "CanvasXpress could not be loaded" in place of a chart | The browser cannot reach the CanvasXpress CDN. Allow it, or serve the library yourself and point `CanvasXpress.set_js_library_url()` and `set_css_library_url()` at your copy. |
| A filling chart stays narrow inside `ui.row()` | Rows size items to their content. Give the chart's container a share of the row, such as `.classes("flex-1 min-w-0")`, or use `ui.grid`. |
| `fill_to_height` has no effect | The container takes its height from its content. Give it a height, such as `.style("height: 60vh")`. |

## Learn more

- [CanvasXpress](https://www.canvasxpress.org): chart types and every configuration setting
- [NiceGUI documentation](https://nicegui.io/documentation)
- [canvasxpress for Python](../../README.md): installation, the other frameworks, and the full API
- The `canvasxpress_charts` agent skill's `nicegui_skill.md`, for AI coding agents

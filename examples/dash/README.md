# CanvasXpress in Dash

**Build an interactive climate dashboard in about 200 lines of Python and a small stylesheet.**

![A Warming World, built with Dash and CanvasXpress](screenshot.png)

This guide walks through [`app.py`](app.py), a [Dash](https://dash.plotly.com) app that tells the story of
NASA's global temperature record since 1880 with two CanvasXpress charts: a set of *warming stripes*, one
coloured stripe per year, and a bar chart of each year's difference from the 1951-1980 average. A side
menu switches between the globe and each hemisphere, and a callback redraws the charts and headline
numbers.

Along the way it covers how CanvasXpress charts become Dash components, how to lay them out, how to
update them from callbacks, and how to make them follow the size of their container.

- [What you need](#what-you-need)
- [Run the example](#run-the-example)
- [The data](#the-data)
- [Step 1: Load the data](#step-1-load-the-data)
- [Step 2: The warming stripes](#step-2-the-warming-stripes)
- [Step 3: Bars coloured by value](#step-3-bars-coloured-by-value)
- [Step 4: Lay out the page](#step-4-lay-out-the-page)
- [Step 5: Style it](#step-5-style-it)
- [Step 6: Respond to the menu](#step-6-respond-to-the-menu)
- [How it works](#how-it-works)
- [Going further](#going-further)
- [Troubleshooting](#troubleshooting)

## What you need

| | |
|---|---|
| Python | **3.8 or newer** |
| Packages | `canvasxpress[dash]`, which brings Dash and pandas |
| Browser | Any current browser, with access to the CanvasXpress CDN |

```bash
pip install "canvasxpress[dash]"
```

There is nothing else to install: no `dash-bootstrap-components`, no JavaScript build, no `npm`. The
Dash component that draws the charts ships inside the canvasxpress package.

## Run the example

From a clone of the repository:

```bash
python examples/dash/app.py
```

Dash serves the app at <http://127.0.0.1:8050>; open it in your browser and pick a region in the side
menu. Set the `PORT` environment variable to use another port.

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

Both functions build a fresh `CanvasXpress` object for a region. That is the pattern to keep in Dash:
the layout calls them once for the first view, and the callback calls them again for each change.

## Step 4: Lay out the page

A Dash layout is a tree of components. `dash.html` has one for every HTML element, `dash.dcc` the
interactive controls, and `graph()` from `canvasxpress.plot` adds CanvasXpress charts to the mix.

```python
# The app comes first: graph() returns a Dash component once a Dash app exists.
app = Dash(__name__, title="A Warming World")

app.layout = html.Div(
    [
        html.Header(
            [
                html.H1("A Warming World"),
                html.Span("NASA's global temperature record, 1880 to today"),
            ],
            className="header",
        ),
        html.Div(
            className="band",
            style={"background": f"linear-gradient(90deg, {', '.join(SPECTRUM)})"},
        ),
        html.Div(
            [
                html.Nav(
                    [
                        html.Div("Region", className="overline"),
                        dcc.RadioItems(id="region", options=REGIONS, value="Global", className="menu"),
                        ...
                    ],
                    className="sidebar",
                ),
                html.Main(
                    [
                        html.Div(tiles("Global"), id="tiles", className="tiles"),
                        html.Div(
                            graph(stripes_chart("Global"), fill_to_width=True),
                            id="stripes-card",
                            className="card",
                        ),
                        html.Div(
                            graph(anomaly_chart("Global"), fill_to_width=True),
                            id="anomaly-card",
                            className="card",
                        ),
                    ],
                    className="content",
                ),
            ],
            className="body",
        ),
    ]
)
```

`graph()` looks at where it is running. Once a `Dash` app exists, it returns a `CXDashElement`: a Dash
component like `html.Div` or `dcc.RadioItems`, which can go anywhere a component can. That is why the
app is created **before** the layout. Never wrap the chart in `dcc.Graph`, which only displays Plotly
figures.

Each chart sits in its own card, a `Div` with an `id`. The id gives the callback a place to put a new
chart (Step 6).

`fill_to_width=True` makes each chart take the width of its card and redraw when the card is resized,
so the page works from a laptop to a wide monitor. The configured `width` applies only until the card's
width is known; the `height` stays as configured.

The three headline tiles come from a small helper that turns `facts()` into components, so the layout
and the callback build them the same way:

```python
def tiles(region: str) -> list:
    return [
        html.Div(
            [
                html.Div(label, className="overline"),
                html.Div(value, className="tile-value"),
                html.Div(note, className="tile-note"),
            ],
            className="card tile",
        )
        for label, value, note in facts(region)
    ]
```

## Step 5: Style it

Dash serves every `.css` file in an `assets/` folder next to the app, without any code.
[`assets/style.css`](assets/style.css) gives the page its look with a handful of classes: the dark
header band, white cards with a soft shadow, and the tile typography. The layout is plain CSS flexbox:

```css
.body    { display: flex; min-height: calc(100vh - 70px); }
.sidebar { flex: 0 0 240px; background: #ffffff; border-right: 1px solid #e0e0e0; }

/* min-width: 0 lets the column shrink below the charts' configured width. */
.content { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 16px; }

.tiles   { display: flex; gap: 32px; }
.tile    { flex: 1; min-width: 0; }
```

`flex: 1` gives the content column all the width the sidebar leaves, and that width is what each card,
and so each filling chart, receives. `min-width: 0` matters: a flex item will not otherwise shrink
below the width of its content, and the content here is a chart drawn 1000 pixels wide.

Dash 4 colours its controls with CSS variables. One line turns the menu's purple default into the
palette's blue:

```css
.menu { --Dash-Fill-Interactive-Strong: #2166ac; }
```

Inline `style={...}` dictionaries work too, as on the palette band, and suit one-off values computed in
Python.

## Step 6: Respond to the menu

A Dash callback is a function that Dash calls with the values of its `Input`s and whose return values
become the `Output`s. Here one callback fills the tiles and both chart cards:

```python
@callback(
    Output("tiles", "children"),
    Output("stripes-card", "children"),
    Output("anomaly-card", "children"),
    Input("region", "value"),
    prevent_initial_call=True,
)
def show(region: str):
    return (
        tiles(region),
        graph(stripes_chart(region), fill_to_width=True),
        graph(anomaly_chart(region), fill_to_width=True),
    )
```

The callback returns new chart components as the cards' `children`, exactly as it returns the new tiles.
Dash sends them to the browser, where the component sees the new data and configuration, destroys the
old chart and draws the new one in its place. Only the chart definitions travel; the CanvasXpress
library is already loaded.

`prevent_initial_call=True` skips the call Dash would otherwise make when the page loads, because the
layout already shows the global view. Without it, the layout's cards could start empty and the callback
would fill them.

## How it works

- **No build step.** `CXDashElement` is a Dash component defined in Python in `canvasxpress.render.dash`.
  Its JavaScript, a small React component, ships in the canvasxpress package, and importing the module
  registers it with Dash, which serves it from `/_dash-component-suites/canvasxpress/...` along with its
  own scripts. It uses the React that Dash already loads.
- **The library loads once.** The component loads the CanvasXpress library and stylesheet on demand from
  `CanvasXpress.js_library_url()` and `css_library_url()` (the CanvasXpress CDN by default), once per page,
  however many charts there are.
- **The page's own DOM.** Charts are drawn directly in the page, not in iframes, so charts with the same
  data [broadcast](https://www.canvasxpress.org) selections to each other.
- **IDs.** `render_to` becomes the component's Dash `id`, and the chart's element ID. Dash requires every
  id in a layout to be unique, so give each chart its own `render_to`, or leave it out for a generated
  one. The chart id is separate from the card's id that the callback targets.
- **Every input redraws.** The component's properties are the chart's data, configuration, events, size
  and fill options, as strings. When any of them changes, the chart is destroyed and drawn again from
  the new values.
- **Filling the container.** With `fill_to_width` or `fill_to_height`, the component watches its
  container and redraws the chart at the new size after a short pause. This is a canvasxpress-python
  feature, separate from the CanvasXpress `resizable` setting. `fill_to_height` needs a container whose
  height is set by the layout, such as `style={"height": "60vh"}` or a flex item that grows.
- **Detection.** `graph()` returns a Dash component when `dash.get_app()` finds an app. To create the
  component without detection, use the renderer directly:

  ```python
  from canvasxpress.render.dash import CXElementFactory

  chart = CXElementFactory.render(cx, fill_to_width=True)
  ```

## Going further

**Side by side.** Put the cards in a flex row and give each a share of it; `min-width: 0` lets them
shrink below the charts' configured width:

```python
html.Div(
    [
        html.Div(graph(left, fill_to_width=True), style={"flex": 1, "minWidth": 0}),
        html.Div(graph(right, fill_to_width=True), style={"flex": 1, "minWidth": 0}),
    ],
    style={"display": "flex", "gap": "16px"},
)
```

**Filling the height.** Give the card a height, and the chart follows it:

```python
html.Div(
    graph(anomaly_chart("Global"), fill_to_width=True, fill_to_height=True),
    className="card",
    style={"height": "60vh"},
)
```

**Click events.** CanvasXpress events run in the browser, in JavaScript; they do not call back to
Python:

```python
from canvasxpress.js.collection import CXEvents
from canvasxpress.js.function import CXEvent

events = CXEvents(
    CXEvent(id="click", script="t.showInfoSpan(e, o.y.smps[0] + ': ' + o.y.data[0][0]);")
)
cx = CanvasXpress(render_to="anomaly", data=data, config=config, events=events)
```

**Downloads.** Offer the chart's definition as reproducible JSON with `dcc.Download`:

```python
from dash import State

from canvasxpress.plot import convert_to_reproducible_json

# Somewhere in the layout:
#     html.Button("Download chart", id="download-btn"), dcc.Download(id="download")


@callback(
    Output("download", "data"),
    Input("download-btn", "n_clicks"),
    State("region", "value"),
    prevent_initial_call=True,
)
def download(n_clicks, region):
    content = convert_to_reproducible_json(anomaly_chart(region))
    return dict(content=content, filename="chart.json")
```

**Development mode.** `app.run(debug=True)` reloads the app when you save a file and adds Dash's
developer tools, which show callback errors in the page.

**Deployment.** `app.run()` is Flask's development server. In production, expose the underlying Flask
app with `server = app.server` and serve it with a WSGI server, such as `gunicorn app:server`. See
Dash's [deployment guide](https://dash.plotly.com/deployment).

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `graph()` returns `None` in the layout, or raises "show() cannot identify the target context" | `graph()` was called before `Dash(...)`. With no app to find, it falls back to Streamlit, if installed, or fails. Create the app first, or use `CXElementFactory.render(cx)`. |
| A chart passed to `dcc.Graph` shows nothing | `dcc.Graph` only displays Plotly figures. Place the `graph(cx)` component in the layout itself. |
| "Duplicate component id found in the initial layout" (shown with `debug=True`) | Two charts share a `render_to`, or a chart shares an id with another component. Give each its own. |
| "CanvasXpress could not be loaded" in place of a chart | The browser cannot reach the CanvasXpress CDN. Allow it, or serve the library yourself and point `CanvasXpress.set_js_library_url()` and `set_css_library_url()` at your copy. |
| A filling chart stays narrow, or overflows, in a flex row | Flex items size to their content. Give the chart's container `flex: 1` and `min-width: 0`. |
| `fill_to_height` has no effect | The container takes its height from its content. Give it a height, such as `style={"height": "60vh"}`. |
| `AttributeError: ... has no attribute 'run_server'` | Dash 3 removed `app.run_server`. Use `app.run()`. |

## Learn more

- [CanvasXpress](https://www.canvasxpress.org): chart types and every configuration setting
- [Dash documentation](https://dash.plotly.com): layouts, callbacks and deployment
- [canvasxpress for Python](../../README.md): installation, the other frameworks, and the full API
- The `canvasxpress_charts` agent skill's `dash_skill.md`, for AI coding agents

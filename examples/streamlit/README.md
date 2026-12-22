# CanvasXpress in Streamlit

**Build an interactive climate dashboard in under 150 lines of Python.**

![A Warming World, built with Streamlit and CanvasXpress](screenshot.png)

This guide walks through [`app.py`](app.py), a Streamlit app that tells the story of NASA's global
temperature record since 1880 with two CanvasXpress charts: a set of *warming stripes*, one coloured stripe
per year, and a bar chart of each year's difference from the 1951-1980 average. A sidebar menu switches
between the globe and each hemisphere, and the charts and headline numbers follow.

Along the way it covers how CanvasXpress charts live inside a Streamlit app, how Streamlit's rerun model
shapes the code, how to lay charts out with Streamlit's containers, and how to make them follow the size
of their container.

- [What you need](#what-you-need)
- [Run the example](#run-the-example)
- [The data](#the-data)
- [Step 1: Load the data](#step-1-load-the-data)
- [Step 2: The warming stripes](#step-2-the-warming-stripes)
- [Step 3: Bars coloured by value](#step-3-bars-coloured-by-value)
- [Step 4: Lay out the page](#step-4-lay-out-the-page)
- [Step 5: Respond to the menu](#step-5-respond-to-the-menu)
- [Theme and styling](#theme-and-styling)
- [How it works](#how-it-works)
- [Going further](#going-further)
- [Troubleshooting](#troubleshooting)

## What you need

| | |
|---|---|
| Python | 3.8 or newer |
| Packages | `canvasxpress[streamlit]`, which brings Streamlit and pandas |
| Browser | Any current browser, with access to the CanvasXpress CDN |

```bash
pip install "canvasxpress[streamlit]"
```

The app's code is the same on every Python version, but how the charts are drawn depends on the
Streamlit release that pip installs. Recent Streamlit releases provide Custom Components v2
(`st.components.v2`), and canvasxpress uses it to draw charts directly in the app page. The last
Streamlit releases for Python 3.8 predate it, so there each chart is drawn in its own iframe instead.
See [In the page or in an iframe](#in-the-page-or-in-an-iframe) for what changes.

## Run the example

From a clone of the repository:

```bash
streamlit run examples/streamlit/app.py
```

Streamlit serves the app at <http://localhost:8501> and opens it in your browser. Pick a region in the
sidebar to redraw the page.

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
st.set_page_config(page_title="A Warming World", layout="wide")

DATA = Path(__file__).resolve().parent.parent / "data" / "global_temperature.csv"
REGIONS = ["Global", "Northern Hemisphere", "Southern Hemisphere"]


@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


df = load_data(DATA)
years = [f"{year} " for year in df["Year"]]
```

`st.set_page_config` comes first: `layout="wide"` lets the page use the whole window rather than a
narrow centred column, which suits a dashboard. Older Streamlit releases accept it only before any other
`st` call, so keep it at the top.

Streamlit runs the whole script again every time someone uses a control (more on that in
[Step 5](#step-5-respond-to-the-menu)). `@st.cache_data` keeps the CSV from being read on every run:
the first call reads the file, and later calls with the same `path` return a copy of the cached frame.
For data that changes, give the cache an expiry, such as `@st.cache_data(ttl=3600)`.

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

Both chart functions are plain Python that build a `CanvasXpress` object from a region name. Nothing in
them is specific to Streamlit, and the same two functions draw this dashboard in every other example in
this folder.

## Step 4: Lay out the page

A Streamlit app is a script: elements appear in the order the script creates them, inside whatever
container is open in a `with` block.

```python
with st.sidebar:
    region = st.radio("Region", REGIONS)
    st.divider()
    st.caption("About the data")
    st.markdown("Annual mean surface temperature, ... [NASA GISTEMP v4](https://data.giss.nasa.gov/gistemp/).")

st.html(HEADER)

for column, (label, value, note) in zip(st.columns(3), facts(region)):
    with column.container(border=True):
        st.metric(label, value)
        st.caption(note)

with st.container(border=True):
    graph(stripes_chart(region), fill_to_width=True, key="stripes")
with st.container(border=True):
    graph(anomaly_chart(region), fill_to_width=True, key="anomaly")
```

- **The sidebar.** `st.sidebar` is a container like any other; `st.radio` in it returns the selected
  region, `"Global"` until the user picks another.
- **The header.** Streamlit has no element for a coloured title band, so `HEADER` is a few lines of
  HTML and CSS passed to `st.html`, which puts it straight into the page. It also holds the palette
  strip under the title, built from `SPECTRUM`.
- **The headline numbers.** `st.columns(3)` makes three equal columns; in each, a bordered container
  holds an `st.metric` and an `st.caption`. `facts(region)` supplies the three label, value and note
  triples.
- **The charts.** `graph()` from `canvasxpress.plot` sees that it is running in a Streamlit app and
  draws the chart at that point in the page, here inside a bordered `st.container`.

`fill_to_width=True` makes each chart span the width of its container and redraw when that width
changes: when the window is resized, and also when the sidebar is opened or closed, which changes the
page's width without resizing the window. The configured `width` applies only until the container is
measured; the `height` stays as configured.

`key` gives each chart a stable identity across reruns; [Step 5](#step-5-respond-to-the-menu) explains
why that matters.

## Step 5: Respond to the menu

There is no callback in this app. That is the Streamlit model: **every interaction reruns the script
from top to bottom**, and widgets return their current value. When the user picks "Southern
Hemisphere", Streamlit runs `app.py` again, `st.radio` returns `"Southern Hemisphere"`, and every line
below it uses the new region:

```python
region = st.radio("Region", REGIONS)          # the new choice
...
facts(region)                                 # new headline numbers
graph(stripes_chart(region), fill_to_width=True, key="stripes")
graph(anomaly_chart(region), fill_to_width=True, key="anomaly")
```

Streamlit then compares the new run's elements with those on screen and updates only what changed.

The chart keys decide what "the same chart" means between runs. Streamlit identifies a keyless element
by its parameters, and a chart's parameters are its data, so a chart for another region would be a new
element that replaces the old one. With `key="stripes"`, Streamlit knows it is the same element with
new data: the CanvasXpress component destroys the previous chart and draws the new one in the same
place, keeping the fill settings. Keys must be unique within the app; give
each chart its own.

Re-running the script is cheap here because the data is cached (Step 1) and the charts are small. For
heavy charts, cache the work that produces their data, or isolate a section with `@st.fragment` so that
its widgets rerun only that section.

## Theme and styling

Colours and spacing come from [`.streamlit/config.toml`](.streamlit/config.toml), next to `app.py`:

```toml
[theme]
base = "light"
primaryColor = "#2166ac"        # the radio button and links: blue from the palette
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f5f7fa"
textColor = "#1f2933"
paddingTop = "1rem"             # less space above the header

[theme.sidebar]
backgroundColor = "#f5f7fa"
```

Streamlit reads a `.streamlit/config.toml` next to the app's script as well as one in the directory
you run from, so the theme applies however the app is started. The file also sets
`client.toolbarMode = "minimal"`, which hides the toolbar menu; set it to `"auto"` to get the
developer options back.

One rule in `HEADER`'s `<style>` block colours the metric values the deep red of the palette, a detail
the theme cannot set. Streamlit's own `data-testid` attributes, such as `stMetricValue`, are the most
stable hooks for CSS like this, but they are not a public API, so keep such rules few.

The charts keep their own look: CanvasXpress draws on a white background with its own fonts, so a
white page background lets them sit flush in their containers.

## How it works

### Reruns and caching

Streamlit's server runs the script in a fresh pass for every interaction, for each browser session.
Module-level code runs every time, so anything slow belongs behind `@st.cache_data` (for data such as
DataFrames) or `@st.cache_resource` (for shared objects such as database connections). Building a
`CanvasXpress` object is fast and need not be cached. Values that must survive reruns, such as a
running count, go in `st.session_state`.

### In the page or in an iframe

`graph()` hands the chart to `canvasxpress.render.streamlit.plot()`, which picks a strategy based on
the installed Streamlit:

| | Custom Components v2 (recent Streamlit) | Iframe (older Streamlit, including Python 3.8) |
|---|---|---|
| Where the chart is drawn | In the app's own page | In an `st.components.v1.html` iframe per chart |
| CanvasXpress library | Loaded once, on demand, and shared by every chart | Loaded by each iframe |
| `fill_to_width` | Follows the container | Follows the container |
| `fill_to_height` | Follows a container with a set height | Not available: an iframe has a fixed height |
| `key` | Keeps the chart's identity across reruns | Ignored |
| Broadcasting | Charts with the same data share selections | Charts are isolated from each other |

Your code does not change between the two. In the page, the chart's `<canvas>` sits in the app's DOM,
so CanvasXpress menus, tooltips and full-screen views behave as on any web page. In an iframe, the
chart's frame is sized to the chart plus a small margin.

### Broadcasting

Drawn in the page, charts built from the same data [broadcast](https://www.canvasxpress.org) to each
other: select points in one and the matching points highlight in the others. The two charts in this app
arrange the data differently (years as variables in one, as samples in the other), so they do not
broadcast. To link two views, give them the same `data` and change only the `config`.

### Element IDs

`render_to` becomes the chart's element ID in the page. Give each chart its own, or leave it out for a
generated one. If two charts end up with the same `render_to`, both still draw, but the second gets a
suffixed ID (such as `stripes_1`), and JavaScript that looks up `stripes` reaches only the first. The
`render_to` ID and the Streamlit `key` are separate: one names the chart in the browser, the other
identifies the element to Streamlit.

### Filling the container

With `fill_to_width` or `fill_to_height`, a small script that ships with canvasxpress watches the
chart's container and, after a short pause, redraws the chart at the new size. It is separate from the
CanvasXpress `resizable` setting, which lets the user resize a chart by dragging it. Most Streamlit
containers take their height from their content, so `fill_to_height` needs one with a set height, such
as `st.container(height=500)`.

## Going further

**Side by side.** Charts in columns fill their own column:

```python
left, right = st.columns(2)
with left:
    graph(stripes_chart(region), fill_to_width=True, key="stripes")
with right:
    graph(anomaly_chart(region), fill_to_width=True, key="anomaly")
```

**A chart that fills a fixed-height panel:**

```python
with st.container(height=500, border=True):
    graph(anomaly_chart(region), fill_to_width=True, fill_to_height=True, key="anomaly")
```

**Tabs.** Put each view in its own tab; every tab's content is built on each run:

```python
stripes_tab, bars_tab = st.tabs(["Stripes", "Bars"])
with stripes_tab:
    graph(stripes_chart(region), fill_to_width=True, key="stripes")
with bars_tab:
    graph(anomaly_chart(region), fill_to_width=True, key="anomaly")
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

Event scripts run in the app page, so never build them from user input.

**Downloads.** Offer the chart's definition as reproducible JSON:

```python
from canvasxpress.plot import convert_to_reproducible_json

st.download_button(
    "Download chart",
    data=convert_to_reproducible_json(anomaly_chart(region)),
    file_name="chart.json",
    mime="application/json",
)
```

**Tests.** Streamlit's `AppTest` runs the script without a browser, which catches errors in the app's
Python:

```python
from streamlit.testing.v1 import AppTest


def test_app_runs():
    # The path is relative to this test file.
    at = AppTest.from_file("app.py", default_timeout=60).run()
    assert not at.exception
    at.sidebar.radio[0].set_value("Southern Hemisphere").run()
    assert not at.exception
```

**Deployment.** `streamlit run` takes server options such as `--server.port` and
`--server.address`, which can also go in `config.toml`. See Streamlit's
[deployment guide](https://docs.streamlit.io/deploy). Deploy with access to the CanvasXpress CDN, or
serve the library yourself (see Troubleshooting).

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| "CanvasXpress could not be loaded" in place of a chart | The browser cannot reach the CanvasXpress CDN. Allow it, or serve the library yourself and point `CanvasXpress.set_js_library_url()` and `set_css_library_url()` at your copy. |
| Charts appear in iframes and `fill_to_height` does nothing | The installed Streamlit predates Custom Components v2, as on Python 3.8. Upgrade Streamlit on a newer Python, or keep to `fill_to_width`. |
| `StreamlitDuplicateElementKey` | Two elements share a `key`. Give each chart its own. |
| A chart is replaced rather than updated when a control changes | The chart has no `key`, so each new dataset makes a new element. Pass `key=`. |
| `fill_to_height` has no effect | The container takes its height from its content. Use `st.container(height=...)`. |
| The first page load is slow | The first run imports pandas, Streamlit and canvasxpress in the server. Later runs and sessions reuse them. |
| The theme is not applied | The Streamlit release does not read `config.toml` next to the script. Run from `examples/streamlit`, or copy its `.streamlit` folder to the directory you run from. |

## Learn more

- [CanvasXpress](https://www.canvasxpress.org): chart types and every configuration setting
- [Streamlit documentation](https://docs.streamlit.io): concepts, API reference and deployment
- [canvasxpress for Python](../../README.md): installation, the other frameworks, and the full API
- The `canvasxpress_charts` agent skill's `streamlit_skill.md`, for AI coding agents

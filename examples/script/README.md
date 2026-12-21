# CanvasXpress from a Python script

**Open interactive charts in your browser from any script or console, no web framework required.**

![A Warming World, opened in the browser from a plain Python script](screenshot.png)

This guide walks through [`app.py`](app.py), a plain Python script that tells the story of NASA's global
temperature record since 1880. It prints a region's headline numbers in the terminal and opens two
CanvasXpress charts in your default browser, as one page that fills the window: a set of *warming stripes*,
one coloured stripe per year, and a bar chart of each year's difference from the 1951-1980 average.

Along the way it covers the package's browser renderer, where its pages are saved, how to arrange and size
charts on a page, and how to save a standalone HTML file to share.

- [What you need](#what-you-need)
- [Run the example](#run-the-example)
- [The data](#the-data)
- [Step 1: Load the data and define the charts](#step-1-load-the-data-and-define-the-charts)
- [Step 2: Read the command line](#step-2-read-the-command-line)
- [Step 3: Open the charts in the browser](#step-3-open-the-charts-in-the-browser)
- [Step 4: Save a page to share](#step-4-save-a-page-to-share)
- [How it works](#how-it-works)
- [Going further](#going-further)
- [Troubleshooting](#troubleshooting)
- [Learn more](#learn-more)

## What you need

| | |
|---|---|
| Python | **3.8 or newer** |
| Packages | `canvasxpress`, which brings pandas |
| Browser | A default browser on the same machine, with access to the CanvasXpress CDN |

```bash
pip install canvasxpress
```

No framework extra is needed: the browser renderer is part of the core package.

## Run the example

From a clone of the repository:

```bash
python examples/script/app.py                          # the globe
python examples/script/app.py "Northern Hemisphere"    # or a hemisphere
python examples/script/app.py --output warming.html    # save a page instead of opening it
```

The script prints the headline numbers, then opens the charts in a new browser window:

```text
A Warming World: Global
  Warmest year          2024  +1.28 °C
  Last 10 years     +1.01 °C  average difference
  Since 1880-1909   +1.27 °C  of warming
Opened C:\Users\you\AppData\Local\Temp\canvasxpress-python-you\stripes_anomaly.html
```

Resize the window and both charts follow it. `python examples/script/app.py --help` lists the options;
`--no-browser` saves the page to `examples/script/.capture/warming.html`, which the screenshot tool uses.

## The data

[`examples/data/global_temperature.csv`](../data/global_temperature.csv) holds the annual mean surface
temperature anomaly from NASA's [GISTEMP v4](https://data.giss.nasa.gov/gistemp/) analysis, from 1880 to
the last complete year, for the globe and each hemisphere. An *anomaly* is the difference from a baseline,
here the 1951-1980 average, in degrees Celsius:

```text
Year,Global,Northern Hemisphere,Southern Hemisphere
1880,-0.17,-0.30,-0.04
...
2024,1.28,1.65,0.92
```

Every example reads this snapshot, so they run offline and look the same each time.
[`refresh_data.py`](../data/refresh_data.py) brings it up to date. See the
[data notes](../data/README.md) for the source and citation.

## Step 1: Load the data and define the charts

The script shares its chart code with the other examples: `stripes_chart(region)` builds the warming
stripes as a one-row heatmap, `anomaly_chart(region)` the bar chart coloured by value, and `facts(region)`
the three headline numbers. The [NiceGUI guide](../nicegui/README.md#step-2-the-warming-stripes) explains
each setting. In short:

```python
df = pd.read_csv(DATA)
# Years as text: CanvasXpress reads numeric sample names as numbers and labels
# the axis from them, starting a year early.
years = [f"{year} " for year in df["Year"]]


def stripes_chart(region: str) -> CanvasXpress:
    return CanvasXpress(
        render_to="stripes",
        data={"y": {"vars": years, "smps": [region], "data": [[v] for v in df[region]]}},
        config={"graphType": "Heatmap", "colorSpectrum": SPECTRUM, ...},
        width=1000,
        height=200,
    )
```

A `CanvasXpress` object only *describes* a chart: its data, configuration and size. Nothing is drawn until
a renderer turns it into HTML and JavaScript for a browser. Each chart has its own `render_to` ID, which
becomes its element ID on the page and names the page's file.

## Step 2: Read the command line

```python
parser = argparse.ArgumentParser(
    description="NASA's global temperature record as warming stripes and bars."
)
parser.add_argument(
    "region", nargs="?", default="Global", choices=REGIONS, help="default: Global"
)
parser.add_argument(
    "--output", type=Path, help="save the page to this file instead of opening it"
)
args = parser.parse_args()

print(f"A Warming World: {args.region}")
for label, value, note in facts(args.region):
    print(f"  {label:<16} {value:>9}  {note}")
```

`choices=REGIONS` validates the region: `python examples/script/app.py Mars` stops with the list of valid
regions. The headline numbers go to the terminal, where a script's text output belongs; the charts go to
the browser.

## Step 3: Open the charts in the browser

```python
from canvasxpress.render.popup import CXBrowserPopup

charts = [stripes_chart(args.region), anomaly_chart(args.region)]
page = CXBrowserPopup(*charts).render(columns=1, fill_to_width=True, fill_to_height=True)
```

`CXBrowserPopup` is the package's browser renderer. It takes any number of charts, writes them to one
HTML page, opens the page in a new window of the default browser with Python's `webbrowser` module, and
returns the page's path.

| Option of `render()` | Effect |
|---|---|
| `columns` | Charts per row, in the order given; `1` stacks them. Default `1` |
| `fill_to_width` | The charts share the window's width, and redraw when it is resized |
| `fill_to_height` | The charts share the window's height, and redraw when it is resized |

In a browser window **both** fill options work, because the page itself is given the window's height. A
filled dimension is shared equally: with two charts stacked, each gets half of the window's height, which
is why the stripes here are taller than their configured 200 pixels. Leave both options off to draw each
chart at its configured `width` and `height`.

For a single chart, `show_in_browser()` is the shortest route:

```python
from canvasxpress.plot import show_in_browser

show_in_browser(stripes_chart("Global"))
```

It is `CXBrowserPopup(chart).render()` with the default options: one chart, at its configured size.

## Step 4: Save a page to share

The browser renderer's page lives in a temporary folder. To keep a page, build it with `CXHtmlDocument`,
the HTML layer every renderer uses, and write it where you like:

```python
from canvasxpress.render.context import CXHtmlDocument, write_html_file

document = CXHtmlDocument(
    charts,
    columns=1,
    fill_to_width=True,
    fill_to_height=True,
    title=f"A Warming World: {args.region}",
)
write_html_file(document.page(), output)
```

`page()` returns a complete, standalone HTML page: the chart canvases, the scripts that draw them, and
`<link>` and `<script>` tags that load CanvasXpress. Open it in any browser, attach it to an email or
publish it on a web server; the only thing it needs is access to the CanvasXpress CDN. Unlike
`CXBrowserPopup`, `CXHtmlDocument` also takes the page's `title`, the text of the browser tab, which is
otherwise `CanvasXpress`.

`CXHtmlDocument` offers the parts of a page too, for building your own: `fragment()` returns the charts as
HTML to embed in a page of yours, and `layout_html()` and `loader_js()` the canvases and the JavaScript
separately.

## How it works

- **Where pages are saved.** `CXBrowserPopup` writes its page to a `canvasxpress-python-<user>` folder in
  the system temporary directory, such as `/tmp/canvasxpress-python-you/` on Linux or
  `%TEMP%\canvasxpress-python-you\` on Windows, and never into the package. The folder is private to you.
  `canvasxpress.render.context.temp_directory()` returns its path.
- **File names.** A page is named after its charts' `render_to` IDs in order, joined by `_`: this page is
  `stripes_anomaly.html`, and a chart without an ID is `anonymous`. Showing the same charts again replaces
  the page, so files do not pile up, and the browser can still reload it after the script has ended.
- **The library.** The page loads the CanvasXpress library and stylesheet from
  `CanvasXpress.js_library_url()` and `css_library_url()`, the CanvasXpress CDN by default.
- **Unique IDs.** Charts passed together that share a `render_to` ID are given unique IDs on the page; the
  `CanvasXpress` objects you pass are not changed.
- **Filling the window.** With `fill_to_width` or `fill_to_height`, a small script watches each chart's
  cell of the page's grid and redraws the chart at the new size after a short pause. This is a
  canvasxpress-python feature, separate from the CanvasXpress `resizable` setting, which lets a reader
  resize a chart by dragging it.
- **`graph()` in a script.** `graph()` chooses a renderer from the framework app that is running, and a
  plain script runs none, so it raises an error that says so (an installed but idle framework, such as
  Streamlit, is never chosen). Use `CXBrowserPopup` or `show_in_browser()` in scripts, or set the
  environment variable `CANVASXPRESS_TARGET_CONTEXT=browser`, which makes
  `graph(cx, fill_to_width=True)` open the browser.

## Going further

**Side by side.** `columns=2` puts the charts in a row; with `fill_to_width` they share the width equally:

```python
north = stripes_chart("Northern Hemisphere")
north.render_to = "stripes_north"
south = stripes_chart("Southern Hemisphere")
south.render_to = "stripes_south"

CXBrowserPopup(north, south).render(columns=2, fill_to_width=True)
```

**An interactive console.** The same calls work line by line in `python` or IPython in a terminal. Each
call opens a window; calling it again for the same charts replaces their page, so reload the window.

**Images.** `convert_to_image()` from `canvasxpress.plot` returns a chart as PNG or SVG bytes, for slides
and documents:

```python
from canvasxpress.plot import convert_to_image

png = convert_to_image(anomaly_chart("Global"), "png")  # bytes, or None if it failed
if png:
    Path("anomaly.png").write_bytes(png)
```

It renders the chart with the `canvasxpress-cli` Node.js tool, so it needs Node.js and `npm` on the `PATH`;
on first use it runs `npm install canvasxpress-cli --save`, which adds `node_modules` (and a
`package.json`) to the current directory. It currently does not work on Windows, where `npm` is `npm.cmd`
and the command line is quoted for POSIX shells; use macOS, Linux or WSL, or save the chart from the
toolbar of the page in the browser instead.

**Reproducible JSON.** `convert_to_reproducible_json(cx)` captures a chart's data and configuration as
JSON, and `convert_from_reproducible_json()` turns it back into a `CanvasXpress` object.

**Offline.** Download the CanvasXpress library and stylesheet and point
`CanvasXpress.set_js_library_url()` and `set_css_library_url()` at your copies before building the page.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Nothing opens | `webbrowser` found no browser, as on a server without a desktop. Save the page with `--output` (or `CXHtmlDocument(...).page()`) and open it elsewhere. The printed path shows where the page is. |
| A blank page | The browser cannot reach the CanvasXpress CDN; the browser console reports the failed script. Allow it, or serve the library yourself (see Offline above). |
| `graph()` raises "graph() cannot identify the target context" | A plain script runs no framework app for `graph()` to draw in. Use `CXBrowserPopup` or `show_in_browser()`, or set `CANVASXPRESS_TARGET_CONTEXT=browser`. |
| `convert_to_image()` returns `None`, or fails on Windows | Node.js or `npm` is missing, the `canvasxpress-cli` install failed, or the script runs on Windows. See Images above. |
| `argument region: invalid choice` | The region must be one of `Global`, `Northern Hemisphere` or `Southern Hemisphere`; quote names with spaces. |

## Learn more

- [CanvasXpress](https://www.canvasxpress.org): chart types and every configuration setting
- [canvasxpress for Python](../../README.md): installation, the frameworks, and the full API
- The [Jupyter example](../jupyter/README.md): the same story as a notebook
- The `canvasxpress_charts` agent skill, for AI coding agents

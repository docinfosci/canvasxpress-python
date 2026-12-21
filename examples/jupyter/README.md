# CanvasXpress in Jupyter

**Tell a data story in a notebook, with interactive charts in the cell outputs.**

![A Warming World in a Jupyter notebook, with CanvasXpress charts](screenshot.png)

This guide walks through [`warming.ipynb`](warming.ipynb), a notebook that tells the story of NASA's global
temperature record since 1880 with two CanvasXpress charts: a set of *warming stripes*, one coloured stripe
per year, and a bar chart of each year's difference from the 1951-1980 average. It finishes with the two
hemispheres side by side. The screenshot shows the notebook's title and the two cells that draw the global
charts.

Along the way it covers how CanvasXpress charts render in a notebook, how to size them to the output area,
how to place several in one output, and how to share the finished notebook as a web page.

- [What you need](#what-you-need)
- [Run the notebook](#run-the-notebook)
- [The data](#the-data)
- [Walkthrough](#walkthrough)
- [How charts render in a notebook](#how-charts-render-in-a-notebook)
- [Sharing the notebook](#sharing-the-notebook)
- [Going further](#going-further)
- [Troubleshooting](#troubleshooting)
- [Learn more](#learn-more)

## What you need

| | |
|---|---|
| Python | **3.8 or newer** |
| Packages | `canvasxpress[jupyter]`, which brings Jupyter, IPython and pandas |
| Browser | Any current browser, with access to the CanvasXpress CDN |

```bash
pip install "canvasxpress[jupyter]"
```

## Run the notebook

From a clone of the repository, open the notebook in any Jupyter frontend and choose **Run All**:

```bash
jupyter lab examples/jupyter/warming.ipynb        # JupyterLab
jupyter notebook examples/jupyter/warming.ipynb   # Jupyter Notebook
```

In VS Code, open `warming.ipynb`, pick a Python interpreter with the packages above as the kernel, and
choose **Run All**.

The notebook is committed **with its outputs cleared**. A notebook's outputs embed every chart's data and
the JavaScript that draws it, so committing them would bloat the diffs and go stale whenever the data is
refreshed; and Jupyter does not run JavaScript in outputs it did not produce itself (see
[Troubleshooting](#troubleshooting)), so saved chart outputs would show blank for anyone else anyway.
Running the notebook produces them in a few seconds.

To run it without a notebook server, [`build_page.py`](build_page.py) executes it in a fresh kernel and
saves the result as a web page, `examples/jupyter/.capture/warming.html`:

```bash
python examples/jupyter/build_page.py
```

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

## Walkthrough

The notebook alternates short explanations with code cells. Each step below is one or two cells.

### Setup

```python
from pathlib import Path

import pandas as pd
from IPython.display import display

from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph
from canvasxpress.render.jupyter import CXNoteBook
```

`CanvasXpress` defines a chart: its data, its configuration and its size. `graph()` draws one in whatever
environment it runs in; in a notebook kernel it detects Jupyter and draws the chart in the cell's output.
`CXNoteBook` is the notebook renderer that `graph()` uses, called directly to put two charts in one output.

### Load the data

```python
DATA = Path("..") / "data" / "global_temperature.csv"
REGIONS = ["Global", "Northern Hemisphere", "Southern Hemisphere"]

df = pd.read_csv(DATA)
# Years as text: CanvasXpress reads numeric sample names as numbers and labels
# the axis from them, starting a year early.
years = [f"{year} " for year in df["Year"]]

df.tail()
```

Jupyter starts a notebook's kernel in the notebook's own folder, so the path is relative to
`examples/jupyter/`. The years become the charts' labels; they are kept as text, with a trailing space,
because CanvasXpress treats sample names that look like numbers as numbers, and its axis labels then
start a year early.

### The headline numbers

`facts()` returns three numbers for a region: its warmest year, the average of the last ten years, and how
much warmer that is than 1880-1909. The cell ends with a DataFrame, which Jupyter displays as a table:

```python
pd.DataFrame(
    {region: [value for _, value, _ in facts(region)] for region in REGIONS},
    index=[label for label, _, _ in facts("Global")],
)
```

| | Global | Northern Hemisphere | Southern Hemisphere |
|---|---|---|---|
| Warmest year | 2024 | 2024 | 2024 |
| Last 10 years | +1.01 °C | +1.29 °C | +0.73 °C |
| Since 1880-1909 | +1.27 °C | +1.62 °C | +0.93 °C |

### The warming stripes

Warming stripes, devised by climate scientist Ed Hawkins, drop the axes and numbers and keep only colour:
each year is a vertical stripe, blue for cooler and red for warmer. In CanvasXpress this is a one-row
heatmap:

```python
def stripes_chart(region: str) -> CanvasXpress:
    """One stripe per year, coloured by how warm the year was."""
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
`smps` its columns, and `data` holds one list per row. A heatmap draws `vars` across and `smps` down, so
each year is a variable with a single value, and the region is the only sample. `SPECTRUM` is ColorBrewer's
red-blue diverging palette, defined in the same cell, and `colorSpectrum` maps the lowest value to its
first colour and the highest to its last. The other settings remove everything but the colour: cell
outlines, labels and the colour key.

The next cell draws it:

```python
graph(stripes_chart("Global"), fill_to_width=True)
```

### Bars coloured by value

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

```python
graph(anomaly_chart("Global"), fill_to_width=True)
```

Here the years are the samples, so the bars run left to right. `x` holds metadata about the samples, one
list per property in sample order; `colorBy` names a property to colour by, and a numeric property is
mapped onto `colorSpectrum`, so the bars and the stripes share one colour scale. `smpLabelInterval: 10`
labels every tenth year.

### North and south

```python
north = stripes_chart("Northern Hemisphere")
north.render_to = "stripes_north"
south = stripes_chart("Southern Hemisphere")
south.render_to = "stripes_south"

display(*CXNoteBook(north, south).render(columns=2, fill_to_width=True))
```

`CXNoteBook` takes any number of charts and arranges them in a grid with `columns` charts per row.
`render()` returns IPython display objects rather than displaying them, so they are passed to `display()`.
With `fill_to_width=True` the two charts share the output area's width equally. The copies of the stripes
get their own `render_to` IDs first: the global stripes earlier in the notebook already use `stripes`, and
IDs must be unique across the whole notebook page (see [IDs](#how-charts-render-in-a-notebook)).

## How charts render in a notebook

- **HTML and JavaScript outputs.** `graph()` in a notebook displays two outputs: an HTML output holding the
  chart's `<canvas>`, and a JavaScript output that creates the chart in it. JupyterLab and Notebook 7 do not
  run scripts inside HTML outputs, but they do run JavaScript outputs, which is why the two are separate.
  Charts are drawn in the notebook page itself, not in iframes.
- **The library loads once.** The JavaScript output carries a small loader that fetches the CanvasXpress
  library and stylesheet from `CanvasXpress.js_library_url()` and `css_library_url()` (the CanvasXpress CDN
  by default) the first time a chart needs them, and reuses them for every later chart on the page.
  Nothing is installed into Jupyter, and there is no extension to enable.
- **A bare `CanvasXpress` object draws itself.** A `CanvasXpress` object that is the last expression of a
  cell renders through its IPython display hook, with the same HTML and JavaScript:

  ```python
  stripes_chart("Global")   # drawn at its configured 1000 x 200 pixels
  ```

  Use `graph()`, or `CXNoteBook(...).render()`, for the options: `fill_to_width`, `fill_to_height`,
  `columns`, `output_file` and `debug`. Unlike a bare expression, `graph()` can be called anywhere in a
  cell, any number of times.
- **`fill_to_width` follows the output area.** The chart takes the output area's width, and redraws, after
  a short pause, whenever that width changes: when the window is resized, or a side panel opens. Its
  configured `width` applies only until the output area is measured. This is a canvasxpress-python feature,
  separate from the CanvasXpress `resizable` setting, which lets a reader resize a chart by dragging it.
- **`fill_to_height` has no effect in a notebook.** An output area takes its height from its content, so
  it has no height of its own for a chart to fill, and the chart keeps its configured `height`. Choose the
  height you want in the `CanvasXpress(...)` call. `fill_to_height` does apply to a page saved with
  `output_file`, which fills the browser window.
- **IDs.** `render_to` becomes the canvas's element ID. All of a notebook's outputs share one page, so give
  every chart in a notebook its own ID, or leave `render_to` out for a generated one. Charts passed to
  one `CXNoteBook` that share an ID are given unique ones automatically, but charts in *different*
  outputs are not: the second is drawn over the first chart's canvas, and its own output stays empty.
  Running the same cell again is fine, as its old output is replaced.
- **Detection.** `graph()` recognises a Jupyter kernel (IPython's `ZMQInteractiveShell`). In a terminal
  IPython session there is no page to draw in; use the browser renderer instead, as in the
  [script example](../script/README.md).

## Sharing the notebook

**As a web page.** nbconvert keeps the HTML and JavaScript outputs, so the exported page draws the same
interactive charts. Execute and export in one step:

```bash
jupyter nbconvert --to html --execute examples/jupyter/warming.ipynb
```

This writes `warming.html` next to the notebook. Add `--no-input` for a report without the code.
[`build_page.py`](build_page.py) does the same from Python, with nbclient and nbconvert's `HTMLExporter`,
which is a pattern to copy for scheduled reports. The page needs network access to the CanvasXpress CDN
when it is opened, unless you serve the library yourself (see [Troubleshooting](#troubleshooting)).

**Just the charts.** `output_file` saves a standalone page of the charts as well as displaying them; a
folder saves it as `<render_to names>.html`, such as `stripes_north_stripes_south.html`:

```python
display(*CXNoteBook(north, south).render(columns=2, fill_to_width=True, output_file="hemispheres.html"))
```

**Quarto.** [Quarto](https://quarto.org) can also publish the notebook as an HTML document
(`quarto render warming.ipynb --execute`). This example's build does not exercise Quarto, so check that the
charts draw in the result.

**Not GitHub's preview.** GitHub's notebook viewer, like other static viewers, does not run JavaScript, so
charts are blank there. Share the exported page instead.

## Going further

**A region picker.** With a running kernel, [ipywidgets](https://ipywidgets.readthedocs.io) can redraw the
charts from a dropdown. `interact` displays the function's outputs, `graph()` included, in an output widget
that it clears before each call. This is a sketch for a live notebook; the example's build does not
exercise it:

```python
import ipywidgets as widgets


def show(region):
    graph(stripes_chart(region), fill_to_width=True)
    graph(anomaly_chart(region), fill_to_width=True)


widgets.interact(show, region=widgets.Dropdown(options=REGIONS, value="Global"))
```

Widgets need a live kernel, so they do nothing in an exported page; that is why the notebook itself uses
plain cells. Without widgets, change `"Global"` in a chart cell and run it again.

**Click events.** CanvasXpress events run in the browser, in JavaScript:

```python
from canvasxpress.js.collection import CXEvents
from canvasxpress.js.function import CXEvent

events = CXEvents(
    CXEvent(id="click", script="t.showInfoSpan(e, o.y.smps[0] + ': ' + o.y.data[0][0]);")
)
cx = CanvasXpress(render_to="anomaly", data=data, config=config, events=events)
```

**See the generated page.** `graph(cx, debug=True)` shows the HTML page for the chart as formatted code
instead of drawing it.

**Reproducible JSON.** `convert_to_reproducible_json(cx)` from `canvasxpress.plot` captures a chart's data
and configuration as JSON, and `convert_from_reproducible_json()` turns it back into a `CanvasXpress`
object, for saving chart definitions alongside a notebook.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| An empty output where a chart should be | The browser cannot reach the CanvasXpress CDN; the browser console reports "CanvasXpress could not be loaded". Allow it, or serve the library yourself and point `CanvasXpress.set_js_library_url()` and `set_css_library_url()` at your copy. |
| Charts are blank after reopening a saved notebook | Jupyter does not run JavaScript in outputs of a notebook it does not trust, such as one saved by someone else. Run the cells again, or trust the notebook (`jupyter trust warming.ipynb`). |
| A chart appears in an earlier cell's output, and its own output is empty | Two charts in different outputs share a `render_to` ID. Give each its own. |
| `FileNotFoundError` for `global_temperature.csv` | The kernel is not running in `examples/jupyter/`, as happens when a frontend starts kernels in another folder. Change `DATA` to an absolute path, or start Jupyter from the notebook's folder. |
| `graph()` raises "graph() cannot identify the target context" | The code is not running in a Jupyter kernel. In a script or terminal, use `show_in_browser()` or `CXBrowserPopup`; to force notebook output, set the environment variable `CANVASXPRESS_TARGET_CONTEXT=jupyter`. |
| The chart is not as tall as the output area allows | `fill_to_height` has no effect in a notebook. Set the `height` you want on the `CanvasXpress` object. |
| Charts are blank on GitHub or in another notebook viewer | Static viewers do not run JavaScript. Share an nbconvert HTML export. |

## Learn more

- [CanvasXpress](https://www.canvasxpress.org): chart types and every configuration setting
- [JupyterLab documentation](https://jupyterlab.readthedocs.io) and
  [nbconvert](https://nbconvert.readthedocs.io), for exporting notebooks
- [canvasxpress for Python](../../README.md): installation, the other frameworks, and the full API
- The [script example](../script/README.md): the same charts from a plain Python script
- The `canvasxpress_notebooks` agent skill, and the `canvasxpress_charts` skill's `jupyter_skill.md`, for
  AI coding agents

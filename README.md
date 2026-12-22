<div align="left">

<h1><a href="https://www.canvasxpress.org"><img src="https://raw.githubusercontent.com/docinfosci/canvasxpress-python/main/readme/images/hexagon.png" width="48" style="margin:0 8px 0 0; vertical-align:bottom"> CanvasXpress for Python</a></h1>

</div>

**CanvasXpress** is a comprehensive visualization library developed by Dr. Isaac Neuhaus for bioinformatics and systems biology analysis at Bristol-Myers Squibb. It supports more than 30 chart types to display scientific and non-scientific data, with a sophisticated user interface for exploring complex datasets, reproducible research auditing, and broadcasting capabilities to synchronize data points across plots.

## Project Status

[![Release](https://img.shields.io/pypi/v/canvasxpress.svg?style=flat-square)](https://pypi.org/project/canvasxpress)
[![Python 3.8+](https://img.shields.io/pypi/pyversions/canvasxpress.svg?style=flat-square)](https://pypi.org/project/canvasxpress)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](https://opensource.org/licenses/MIT)
[![Coverage](https://coveralls.io/repos/github/docinfosci/canvasxpress-python/badge.svg?style=flat-square&branch=main)](https://coveralls.io/github/docinfosci/canvasxpress-python?branch=main)

[![Dash](https://img.shields.io/badge/Dash-000?style=flat-square)](https://dash.plotly.com/)
[![Shiny](https://img.shields.io/badge/Shiny-1A5FB4?style=flat-square)](https://shiny.posit.co/py/)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square)](https://streamlit.io/)
[![NiceGUI](https://img.shields.io/badge/NiceGUI-5898D4?style=flat-square)](https://nicegui.io/)
[![Jupyter](https://img.shields.io/badge/Jupyter-F37626?style=flat-square)](https://jupyter.org/)
[![Flask](https://img.shields.io/badge/Flask-000?style=flat-square)](https://flask.palletsprojects.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square)](https://fastapi.tiangolo.com/)
[![RStudio](https://img.shields.io/badge/RStudio-75AADB?style=flat-square)](https://posit.co/)
[![Browser](https://img.shields.io/badge/Browser-4285F4?style=flat-square)](https://en.wikipedia.org/wiki/Web_browser)

[![Claude](https://img.shields.io/badge/Claude-000?style=flat-square)](https://www.anthropic.com/)
[![Qwen](https://img.shields.io/badge/Qwen-000?style=flat-square)](https://tongyi.aliyun.com/qwen/)
[![OpenCode](https://img.shields.io/badge/OpenCode-000?style=flat-square)](https://opencode.ai/)
[![OpenAI](https://img.shields.io/badge/OpenAI-000?style=flat-square)](https://chatgpt.com/)
[![Cursor](https://img.shields.io/badge/Cursor-000?style=flat-square)](https://cursor.com/)
[![Gemini](https://img.shields.io/badge/Gemini-4285F4?style=flat-square)](https://gemini.google.com/)

[![JSON](https://img.shields.io/badge/JSON-000?style=flat-square)](https://www.json.org/)
[![PNG](https://img.shields.io/badge/PNG-6992B1?style=flat-square)](https://en.wikipedia.org/wiki/PNG)
[![SVG](https://img.shields.io/badge/SVG-FFB13B?style=flat-square)](https://en.wikipedia.org/wiki/Scalable_Vector_Graphics)
[![HTML](https://img.shields.io/badge/HTML-E34F26?style=flat-square)](https://en.wikipedia.org/wiki/HTML)

## Authors & Contributors

| Role | Name |
|---|---|
| **Platform Designer & Package Development Lead** | [Dr. Isaac Neuhaus](https://www.linkedin.com/in/isaac-neuhaus-3b3ab5/) |
| **Python Package Author & Maintainer** | [Dr. Todd C. Brett](https://www.linkedin.com/in/toddbrett/) |
| **R Package Author & Maintainer** | [Dr. Constance M. Brett](https://www.linkedin.com/in/conniebprofile/) |
| **Contributors** | Dr. Jennifer Walker · Eng. Mennahtullah Mabrouk · Eng. Mohamed Ali |
| **AI Agents** | Made with ❤️ by People and a little help from Qwen and Claude. |

### Quick Start

Create your first chart in five lines:

```python
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import show_in_browser

chart = CanvasXpress(
    data={"y": {"data": [[10, 20, 30]], "vars": ["A"]}},
    config={"graphType": "Bar"}
)
show_in_browser(chart)
```

In Jupyter, Dash, Shiny, Streamlit, and NiceGUI use `graph(chart)` from `canvasxpress.plot` instead; it renders the chart in
the way each framework expects. In a notebook, a `CanvasXpress` object that is the last line of a cell renders on its
own with the same HTML and JavaScript; use `graph(chart)` for multiple charts, `fill_to_width`, or a saved page.

## What's New: NiceGUI, a New Examples Gallery, and Modernized Streamlit and Dash Support

**NiceGUI** — [NiceGUI](https://nicegui.io/) is now a supported framework: `pip install "canvasxpress[nicegui]"`, then
call `graph(chart)` inside a page function. It returns a `CXNiceGUIElement` placed in the page like any other NiceGUI
element. Assign a new chart to its `canvas` property to redraw it in place. `fill_to_width` and `fill_to_height`
work inside cards, columns and splitters. Current NiceGUI needs Python 3.11, so the `nicegui` extra installs the
newest NiceGUI that each Python can run. Every supported Python gets a working, tested NiceGUI:

| Python | NiceGUI edition installed |
|---|---|
| 3.8 | 2.24 (final 2.x release for Python 3.8) |
| 3.9 | 3.6 |
| 3.10 | 3.19 |
| 3.11 and later | 4.x (current) |

See the [NiceGUI guide](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/nicegui/README.md).

**Examples gallery** — The [`examples`](https://github.com/docinfosci/canvasxpress-python/blob/main/examples) folder
has one complete app per platform: NiceGUI, Streamlit, Dash, Shiny, Flask, FastAPI, Jupyter, RStudio and a plain
script. Each
recreates the same *A Warming World* dashboard from NASA's GISTEMP temperature record. Each one comes with an in-depth
guide to building a CanvasXpress experience on that platform. See [Examples](#application-notebook-and-console-examples)
below.

**Python 3.15** — Python 3.15 is now fully supported, so the package officially supports Python 3.8 through 3.15.

**Framework detection fixes** — `graph()` now uses a framework only while one of its apps is running, never just
because the framework is installed or imported. It checks again at every call. Shiny for Python apps are now detected
without `CANVASXPRESS_TARGET_CONTEXT`. A script that only imports Dash, Shiny or Streamlit no longer renders for that
framework by mistake, and when `graph()` cannot identify the context its error message says why.

**Charts in pages that change** — Charts built by the package now cope with pages that change after they load.
Charts with the same `render_to` in two notebook cells each keep their own chart. A Shiny output named like its chart
no longer breaks it. Charts in HTML swapped in by [htmx](https://htmx.org/) are no longer blanked or shrunk on the
second swap. Every chart is also available to page JavaScript as the global `chart_<render_to>`, including in pages
that load the library on demand. A chart keeps exactly its `render_to` ID unless another element already has it, in
which case it is drawn under a unique ID and a warning is logged in the browser console.

**Image export** — `convert_to_image()` now works on Windows. Its Node.js packages are installed once into a private
working folder instead of the current directory. Without Node.js it warns and returns `None`, as documented, instead
of raising an error. A custom library URL set with `set_js_library_url()` or `set_css_library_url()` is no longer
overridden by `set_cdn_edition()`.

**RStudio** — `graph()` in RStudio now reaches R through reticulate, which runs Python in RStudio, so the
`rstudio` extra no longer installs rpy2, and it no longer needs Shiny either. Charts that fill the Viewer pane no
longer flicker as scrollbars come and go. The [RStudio example](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/rstudio/README.md)
comes with a setup script for Windows and for macOS and Linux. The script creates the Python environment with uv
and writes an RStudio project that uses it, so you only have to open the project and run the script.

> **Deprecation warning:** Support for `CXGraphType` and `CXGraphTypeOptions` ends **January 2027**.
> Migrate chart type declarations to the `str` values recognized by the CanvasXpress JavaScript library,
> as listed on the [canvasxpress.org](https://www.canvasxpress.org) home page, and pass them directly as the
> `graphType` config value, for example `config={"graphType": "Bar"}`. Both classes remain fully functional
> until support ends, but their use now emits a `DeprecationWarning` and a `WARNING` entry on the
> `canvasxpress-python` logger.

Both integrations are drop-in: existing `graph()` calls work unchanged.

**Streamlit** — With Streamlit releases that provide Custom Components v2 (`st.components.v2`), charts render
directly in the app page instead of in iframes. Charts size to their content, share a single copy of the CanvasXpress
library, and charts with the same data broadcast to each other. Older Streamlit releases, such as those available for
Python 3.8, keep the iframe rendering with the same app code. `graph()` also accepts an optional Streamlit element
`key`. See the [Streamlit guide](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/streamlit/README.md).

**Plotly Dash** — The Dash component is now built into the package: `pip install "canvasxpress[dash]"` is all that is
needed, with no separate component package or JavaScript build. `graph()` returns a `CXDashElement` backed by a
CanvasXpress React wrapper that ships with the package and is served by Dash. It works with current Dash releases on
Python 3.8 and later, `graph()` detects a running Dash app without needing `CANVASXPRESS_TARGET_CONTEXT`, and charts
with the same data broadcast to each other. See the [Dash guide](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/dash/README.md).

**Model-evaluation plot builders** — `canvasxpress.eval` adds seven DataFrame-first convenience builders,
`cx_roc()`, `cx_pr()`, `cx_confusion()`, `cx_calibration()`, `cx_learning_curve()`, `cx_importance()`, and
`cx_shap()`, that turn a classifier's outputs into CanvasXpress charts: ROC and precision-recall curves (with AUC
and average precision in the titles), a confusion-matrix heatmap with in-cell counts, a calibration curve with the
expected calibration error, learning curves, a feature-importance bar chart, and a SHAP summary beeswarm. The sweep
and summary statistics are computed in pure Python (no numpy or scikit-learn dependency), mirroring the
JavaScript engine's `rocConfig` / `prConfig` / `confusionConfig` / `calibrationConfig` /
`learningCurveConfig` / `importanceConfig` / `shapConfig` builders and the R `cx_*` functions, so the charts
render identically across the three paths. These configurations require a CanvasXpress for JavaScript engine of
version 73.8.0 or later; the builders log a `WARNING` on the `canvasxpress-python` logger when a caller-pinned
library URL specifies an older edition (the default unversioned-latest URL never triggers the warning, and the
package never pins the engine itself).

```python
import pandas as pd
from canvasxpress.eval import cx_roc
from canvasxpress.plot import graph

df = pd.DataFrame({"truth": [0, 0, 1, 1], "score": [0.1, 0.4, 0.35, 0.8]})
graph(cx_roc(df, "truth", "score"))   # ROC curve with the AUC in the title
```

## CanvasXpress AI Skills

The CanvasXpress Python package ships with built-in AI agent skills (`canvasxpress_charts`, `canvasxpress_events`, `canvasxpress_notebooks`, `canvasxpress_validator`) that enable coding assistants — Claude, Cursor, OpenCode, Qwen, OpenAI, Gemini, and others — to generate production-ready visualization code. Upon installation, the skills are automatically distributed to standard agent directories (`~/.agents/`, `~/.config/opencode/skills/`, `~/.claude/skills/`).

<details>
<summary>Click to see what the skills can do</summary>

- **Generate charts from natural language** — Describe your data and desired visualization in plain English; the agent produces complete, validated CanvasXpress Python code
- **Convert from Plotly/Matplotlib** — Paste existing Plotly or Matplotlib code and get the CanvasXpress equivalent with proper data reshaping
- **Multi-chart dashboards** — Create coordinated dashboards with automatic broadcasting, where clicking data points in one chart highlights corresponding points in others
- **Advanced metadata visualizations** — Build heatmaps with sample/variable annotations, DOTplots with overlays, network graphs, Venn diagrams, and more
- **Interactive charts with events** — Add click handlers, hover tooltips, selection callbacks, and Shiny/Streamlit integrations using `canvasxpress_events`
- **Highlighting & storytelling** — Create charts that emphasize specific data points using ghost/focus modes, predicates, and custom emphasis colors
- **Custom styling** — Control colors, fonts, dimensions, orientations, and chart-type-specific styling
- **Export to images/JSON** — Convert charts to PNG, PDF, or reproducible JSON for sharing and archival
- **Jupyter notebook creation** — Generate complete Jupyter notebooks with CanvasXpress charts using `canvasxpress_notebooks`
- **Code validation** — Validate generated code for syntax correctness using `canvasxpress_validator`
- **Framework-agnostic rendering** — Works in Jupyter, Dash, Shiny, Streamlit, NiceGUI, Flask, FastAPI, and plain Python scripts

</details>

<details>
<summary>Click to see example prompts</summary>

**Simple Charts:** *"Create a vertical bar chart showing monthly sales (Jan–May: 120, 150, 180, 200, 250). Title it 'Monthly Sales', label axes, and make it 600×500 pixels."*

**Heatmaps & Annotations:** *"Create a heatmap of gene expression data with 3 genes and 3 samples. Add sample annotations for Treatment (Control/Treatment) and Batch (A/B). Use a diverging color scheme and show the annotation legend."*

**Scatter Plots & Highlighting:** *"Create a scatter plot of Height vs Weight with 6 individuals. Add a regression line, highlight two individuals in blue using focus mode, and add histograms on the margins."*

**Multi-Chart Dashboards:** *"Create a dashboard with three coordinated charts: a scatter plot, a bar chart, and a heatmap. Clicking a data point in any chart should highlight corresponding data in all others via automatic broadcasting."*

**Conversions:** *"Convert this Plotly code to CanvasXpress: `go.Figure(data=go.Bar(x=['A','B','C'], y=[10,20,30]))` with title 'My Chart'."*

**Advanced Charts:** *"Create a Venn diagram with 3 sets and their pairwise and triple intersections. Include custom legend labels."* / *"Build a network graph with 5 nodes and 7 edges. Color nodes by metadata category, label nodes, and use force-directed layout."*

</details>

### Manual Reinstallation

To manually reinstall or update the skills, use the CanvasXpress CLI:

```terminal
canvasxpress --force
```

Available targets: `opencode`, `claude`, `agents`, `all` (default), or `both` (opencode + agents).

For detailed documentation on each skill, refer to the respective `SKILL.md` files in your agent's skill directory.

## Install Profiles

Install the base package with `pip install canvasxpress` or `uv add canvasxpress`. For specific frameworks, use extras:

| Extra | Install |
|---|---|
| `core` | `pip install "canvasxpress[core]"` — base package, CLI, browser |
| `jupyter` | `pip install "canvasxpress[jupyter]"` — Jupyter, Quarto, IPython |
| `dash` | `pip install "canvasxpress[dash]"` — Plotly Dash; the Dash component is built in, no JavaScript build needed |
| `streamlit` | `pip install "canvasxpress[streamlit]"` — Streamlit; renders in the app page with `st.components.v2` |
| `shiny` | `pip install "canvasxpress[shiny]"` — Shiny for Python |
| `nicegui` | `pip install "canvasxpress[nicegui]"` — NiceGUI; installs the newest NiceGUI edition your Python supports (2.24 on 3.8 through 4.x on 3.11+) |
| `rstudio` | `pip install "canvasxpress[rstudio]"` — RStudio IDE Viewer; installs nothing extra, as reticulate reaches R |
| `all` | `pip install "canvasxpress[all]"` — all frameworks |

## Usage

This section provides general instructions on creating and customizing charts.

<details>
<summary>Click to read more</summary>

### Drawing Charts

The `CanvasXpress` object defines what a chart should contain and how it should be formatted, but rendering the chart is
performed by the functions `graph()` and `show_in_browser()`.

To use `graph()` import it from `canvasxpress.plot` and then call it by passing a `CanvasXpress` object. For example, a
Quarto, RMD, or Jupyter Notebook code chunk could be:

```python
from random import random

from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph

graph(
    CanvasXpress(
        data={
            "y": {
                "data": [
                    [random() % 100 for i in range(20)]
                ],
                "vars": ["A"],
            }
        },
        config={
            "background": "rgb(255,255,255)",
            "colorScheme": "CanvasXpress",
            "graphOrientation": "vertical",
            "graphType": "Area",
            "objectBorderColor": False,
            "plotBox": False,
            "plotBoxColor": "rgb(204,204,204)",
            "showLegend": False,
            "showLegendBorder": True,
            "smpLabelRotate": 90,
            "smpTitle": "time",
            "xAxis": ["A"],
            "xAxisTickRightShow": False,
            "yAxisTickTopShow": False
        },
        width=609,
        height=609
    )
)
```

Some application frameworks, such as _Shiny for Python_ and _Plotly Dash_, expect an object to be rendered to the
framework as part of the reactive flow. In these contexts, the `graph()` function creates an appropriate object and
returns it. That value can be assigned to a variable to be returned at a later point in the code, or be immediately
returned. See the Shiny for Python and Dash examples for specific usage.

`show_in_browser()` is similar to `graph()` except that it opens a browser window on the local system and displays the
chart. It's used to facilitate learning and debugging.

### Arranging Multiple Charts and Producing HTML

The browser, Jupyter, and RStudio renderers accept several charts at once and arrange them in a grid, in the order
given, with `columns` charts per row. Charts that share a `render_to` ID are displayed under unique IDs, and the
`CanvasXpress` objects passed in are not changed. For example:

```python
from canvasxpress.render.popup import CXBrowserPopup

CXBrowserPopup(chart1, chart2, chart3).render(columns=2)
```

The browser page is saved in a `canvasxpress-python-<user>` folder in the system temporary directory, never in the
package, and is named after its charts: `chart1_chart2_chart3.html` for the example above, or `anonymous.html` for a
chart without a `render_to` ID. Showing the same charts again replaces their page, so files do not accumulate. The
Jupyter and RStudio renderers use the same names when `output_file` is a directory.

Every renderer builds its HTML through `canvasxpress.render.context`, which can also be used directly, for example to
serve charts from a Web framework or to save them as a standalone page:

```python
from canvasxpress.render.context import CXHtmlDocument, LIBRARY_TAGS

document = CXHtmlDocument([chart1, chart2], columns=2, title="My Charts")

page = document.page()                   # A complete HTML page
snippet = document.fragment(LIBRARY_TAGS)  # Charts plus the tags that load CanvasXpress
```

`fragment()` can also leave the CanvasXpress library to the page (`LIBRARY_NONE`), or load it on demand with
JavaScript (`LIBRARY_LOADER`) for HTML inserted into a page that is already displayed.

### Charts That Fill Their Container

A CanvasXpress chart is drawn at a fixed size in pixels. In live Python frameworks a chart often sits in a container
whose size changes: a Streamlit or Dash column, a Shiny card, a notebook output area, the RStudio viewer pane, or the
browser window, any of which can change when the window resizes or a sidebar or expander opens. Two options of
`graph()`, both off by default, size the chart to its container instead and redraw it whenever that container is
resized:

- `fill_to_width=True`: the chart takes the width of its container.
- `fill_to_height=True`: the chart takes the height of its container.

```python
from canvasxpress.plot import graph

graph(chart, fill_to_width=True)                       # Width follows the container
graph(chart, fill_to_width=True, fill_to_height=True)  # Width and height follow it
```

- Each dimension is chosen separately. One that is not filled keeps its configured size, and a filled one starts at
  its configured size until the container has been measured.
- Several charts arranged with `columns` share a filled width equally between columns and a filled height equally
  between rows.
- The container must have the size to give. Almost every container has a width, but most take their height from
  their content, which leaves no height to fill. `fill_to_height` therefore needs a container whose height is set by
  the layout: the browser window (the `browser` context and the RStudio viewer), a Streamlit
  `st.container(height=...)`, a Dash element with a fixed or flex-grown height, or a fillable Shiny card with an
  `output_canvasxpress(id, fill=True)` placeholder. Where there is no height to fill, such as a notebook output, the
  chart keeps its configured height rather than growing. Likewise a container that sizes its width to its content
  (such as an item in a `display: flex` row without `flex: 1` or a width) leaves no width to fill.
- After each redraw a bubbling `canvasxpress:resize` event, with `detail` of `{targetId, width, height}`, is
  dispatched from the chart's container, for pages that need to measure their content again.

| Context | `fill_to_width` | `fill_to_height` |
|---|---|---|
| Browser (`browser`) and RStudio viewer | Window width | Window height |
| Jupyter | Output area width | No effect (outputs size to content); applies to a page saved with `output_file` |
| Streamlit (Custom Components v2) | Container width | Height of a container with a set height |
| Streamlit (older, iframe) | Container width | Not supported (iframes have a fixed height) |
| Dash | Parent element width | Parent element height, when set by the layout |
| Shiny | Card or column width | Fillable card height, with `output_canvasxpress(id, fill=True)` |
| NiceGUI | Card, column or page width | Height of a container with a set height, such as `ui.card().style("height: 60vh")` |

This is behaviour of the canvasxpress Python package, not of the CanvasXpress JavaScript library, and is separate
from the CanvasXpress `resizable` configuration, which lets a user resize a chart by dragging it. Leave both options
off for a chart that must keep its size, such as one drawn wider than its container to be scrolled. The renderers
accept them directly too: `CXNoteBook(...).render(fill_to_width=True)`, `CXHtml(...).render(...)`,
`CXBrowserPopup(...).render(...)`, `CXShinyWidget(chart, fill_to_width=True)`,
`CXElementFactory.render(chart, fill_to_width=True)`, `canvasxpress.render.streamlit.plot(chart, fill_to_width=True)`,
`CXNiceGUIElement(chart, fill_to_width=True)` and `CXHtmlDocument(..., fill_to_width=True)`, each with `fill_to_height` alongside.

`graph()` does a good job of determining the runtime context to choose how the chart should be rendered, but in the case
installed packages or runtime configurations confuse the function an environment variable can be set to override
how `graph()` performs the rendering. Set `CANVASXPRESS_TARGET_CONTEXT` to be one of these values as appropriate for
this situation (and don't forget to pip install the necessary package support):

- rstudio
- shiny
- jupyter
- dash
- streamlit
- nicegui
- browser

For example:

```python
from os import environ

environ["CANVASXPRESS_TARGET_CONTEXT"] = "jupyter"
```

or via a shell (_bash_ example provided):

```shell
export CANVASXPRESS_TARGET_CONTEXT="jupyter"
```

### Example Agent Prompts

The CanvasXpress AI skills enable you to generate production-ready chart code using natural language prompts. Below are example prompts you can use with AI coding assistants:

#### Bar Charts

**Prompt:** "Create a vertical bar chart using CanvasXpress showing monthly sales data. The x-axis should display 5 categories labeled Jan through May. The y-axis shows sales values: 120, 150, 180, 200, 250. Title the chart 'Monthly Sales' and set dimensions to 600x600 pixels."

**Prompt:** "Generate a horizontal bar chart comparing two variables (Var 1 and Var 2) across five categories (Cat 1 through Cat 5). Display the data values inside each bar in white text. Use a blue color scheme with the title 'Bar Graph Showing Data Values'. The chart should be 600x600 pixels."

#### Heatmaps

**Prompt:** "Create a heatmap visualization of gene expression data with 3 genes (GeneA, GeneB, GeneC) and 3 samples (Sample1, Sample2, Sample3). Use a diverging color scheme. Display the title 'Gene Expression Heatmap' and add a subtitle 'Relative Expression Levels'. Set dimensions to 600x600 pixels."

#### Scatter Plots

**Prompt:** "Generate a scatter plot showing the relationship between two continuous variables. The x-axis represents 'Age' (values 20-60) and the y-axis represents 'Response' (values 10-100). Add a regression line, label both axes, and title the chart 'Age vs Response Relationship'. Use a blue color scheme with circular markers. Dimensions: 600x600."

#### Multi-Series Charts

**Prompt:** "Create a grouped bar chart showing sales data for three products (Product A, Product B, Product C) across six months (Jan-Jun). Group the bars by month and use distinct colors for each product. Display a legend at the bottom with 3 columns. Add axis labels and title 'Product Sales by Month'. Set dimensions to 600x600 pixels."

#### Tips for Effective Prompts

When crafting your prompts, include:
- **Chart type**: Specify the desired chart (bar, heatmap, scatter, line, etc.)
- **Data description**: Describe your data structure (categories, values, variables)
- **Visual preferences**: Mention colors, themes, dimensions, axis labels
- **Special features**: Note if you need legends, annotations, or data values

The AI agent will validate the generated code for syntax correctness before presenting it to you.

### Default and Pinned CanvasXpress JavaScript Editions

CanvasXpress for Python generates JavaScript that assumes use of the latest available edition of CanvasXpress for
JavaScript, but it can be set to use a specific edition.

Review this site for available versions:
https://cdnjs.com/libraries/canvasXpress

The desired version is expressed as a `str`. Prior to generating a CanvasXpress chart use the following code to set the
edition that shall be used:

```python
from canvasxpress.canvas import CanvasXpress

CanvasXpress.set_cdn_edition("48.3")  # Or whatever available version is desired.
```

To use the default edition once again during the runtime session set the value to `None`.

This is the best way to assure a specific chart behavior for production application releases; however, once set any new
JavaScript edition features or fixes will not be available until the code is removed or a different version is set.

Similarly, a custom URL for the JavaScript or CSS libraries can be set as well (for example, to facilitate development
of CanvasXpress JS).

```python
from canvasxpress.canvas import CanvasXpress

CanvasXpress.set_js_library_url("http://localhost:8080/js")
CanvasXpress.set_css_library_url("http://localhost:8080/css")
```

A custom URL is used as given, even when an edition has been set with `set_cdn_edition()`: the edition only selects
a version of the default CDN library and stylesheet. Set a URL back to `None` to return to the default (and to the
edition, if one is set).

### Customizing Charts

Generally speaking, a `CanvasXpress` object accepts the following parameters:

#### render_to

`render_to` is a `str` value that identifies the chart when rendered into HTML. JavaScript functions can use this ID to
access the chart and perform CanvasXpress operations within the browser. Omitting `render_to` or setting it to
`None` will make the `CanvasXpress` object assume an anonymous mode in which a new GUID will be generated each time
`graph()` is called. If the chart will not be maniluated using JavaScript in the browser it is fine for charts to be
anonymous. In Streamlit, a chart whose `render_to` is already used by another chart on the page is rendered under a
suffixed ID; see the Streamlit example for details.

__NOTE:__ React environments regularly destroy and rebuild objects as the page is updated. In these environments it is
possible for the timing of object destruction and JavaScript execution to cause a crash. The best defense is to either
use anonymous mode, or if an ID must be known then a unique identifier should be set each time `graph()` is called. In
this manner an ID for a chart in the middle of being recreated is never referenced. For example:

```python
chart = CanvasXpress(...)
chart.render_to = str(guid4()).replace("-", "_")
return graph(chart)
```

In Plotly Dash a chart's `render_to` becomes its Dash component `id`, which Dash requires to be unique on the page, so
use anonymous charts or give each chart a distinct `render_to`. Shiny for Python does not seem to suffer from this
challenge.

#### data

`data` sets the chart's data and metadata. This is an involved topic, and
the [introductory article](https://www.linkedin.com/pulse/introducing-canvasxpress-python-todd-brett-hew0f/?trackingId=G8kTE2QyRH%2BrcVSzxJc8Hg%3D%3D)
is an excellent read to understand how data should be shaped. In general, data will be a `dict` (also known as an XYZ
object), Web URL, or `str`.

Data dict example:

```python
data_for_use_in_chart = {
    "y": {
        "data": [
            [random() % 100 for i in range(20)]
        ],
        "vars": ["A"],
    }
}
```

CanvasXpress for Python supports Pandas DataFrame assignments to `data`, plus supporting `sample_annotation` and
`variable_annotation` properties. If data is assigned in this manner, then on generation of the JavaScript the
CanvasXpress object will create an XYZ object using the DataFrame(s).

```python
from canvasxpress.canvas import CanvasXpress
import pandas
import io
import requests

data_url = "https://www.canvasxpress.org/data/cX-generic-dat.txt"
data_raw = requests.get(data_url).content
data_df = pandas.read_csv(
    io.StringIO(data_raw.decode('utf-8')),
    sep="\t",
    index_col=0,
)

sample_annot_url = "https://www.canvasxpress.org/data/cX-generic-smp.txt"
sample_annot_raw = requests.get(sample_annot_url).content
sample_annot_df = pandas.read_csv(
    io.StringIO(sample_annot_raw.decode('utf-8')),
    sep="\t",
    index_col=0,
)

variable_annot_url = "https://www.canvasxpress.org/data/cX-generic-var.txt"
variable_annot_raw = requests.get(variable_annot_url).content
variable_annot_df = pandas.read_csv(
    io.StringIO(variable_annot_raw.decode('utf-8')),
    sep="\t",
    index_col=0,
)

cx = CanvasXpress(
    data=data_df,
    sample_annotation=sample_annot_df,
    variable_annotation=variable_annot_df,
    config={
        "graphOrientation": "vertical",
        "graphType": "Dotplot",
        "lineType": "spline",
        "llmHeader": [
            ["V1", "V2", "V3", "V4", "Factor1", "Factor2", "Factor3", "Factor4", "Factor5", "Factor6"]
        ],
        "showSmpOverlaysLegend": True,
        "smpOverlayProperties": {
            "Factor4": {
                "color": "blue",
                "thickness": 50,
                "type": "Bar",
                "showLegend": "True"
            },
            "Factor5": {
                "thickness": 50,
                "color": "grey",
                "type": "Bar",
                "showLegend": "True"
            },
            "Factor6": {
                "showLegend": "True",
                "thickness": 50,
                "color": "red",
                "type": "Bar"
            },
            "Factor1": {
                "type": "Default",
                "color": "rgb(10,176,219)",
                "spectrum": ["rgb(69,117,180)", "rgb(145,191,219)", "rgb(224,243,248)", "rgb(255,255,191)",
                             "rgb(254,224,144)", "rgb(252,141,89)", "rgb(215,48,39)"],
                "scheme": "CanvasXpress",
                "hideName": False,
                "hideValue": False,
                "showLegend": True,
                "legendColumns": False,
                "showBox": True,
                "ticksOnBottomOrLeft": True,
                "rotate": False,
                "invert": False,
                "position": "bottom"
            },
            "Factor2": {
                "type": "Default",
                "color": "rgb(254,211,133)",
                "spectrum": ["rgb(69,117,180)", "rgb(145,191,219)", "rgb(224,243,248)", "rgb(255,255,191)",
                             "rgb(254,224,144)", "rgb(252,141,89)", "rgb(215,48,39)"],
                "scheme": "CanvasXpress",
                "hideName": False,
                "hideValue": False,
                "showLegend": True,
                "legendColumns": False,
                "showBox": True,
                "ticksOnBottomOrLeft": True,
                "rotate": False,
                "invert": False,
                "position": "bottom"
            },
            "Factor3": {
                "type": "Default",
                "color": "rgb(254,105,105)",
                "spectrum": ["rgb(69,117,180)", "rgb(145,191,219)", "rgb(224,243,248)", "rgb(255,255,191)",
                             "rgb(254,224,144)", "rgb(252,141,89)", "rgb(215,48,39)"],
                "scheme": "CanvasXpress",
                "hideName": False,
                "hideValue": False,
                "showLegend": True,
                "legendColumns": False,
                "showBox": True,
                "ticksOnBottomOrLeft": True,
                "rotate": False,
                "invert": False,
                "position": "bottom"
            }
        },
        "smpOverlays": ["Factor1", "Factor2", "Factor3"],
        "smpTextRotate": 45,
        "smpTitle": "Collection of Samples",
        "smpTitleFontStyle": "italic",
        "subtitle": "Random Data",
        "theme": "CanvasXpress",
        "title": "Dotplot Graph",
        "xAxis": ["V1", "V2", "V3", "V4"],
        "xAxisTickFormat": "%.0f Mil."
    },
)
```

If a DataFrame is assigned to `data` then its index will be used for `xyz["y"]["vars"]` values and its header will be
used for the `xyz["y"]["smps"]` values.

If a DataFrame is assigned to `sample_annotation` or `variable_annotation` then the following strategy will be used to
determine how the DataFrame should be parsed to create the corresponding `x` and `z` properties, respectively:

1. The first column is first inspected to see if all of the column values match one of the available
   sample (`xyz["y"]["smps"]` aka columns) or variable (`xyz["y"]["vars"]` aka rows) values.
2. If a match is not made within the column, then the first row is inspected for the same criteria.
3. Next, the DataFrame headers will be inspected.
4. Finally, the DataFrame index will be used regardless of a match.

If no DataFrame is assigned to the `sample_annotation` or `variable_annotation` properties then those portions of the
xyz object will simply be ommitted.

`sample_annotation` and `variable_annotation` can only be used if the `data` property is already a DataFrame. If any
other type is used, such as a `dict` or `str` then an exception will be raised.

`data`, `sample_annotation`, and `variable_annotation` can be set to `None` to remove their values.

Data URL example:

```python
data_for_use_in_chart = "https://corgis-edu.github.io/corgis/datasets/csv/state_demographics/state_demographics.csv"
```

Data text (CSV) example:

```python
data_for_use_in_chart = """
"State","Population.Population Percent Change","Population.2014 Population"
"Connecticut","-10.2","3605944"
"Delaware","8.4","989948"
"""
```

#### config

`config` describes the chart's formatting. It is a `dict` in which properties are specified and assigned values. All of
the values must be compliant with Python's `json.dumps()` function. For example:

```python
config = {
             "background": "rgb(255,255,255)",
             "colorScheme": "CanvasXpress",
             "graphOrientation": "vertical",
             "graphType": "Area",
             "objectBorderColor": False,
             "plotBox": False,
             "plotBoxColor": "rgb(204,204,204)",
             "showLegend": False,
             "showLegendBorder": True,
             "smpLabelRotate": 90,
             "smpTitle": "time",
             "xAxis": ["A"],
             "xAxisTickRightShow": False,
             "yAxisTickTopShow": False
         },
```

Configuration options may also be specified as keyword arguments in the `CanvasXpress` function call. For example:

```python
CanvasXpress(
    data={
        "y": {
            "vars": ["Gene1"],
            "smps": ["Smp1", "Smp2", "Smp3"],
            "data": [[10, 35, 88]]
        }
    },
    graphOrientation="vertical",
    graphType="Bar",
    showLegend=False,
    smpLabelRotate=90,
    smpTitle="Samples",
    theme="CanvasXpress",
    title="Bar Graph Title",
    xAxisTitle="Value"
)
```

If `config` and configuration keyword arguments are specified together, their configuration options are combined, with
the keyword arguments overriding any item of the same name in `config`. This approach can be used to define a generic
configuration and allow for ad hoc modifications.

#### width and height

`width` and `height` specify the chart's dimensions as pixels. If ommitted the CanvasXpress edition active for the
browser will assign default values, such as 500px by 500px.

#### Javascript Events

CanvasXpress provides support for Javascript events via hook functions that are called when events occur, such as mouse
movement or clicks. These events are supported via the canvasxpress.js sub-package. `CXEvent` objects hold the
Javascript instructions for Web events. An example event for graph clicks with popup information is:

```python
from canvasxpress.js.function import CXEvent

CXEvent(
    id="click",
    script="""
    var s = 'click on var ' + o.y.vars[0] + ' and smp ' + o.y.smps[0];
    t.showInfoSpan(e, s);
    """
)
```

The general JavaScript template of a CanvasXpress Javascript hook function is:

```javascript
function (o, e, t) {
    // script logic goes here
};
```

`CXEvent` objects can be provided as a single object or as a list. Here's an example of an event the provides additional
information about chart data upon a user click:

```python
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph
from canvasxpress.js.function import CXEvent

graph(
    CanvasXpress(
        render_to="example_chart",
        data={
            "y": {
                "vars": ["Gene1"],
                "smps": ["Smp1", "Smp2", "Smp3"],
                "data": [[10, 35, 88]]
            }
        },
        config={
            "graphOrientation": "vertical",
            "graphType": "Bar",
            "showLegend": False,
            "smpLabelRotate": 90,
            "smpTitle": "Samples",
            "theme": "CanvasXpress",
            "title": "Bar Graph Title",
            "xAxisTitle": "Value"
        },
        events=[
            CXEvent(
                id="click",
                script="""
                var s = 'click on var ' + o.y.vars[0] + ' and smp ' + o.y.smps[0];
                t.showInfoSpan(e, s);
                """
            ),
        ]
    )
)
```

### Converting to and from Reproducible JSON

CanvasXpress for Python can also convert to and from reproducible JSONs usable with the JavaScript and R editions of the
library.  `convert_to_reproducible_json` takes an existing CanvasXpress object and provides a `str` copy of the JSON,
which can then be logged for debugging or saved to disk for use elsewhere.  `convert_from_reproducible_json` does the
opposite by taking a reproducible JSON `str` and providing the CanvasXpress object equivalent.

_Note: Events are not currently supported for import. This will be provided in a future edition. Export supports
events._

For example, do the following to see the JSON in the Python console:

```python
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import convert_to_reproducible_json
from canvasxpress.js.function import CXEvent

print(
    convert_to_reproducible_json(
        CanvasXpress(
            render_to="example_chart",
            data={
                "y": {
                    "vars": ["Gene1"],
                    "smps": ["Smp1", "Smp2", "Smp3"],
                    "data": [[10, 35, 88]]
                }
            },
            config={
                "graphOrientation": "vertical",
                "graphType": "Bar",
                "showLegend": False,
                "smpLabelRotate": 90,
                "smpTitle": "Samples",
                "theme": "CanvasXpress",
                "title": "Bar Graph Title",
                "xAxisTitle": "Value"
            },
            events=[
                CXEvent(
                    id="click",
                    script="""
                    var s = 'click on var ' + o.y.vars[0] + ' and smp ' + o.y.smps[0];
                    t.showInfoSpan(e, s);
                    """
                ),
            ]
        )
    )
)
```

The console would display:

```text
{
    "renderTo": "example_chart",
    "data": {"y": {"vars": ["Gene1"], "smps": ["Smp1", "Smp2", "Smp3"], "data": [[10, 35, 88]]}, "x": {}, "z": {}},
    "config": {"graphOrientation": "vertical", "graphType": "Bar", "showLegend": false, "smpLabelRotate": 90, "smpTitle": "Samples", "theme": "CanvasXpress", "title": "Bar Graph Title", "xAxisTitle": "Value"},
    "afterRender": [],
    "otherParams": {},
    "events": {'click': function(o, e, t){
                    var s = 'click on var ' + o.y.vars[0] + ' and smp ' + o.y.smps[0];
                    t.showInfoSpan(e, s);
                    }},
    "width": 500,
    "height": 500
}
```

This text could be saved to a file, such as `example.json`, and then dragged onto a CanvasXpress chart in a browser to
load the equivalent chart. In fact, CanvasXpress for Python uses the core functionality producing JSON output to make
charts available in contexts such as Dash and Shiny.
</details>

## Application, NoteBook, and Console Examples

The [`examples`](https://github.com/docinfosci/canvasxpress-python/blob/main/examples) folder holds a complete,
runnable app for each platform. Every app builds the same dashboard, *A Warming World*, from
[NASA's GISTEMP](https://data.giss.nasa.gov/gistemp/) surface temperature record. It has a region menu, three summary
tiles, a row of *warming stripes* (one stripe per year since 1880) and a bar chart of each year's difference from the
1951-1980 average. Both charts fill their card's width. Because every app builds the same thing, you can compare
the platforms side by side. Each platform folder has an in-depth guide that walks through the app step by step: data,
charts, layout, interactivity, deployment and troubleshooting.

The web frameworks all produce the same page:

<img src="https://raw.githubusercontent.com/docinfosci/canvasxpress-python/main/examples/nicegui/screenshot.png" alt="The A Warming World dashboard: a region menu, three summary tiles, warming stripes and an anomaly bar chart" width="800">

The snippets below show the least code each platform needs to put a chart on the page. They share this small chart,
saved as `charts.py`:

```python
from canvasxpress.canvas import CanvasXpress


def bar_chart(render_to: str = "bars") -> CanvasXpress:
    return CanvasXpress(
        render_to=render_to,
        data={"y": {"vars": ["Gene1"], "smps": ["Smp1", "Smp2", "Smp3"], "data": [[10, 35, 88]]}},
        config={"graphType": "Bar", "title": "A first chart"},
        width=600,
        height=400,
    )
```

<details>
<summary><b>NiceGUI</b>: <code>pip install "canvasxpress[nicegui]"</code></summary>

Call `graph()` inside a page function. It returns a NiceGUI element; to redraw it, assign a new chart to its
`canvas` property.

```python
from nicegui import ui

from canvasxpress.plot import graph
from charts import bar_chart


@ui.page("/")
def index():
    with ui.card().classes("w-full"):
        graph(bar_chart(), fill_to_width=True)


ui.run()
```

Run with `python app.py` and open <http://localhost:8080>. Read the
[NiceGUI guide](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/nicegui/README.md).

</details>

<details>
<summary><b>Streamlit</b>: <code>pip install "canvasxpress[streamlit]"</code></summary>

`graph()` draws the chart where it is called in the script. Give it a `key` when the script reruns with different data.

```python
import streamlit as st

from canvasxpress.plot import graph
from charts import bar_chart

st.title("A first chart")
graph(bar_chart(), fill_to_width=True, key="bars")
```

Run with `streamlit run app.py`. Read the
[Streamlit guide](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/streamlit/README.md).

</details>

<details>
<summary><b>Plotly Dash</b>: <code>pip install "canvasxpress[dash]"</code></summary>

Create the `Dash` app first. After that, `graph()` returns a Dash component that can go anywhere in a layout or be
returned from a callback.

```python
from dash import Dash, html

from canvasxpress.plot import graph
from charts import bar_chart

app = Dash(__name__)
app.layout = html.Div([html.H1("A first chart"), graph(bar_chart(), fill_to_width=True)])

if __name__ == "__main__":
    app.run()
```

Run with `python app.py` and open <http://127.0.0.1:8050>. Read the
[Dash guide](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/dash/README.md).

</details>

<details>
<summary><b>Shiny for Python</b>: <code>pip install "canvasxpress[shiny]"</code></summary>

Place an `output_canvasxpress()` in the UI and return `graph(chart)` from a `@render.ui` function with the same name.
Give the output an ID that differs from the chart's `render_to`: both become element IDs on the page, and a chart
whose ID is taken is drawn under a unique one.

```python
from shiny import App, render, ui

from canvasxpress.plot import graph
from canvasxpress.render.shiny import output_canvasxpress
from charts import bar_chart

app_ui = ui.page_fluid(ui.h1("A first chart"), output_canvasxpress("bars_view"))


def server(input, output, session):
    @render.ui
    def bars_view():
        return graph(bar_chart(), fill_to_width=True)


app = App(app_ui, server)
```

Run with `shiny run app.py`. Read the
[Shiny guide](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/shiny/README.md).

</details>

<details>
<summary><b>Flask</b>: <code>pip install canvasxpress flask</code></summary>

Put the CanvasXpress library tags in the page's `<head>` once, then place each chart's HTML fragment (its canvas
and the script that draws it) wherever the chart belongs.

```python
from flask import Flask, render_template_string

from canvasxpress.render.context import CXHtmlDocument, CXLibraryAssets
from charts import bar_chart

PAGE = """<!DOCTYPE html>
<html><head>{{ library | safe }}</head>
<body><h1>A first chart</h1>{{ chart | safe }}</body></html>"""

app = Flask(__name__)


@app.route("/")
def index():
    return render_template_string(
        PAGE,
        library=CXLibraryAssets.current().tags(),
        chart=CXHtmlDocument(bar_chart(), fill_to_width=True).fragment(),
    )


if __name__ == "__main__":
    app.run()
```

Run with `python app.py` and open <http://127.0.0.1:5000>. Read the
[Flask guide](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/flask/README.md).

</details>

<details>
<summary><b>FastAPI</b>: <code>pip install canvasxpress fastapi uvicorn</code></summary>

The same fragments work in any HTML response.

```python
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from canvasxpress.render.context import CXHtmlDocument, CXLibraryAssets
from charts import bar_chart

app = FastAPI()


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    library = CXLibraryAssets.current().tags()
    chart = CXHtmlDocument(bar_chart(), fill_to_width=True).fragment()
    return f"<!DOCTYPE html><html><head>{library}</head><body><h1>A first chart</h1>{chart}</body></html>"
```

Run with `uvicorn app:app` and open <http://127.0.0.1:8000>. Read the
[FastAPI guide](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/fastapi/README.md).

</details>

<details>
<summary><b>Jupyter</b>: <code>pip install "canvasxpress[jupyter]"</code></summary>

A notebook shows the charts inline, one cell at a time, so it looks different from the web apps. The example notebook
tells the story one cell at a time and ends with the two hemispheres side by side:

<img src="https://raw.githubusercontent.com/docinfosci/canvasxpress-python/main/examples/jupyter/screenshot.png" alt="The A Warming World notebook in JupyterLab, with warming stripes and an anomaly bar chart in cell outputs" width="800">

A `CanvasXpress` object that is the last expression of a cell renders on its own. Use `graph()` for options such as
`fill_to_width`, or to show several charts from one cell:

```python
from canvasxpress.plot import graph
from charts import bar_chart

graph(bar_chart(), fill_to_width=True)
```

Open `warming.ipynb` in JupyterLab, VS Code or PyCharm. Read the
[Jupyter guide](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/jupyter/README.md).

</details>

<details>
<summary><b>A Python script or console</b>: <code>pip install canvasxpress</code></summary>

With no framework, `show_in_browser()` writes a page and opens it in the default browser. `CXBrowserPopup` and
`CXHtmlDocument` arrange several charts on one page.

```python
from canvasxpress.plot import show_in_browser
from charts import bar_chart

show_in_browser(bar_chart())
```

Run with `python app.py`. Read the
[script guide](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/script/README.md).

</details>

<details>
<summary><b>The RStudio IDE Viewer pane</b>: <code>pip install "canvasxpress[rstudio]"</code></summary>

When Python runs inside RStudio, through reticulate, `graph()` detects the IDE and shows the chart in the Viewer pane,
one page per call. Shiny for Python apps run from RStudio's **Run App** button render as Shiny outputs.

<img src="https://raw.githubusercontent.com/docinfosci/canvasxpress-python/main/examples/rstudio/screenshot.png" alt="The anomaly bar chart filling RStudio's Viewer pane" width="600">

```python
from canvasxpress.plot import graph
from charts import bar_chart

graph(bar_chart(), fill_to_width=True, fill_to_height=True)  # fills the Viewer pane
```

Run `examples/rstudio/setup.bat` (Windows) or `sh examples/rstudio/setup.sh` (macOS, Linux), which creates the
Python environment with uv and writes an RStudio project for it, then open `examples/rstudio/warming.Rproj` in
RStudio and **Source** `warming.py`. Read the
[RStudio guide](https://github.com/docinfosci/canvasxpress-python/blob/main/examples/rstudio/README.md).

</details>

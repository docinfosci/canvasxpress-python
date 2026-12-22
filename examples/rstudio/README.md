# CanvasXpress in the RStudio IDE

**Explore interactive charts from Python in RStudio's Viewer pane, and run Shiny for Python dashboards from the
IDE.**

![The warming bar chart as RStudio's Viewer pane shows it](screenshot.png)

RStudio runs Python as well as R. Through the [reticulate](https://rstudio.github.io/reticulate/) package, a Python
script in RStudio runs line by line in the Console, much like R. This guide walks through
[`warming.py`](warming.py), a script that tells the story of NASA's global temperature record since 1880. It prints
a region's headline numbers in the Console and shows two CanvasXpress charts in the Viewer pane: a set of
*warming stripes*, one coloured stripe per year, and a bar chart of each year's difference from the 1951-1980
average.

The guide also shows how to run the [Shiny for Python dashboard](../shiny/README.md) from RStudio, and how to preview
the Viewer pages without RStudio, such as to check a change.

- [What you need](#what-you-need)
- [Set up RStudio for Python](#set-up-rstudio-for-python)
- [Run the example](#run-the-example)
- [The data](#the-data)
- [Step 1: Load the data and define the charts](#step-1-load-the-data-and-define-the-charts)
- [Step 2: Show the charts in the Viewer](#step-2-show-the-charts-in-the-viewer)
- [Run the Shiny for Python dashboard in RStudio](#run-the-shiny-for-python-dashboard-in-rstudio)
- [Preview the Viewer without RStudio](#preview-the-viewer-without-rstudio)
- [How it works](#how-it-works)
- [Troubleshooting](#troubleshooting)
- [Learn more](#learn-more)

## What you need

| | |
|---|---|
| RStudio Desktop | [posit.co/download/rstudio-desktop](https://posit.co/download/rstudio-desktop/); on Windows the ZIP edition runs without an installer |
| R | 4.x, with the `reticulate` and `rstudioapi` packages |
| Python | 3.8 or newer |
| Packages | `pip install "canvasxpress[rstudio]"` (includes `rpy2`, which the Viewer needs, plus the Jupyter and Shiny extras) |

Install the R packages from the RStudio Console:

```r
install.packages(c("reticulate", "rstudioapi"))
```

## Set up RStudio for Python

RStudio runs Python with the interpreter reticulate is given, so choose the one where canvasxpress is installed:

1. Open the repository folder as a project (**File > Open Project...**, or **New Project > Existing Directory**),
   so that the working directory is the repository root.
2. Choose **Tools > Global Options > Python** (or **Tools > Project Options > Python** for this project only),
   select **Select...**, and pick the interpreter, such as the project's `.venv`. On Windows that is
   `.venv\Scripts\python.exe`; on macOS and Linux, `.venv/bin/python`.
3. Restart R (**Session > Restart R**) so that reticulate picks up the new interpreter.

Alternatively, set `RETICULATE_PYTHON` to the interpreter's path in the project's `.Renviron` file. Without either,
reticulate uses a `.venv` in the working directory, so opening the repository as a project is often enough. Check
the choice with `reticulate::py_config()`.

## Run the example

Open [`warming.py`](warming.py) in RStudio, then either:

- run it a line or selection at a time with **Ctrl+Enter** (**Cmd+Enter** on macOS), which starts a Python session in
  the Console the first time, or
- run all of it with **Source** (**Ctrl+Shift+S**).

The Console prints the region's headline numbers:

```
A Warming World: Global
  Warmest year          2024  +1.28 °C
  Last 10 years     +1.01 °C  average difference
  Since 1880-1909   +1.27 °C  of warming
```

and the Viewer pane shows the warming stripes and then the bar chart. Use the Viewer's back and forward arrows to
step between them, its **Show in new window** button to open the current chart in your browser, and the chart's own
toolbar to filter, zoom or download it. Change `REGION` at the top of the script to `"Northern Hemisphere"` or
`"Southern Hemisphere"` and run it again to look at a hemisphere.

## The data

`examples/data/global_temperature.csv` is a snapshot of NASA's GISTEMP v4 record: for each year since 1880, the
annual mean surface temperature of the globe and of each hemisphere, as the difference (*anomaly*) in °C from the
1951-1980 average. See [`examples/data/README.md`](../data/README.md) for the source and citation.

`find_data()` locates the file whether the script runs as a file or line by line in the Console, where Python has no
`__file__`: it searches the script's folder, or else the working directory, and the folders above it.

## Step 1: Load the data and define the charts

The chart code is the same in every example. `stripes_chart()` draws the stripes as a one-row heatmap, with one cell
per year coloured by ColorBrewer's red-blue diverging palette. `anomaly_chart()` draws one bar per year, coloured by
the same palette through `colorBy`. The years are written as text with a trailing space because CanvasXpress reads
numeric sample names as numbers and labels the axis from them.

```python
df = pd.read_csv(find_data())
years = [f"{year} " for year in df["Year"]]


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
            "smpLabelInterval": 10,
            "title": "Difference from the 1951-1980 average",
            ...
        },
        width=1000,
        height=420,
    )
```

## Step 2: Show the charts in the Viewer

```python
graph(stripes_chart(REGION), fill_to_width=True, fill_to_height=True)
graph(anomaly_chart(REGION), fill_to_width=True, fill_to_height=True)
```

`graph()` recognizes the RStudio IDE and shows the chart in the Viewer pane, one page per call. With
`fill_to_width` and `fill_to_height` the chart takes the whole pane and is redrawn at the pane's new size whenever you
resize it. Without them it keeps its configured 1000 x 420 pixels.

## Run the Shiny for Python dashboard in RStudio

The [Shiny for Python example](../shiny/README.md) is a complete dashboard of the same charts, with a region menu and
summary tiles. RStudio runs Shiny for Python apps directly:

1. Open [`examples/shiny/app.py`](../shiny/app.py).
2. Select **Run App** above the editor. RStudio starts the app with the interpreter chosen above and shows it in the
   Viewer pane. Use the Viewer's **Show in new window** button to open it in your browser.
3. Stop the app from the Console when you are done, as you would stop any running R command.

The charts in the app are Shiny outputs: `graph()` sees the running Shiny session and returns a Shiny widget, rather
than opening Viewer pages. A running app always takes precedence over the IDE, so the same code works in RStudio and
outside it. See the [Shiny guide](../shiny/README.md) for how the app is built.

## Preview the Viewer without RStudio

[`preview_viewer.R`](preview_viewer.R) runs `warming.py` the way RStudio does, without the IDE. Python is hosted by R
through reticulate with `RSTUDIO` set, and RStudio's Viewer is replaced by a recorder that keeps each page `graph()`
shows:

```shell
# from the repository root, with the Python that has canvasxpress
RETICULATE_PYTHON=.venv/bin/python Rscript examples/rstudio/preview_viewer.R

# Windows (PowerShell)
$env:RETICULATE_PYTHON = ".venv\Scripts\python.exe"; Rscript examples/rstudio/preview_viewer.R
```

The pages are saved as `examples/rstudio/.capture/viewer-1.html` and `viewer-2.html`; open them in a browser. This
is how [`examples/capture.py`](../capture.py) makes the screenshot above, and a quick way to check a change to the
script or to canvasxpress itself on a machine without RStudio.

## How it works

- **Detection.** RStudio sets the `RSTUDIO` environment variable in its R sessions, and Python run by reticulate
  inherits it. `graph()` checks for running apps first: Jupyter, NiceGUI, Dash, Shiny and Streamlit. It then checks
  for RStudio, so an app running inside the IDE still renders for its framework.
- **The Viewer.** For RStudio, `graph()` writes the chart as a complete HTML page in R's temporary folder and calls
  R's `rstudioapi::viewer()` on it through [rpy2](https://rpy2.github.io/), which is why the `rstudio` extra
  includes `rpy2`. The page loads the CanvasXpress library from its CDN, so the Viewer needs network access.
- **Filling the pane.** `fill_to_width` and `fill_to_height` are features of canvasxpress, not of the CanvasXpress
  library: a small script watches the chart's container and redraws the chart at its size with `setDimensions`.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `lexical error: invalid char in json text` and `Installation of Python not found, Python bindings not loaded` | No interpreter is chosen and the working directory is outside the repository, so reticulate asked `uv` for a Python, and `uv`'s warnings (such as about a broken `python3.12.exe` on the `PATH`) broke the reply. Restart R (**Session > Restart R**), then choose the interpreter as in [Set up RStudio for Python](#set-up-rstudio-for-python), or `setwd()` to the repository, where reticulate finds `.venv` by itself. |
| `ModuleNotFoundError: No module named 'canvasxpress'` in the Console | reticulate is using another Python. Choose the interpreter as in [Set up RStudio for Python](#set-up-rstudio-for-python), and restart R. Check with `reticulate::py_config()`. |
| `The RStudio viewer requires rpy2` | Install the extra in the interpreter RStudio uses: `pip install "canvasxpress[rstudio]"`. |
| `Error importing in API mode ... Trying to import in ABI mode.` in the Console | A harmless message from rpy2 on Windows, where its compiled API module is not available. The Viewer still works. |
| `'sh' is not recognized as an internal or external command` | Also harmless: rpy2 looks for a POSIX shell to ask R for its settings, then falls back. |
| `FileNotFoundError: examples/data/global_temperature.csv not found` | The working directory is outside the repository. Open the repository as a project, or **Session > Set Working Directory**. |
| The Viewer stays blank | The page loads CanvasXpress from its CDN: check the network, or open the page in a browser with **Show in new window** and look at its console. |
| `graph()` cannot identify the target context | Python is running outside RStudio, such as in a terminal. Use [`examples/script`](../script/README.md) there, or `preview_viewer.R` to see the Viewer pages. |

## Learn more

- [Python in RStudio](https://docs.posit.co/ide/user/ide/guide/environments/py/python.html) and
  [reticulate](https://rstudio.github.io/reticulate/)
- [Shiny for Python in RStudio](https://shiny.posit.co/py/docs/install-create-run.html)
- [The CanvasXpress chart gallery](https://www.canvasxpress.org/examples.html)
- The other examples, listed in the project [README](../../README.md#application-notebook-and-console-examples)

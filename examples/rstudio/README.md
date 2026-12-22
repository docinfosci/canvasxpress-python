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
- [In your own project](#in-your-own-project)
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
| R | 4.x, from [cran.r-project.org](https://cran.r-project.org/) |
| Python | 3.8 or newer, with `pip install "canvasxpress[rstudio]"` (includes `rpy2`, which the Viewer needs) |

You do not need to know R. RStudio uses R behind the scenes to run Python, through two R packages that you
install once in [step 2](#step-2-install-two-r-packages-once).

## Set up RStudio for Python

These steps are for this repository, which you have set up with one of its setup scripts (they create the `.venv`
folder with canvasxpress installed). For your own project, see [In your own project](#in-your-own-project).

### Step 1: Open the project

1. Start RStudio.
2. Choose **File > Open Project...**.
3. Go to the repository folder, select **`canvasxpress-python.Rproj`**, and select **Open**.

RStudio restarts in the repository. Its name appears at the top right of the window, and the **Files** pane (bottom
right) lists the repository's files. You can also start RStudio straight into the project from a terminal, for
example on Windows:

```shell
"C:\path\to\RStudio\rstudio.exe" "C:\path\to\canvasxpress-python\canvasxpress-python.Rproj"
```

The repository's [`.Rprofile`](../../.Rprofile) runs whenever R starts in it, and tells R to use the Python in
`.venv`. There is nothing to choose in RStudio's settings.

### Step 2: Install two R packages, once

Click in the **Console** pane (bottom left, where the `>` prompt is), paste this line and press **Enter**:

```r
install.packages(c("reticulate", "rstudioapi"))
```

`reticulate` runs Python inside RStudio and `rstudioapi` lets Python show pages in the Viewer. If RStudio asks
whether to use a personal library, answer **Yes**. You only do this once per computer.

### Step 3: Check that RStudio found the right Python

In the Console, run:

```r
reticulate::py_config()
```

The first line, `python:`, should end in `.venv/Scripts/python.exe` (Windows) or `.venv/bin/python` (macOS,
Linux). If it shows another Python, or an error, see [Troubleshooting](#troubleshooting).

## Run the example

1. In the **Files** pane, open `examples`, then `rstudio`, and click **`warming.py`**. It opens in the editor (top
   left).
2. Select **Source** at the top right of the editor, or press **Ctrl+Shift+S** (**Cmd+Shift+S** on macOS).

RStudio runs the script with `reticulate::source_python(...)`, which you see in the Console, and the Console prints
the region's headline numbers:

```
A Warming World: Global
  Warmest year          2024  +1.28 °C
  Last 10 years     +1.01 °C  average difference
  Since 1880-1909   +1.27 °C  of warming
```

and the **Viewer** pane (bottom right) shows the warming stripes and then the bar chart. Use the Viewer's back and
forward arrows to step between them, its **Show in new window** button to open the current chart in your browser,
and the chart's own toolbar to filter, zoom or download it. Drag the pane's edges: the chart redraws to fill it.

To run the script a piece at a time instead, put the cursor on a line, or select some lines, and press
**Ctrl+Enter** (**Cmd+Enter** on macOS). The Console then switches to Python, and its prompt becomes `>>>`; type
`exit` there to return it to R. To look at a hemisphere, change `REGION` near the top of the script to
`"Northern Hemisphere"` or `"Southern Hemisphere"` and run it again.

## In your own project

To use canvasxpress from RStudio in a project of your own, give RStudio a Python with canvasxpress installed:

1. Create a virtual environment in your project folder named `.venv` and install the package in it, for example
   `python -m venv .venv`, then `.venv\Scripts\pip install "canvasxpress[rstudio]"` (Windows) or
   `.venv/bin/pip install "canvasxpress[rstudio]"` (macOS, Linux).
2. Open the folder as an RStudio project: **File > New Project... > Existing Directory**, choose the folder, and
   select **Create Project**. reticulate uses a `.venv` in the project folder by itself.
3. Install the two R packages as in [step 2](#step-2-install-two-r-packages-once), and check with
   `reticulate::py_config()` as in [step 3](#step-3-check-that-rstudio-found-the-right-python).

To use a Python elsewhere instead, choose it in **Tools > Project Options > Python > Select...**, then restart R
(**Session > Restart R**).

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
| `lexical error: invalid char in json text` and `Installation of Python not found, Python bindings not loaded` | No interpreter is chosen and the working directory is outside the repository, so reticulate asked `uv` for a Python, and `uv`'s warnings (such as about a broken `python3.12.exe` on the `PATH`) broke the reply. Open `canvasxpress-python.Rproj` (**File > Open Project...**), which restarts R in the repository with its `.venv`. In your own project, see [In your own project](#in-your-own-project). |
| `ModuleNotFoundError: No module named 'canvasxpress'` in the Console | reticulate is using a Python without canvasxpress. Check with `reticulate::py_config()`. Open the project as in [step 1](#step-1-open-the-project); if `.venv` is missing, run the repository's setup script first. |
| `The RStudio viewer requires rpy2` | Install the extra in the interpreter RStudio uses: `pip install "canvasxpress[rstudio]"`. |
| `Error importing in API mode ... Trying to import in ABI mode.` in the Console | A harmless message from rpy2 on Windows, where its compiled API module is not available. The Viewer still works. |
| `'sh' is not recognized as an internal or external command` | Also harmless: rpy2 looks for a POSIX shell to ask R for its settings, then falls back. |
| `FileNotFoundError: examples/data/global_temperature.csv not found` | The working directory is outside the repository. Open the project as in [step 1](#step-1-open-the-project). |
| The Viewer stays blank | The page loads CanvasXpress from its CDN: check the network, or open the page in a browser with **Show in new window** and look at its console. |
| `graph()` cannot identify the target context | Python is running outside RStudio, such as in a terminal. Use [`examples/script`](../script/README.md) there, or `preview_viewer.R` to see the Viewer pages. |

## Learn more

- [Python in RStudio](https://docs.posit.co/ide/user/ide/guide/environments/py/python.html) and
  [reticulate](https://rstudio.github.io/reticulate/)
- [Shiny for Python in RStudio](https://shiny.posit.co/py/docs/install-create-run.html)
- [The CanvasXpress chart gallery](https://www.canvasxpress.org/examples.html)
- The other examples, listed in the project [README](../../README.md#application-notebook-and-console-examples)

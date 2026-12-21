"""
A Warming World: NASA's global temperature record, in the RStudio IDE.

Open this file in RStudio with a Python interpreter selected for reticulate
(Tools > Global Options > Python), then run it line by line (Ctrl+Enter) or all
at once (Ctrl+Shift+S, or Source). Each graph() call shows its chart in the
Viewer pane; the Viewer's arrows step back and forth between them.

    pip install "canvasxpress[rstudio]"

Change REGION below to look at a hemisphere. Outside RStudio, preview_viewer.R
runs this script the way RStudio does and keeps the Viewer pages.
"""

from pathlib import Path

import pandas as pd

from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph

REGION = "Global"  # or "Northern Hemisphere", "Southern Hemisphere"


def find_data() -> Path:
    """The data file, whether this runs as a file or line by line in the console."""
    here = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
    for folder in (here, *here.parents):
        for candidate in (
            folder / "data" / "global_temperature.csv",
            folder / "examples" / "data" / "global_temperature.csv",
        ):
            if candidate.exists():
                return candidate
    raise FileNotFoundError(
        "examples/data/global_temperature.csv not found: open the repository as"
        " the RStudio project, or set the working directory to it"
    )


# ColorBrewer's red-blue diverging palette, from cooler to warmer.
SPECTRUM = [
    "#053061", "#2166ac", "#4393c3", "#92c5de", "#d1e5f0", "#f7f7f7",
    "#fddbc7", "#f4a582", "#d6604d", "#b2182b", "#67001f",
]  # fmt: skip

df = pd.read_csv(find_data())
# Years as text: CanvasXpress reads numeric sample names as numbers and labels
# the axis from them, starting a year early.
years = [f"{year} " for year in df["Year"]]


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


def anomaly_chart(region: str) -> CanvasXpress:
    """Each year's difference from the 1951-1980 average, as coloured bars."""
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


def facts(region: str) -> list:
    """Three headline numbers for a region."""
    series = df.set_index("Year")[region]
    recent = series.tail(10).mean()
    return [
        ("Warmest year", f"{series.idxmax()}", f"{series.max():+.2f} °C"),
        ("Last 10 years", f"{recent:+.2f} °C", "average difference"),
        ("Since 1880-1909", f"{recent - series.head(30).mean():+.2f} °C", "of warming"),
    ]


# The headline numbers, in the Console.
print(f"A Warming World: {REGION}")
for label, value, note in facts(REGION):
    print(f"  {label:<16} {value:>9}  {note}")

# Each chart in the Viewer pane, filling it and following it as it resizes.
graph(stripes_chart(REGION), fill_to_width=True, fill_to_height=True)
graph(anomaly_chart(REGION), fill_to_width=True, fill_to_height=True)

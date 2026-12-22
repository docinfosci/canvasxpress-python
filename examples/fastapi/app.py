"""
A Warming World: NASA's global temperature record in FastAPI.

Run from the repository root:

    pip install canvasxpress fastapi uvicorn jinja2
    python examples/fastapi/app.py

then open http://127.0.0.1:8000.
"""

import os
from pathlib import Path

import pandas as pd
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.context import CXHtmlDocument, CXLibraryAssets

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "global_temperature.csv"
REGIONS = ["Global", "Northern Hemisphere", "Southern Hemisphere"]

# ColorBrewer's red-blue diverging palette, from cooler to warmer.
SPECTRUM = [
    "#053061", "#2166ac", "#4393c3", "#92c5de", "#d1e5f0", "#f7f7f7",
    "#fddbc7", "#f4a582", "#d6604d", "#b2182b", "#67001f",
]  # fmt: skip

df = pd.read_csv(DATA)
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


def chart_html(chart: CanvasXpress) -> str:
    """The chart's canvas and the script that draws it at the width of its card."""
    return CXHtmlDocument(chart, fill_to_width=True).fragment()


app = FastAPI(title="A Warming World")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
templates = Jinja2Templates(directory=HERE / "templates")


@app.get("/", response_class=HTMLResponse)
def index(request: Request, region: str = "Global"):
    # Only a known region is used; anything else shows the globe.
    if region not in REGIONS:
        region = "Global"

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "regions": REGIONS,
            "region": region,
            "spectrum": SPECTRUM,
            "tiles": facts(region),
            "library": CXLibraryAssets.current().tags(),
            "stripes": chart_html(stripes_chart(region)),
            "anomaly": chart_html(anomaly_chart(region)),
        },
    )


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", "8000")))

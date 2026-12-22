"""
A Warming World: NASA's global temperature record in NiceGUI.

Run from the repository root (Python 3.8+; the nicegui extra installs the
newest NiceGUI your Python supports):

    pip install "canvasxpress[nicegui]"
    python examples/nicegui/app.py

then open http://127.0.0.1:8080.
"""

import os
from pathlib import Path

import pandas as pd
from nicegui import ui

from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph

DATA = Path(__file__).resolve().parent.parent / "data" / "global_temperature.csv"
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


@ui.page("/")
def index():
    ui.colors(primary="#2166ac")
    ui.query("body").style("background-color: #f5f7fa")

    with ui.header().classes("items-center bg-[#0b1f3a] q-px-lg"):
        ui.label("A Warming World").classes("text-h5 text-weight-medium")
        ui.label("NASA's global temperature record, 1880 to today").classes(
            "text-subtitle1 text-blue-2 q-ml-md gt-xs"
        )
    # A thin band of the palette under the header.
    ui.html(
        '<div style="height:6px;background:linear-gradient(90deg,'
        + ",".join(SPECTRUM)
        + ')"></div>'
    ).classes("w-full absolute-top")

    with ui.left_drawer(bordered=True).classes("bg-white q-pa-md").props("width=240"):
        ui.label("Region").classes("text-overline text-grey-7")
        region = ui.radio(REGIONS, value="Global").props("color=primary")
        ui.separator().classes("q-my-md")
        ui.label("About the data").classes("text-overline text-grey-7")
        ui.markdown(
            "Annual mean surface temperature, as the difference from the "
            "1951-1980 average. Source: "
            "[NASA GISTEMP v4](https://data.giss.nasa.gov/gistemp/)."
        ).classes("text-body2 text-grey-8")

    with ui.row().classes("w-full q-gutter-md no-wrap"):
        tiles = []
        for _ in range(3):
            with ui.card().classes("flex-1 q-pa-md"):
                label = ui.label().classes("text-overline text-grey-7")
                value = ui.label().classes("text-h4 text-weight-bold text-[#b2182b]")
                note = ui.label().classes("text-caption text-grey-7")
                tiles.append((label, value, note))

    with ui.card().classes("w-full"):
        stripes = graph(stripes_chart("Global"), fill_to_width=True)
    with ui.card().classes("w-full"):
        anomaly = graph(anomaly_chart("Global"), fill_to_width=True)

    def show(name: str) -> None:
        for (label, value, note), (a, b, c) in zip(tiles, facts(name)):
            label.text, value.text, note.text = a, b, c
        stripes.canvas = stripes_chart(name)
        anomaly.canvas = anomaly_chart(name)

    region.on_value_change(lambda event: show(event.value))
    show("Global")


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        title="A Warming World",
        port=int(os.environ.get("PORT", "8080")),
        reload=False,
    )

"""
A Warming World: NASA's global temperature record in Dash.

Run from the repository root:

    pip install "canvasxpress[dash]"
    python examples/dash/app.py

then open http://127.0.0.1:8050.
"""

import os
from pathlib import Path

import pandas as pd
from dash import Dash, Input, Output, callback, dcc, html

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


def tiles(region: str) -> list:
    """The headline numbers as three cards."""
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
        # A thin band of the palette under the header.
        html.Div(
            className="band",
            style={"background": f"linear-gradient(90deg, {', '.join(SPECTRUM)})"},
        ),
        html.Div(
            [
                html.Nav(
                    [
                        html.Div("Region", className="overline"),
                        dcc.RadioItems(
                            id="region",
                            options=REGIONS,
                            value="Global",
                            className="menu",
                        ),
                        html.Hr(),
                        html.Div("About the data", className="overline"),
                        dcc.Markdown(
                            "Annual mean surface temperature, as the difference from "
                            "the 1951-1980 average. Source: "
                            "[NASA GISTEMP v4](https://data.giss.nasa.gov/gistemp/).",
                            className="about",
                        ),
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


@callback(
    Output("tiles", "children"),
    Output("stripes-card", "children"),
    Output("anomaly-card", "children"),
    Input("region", "value"),
    prevent_initial_call=True,
)
def show(region: str):
    """Redraws the tiles and both charts for the chosen region."""
    return (
        tiles(region),
        graph(stripes_chart(region), fill_to_width=True),
        graph(anomaly_chart(region), fill_to_width=True),
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8050")), debug=False)

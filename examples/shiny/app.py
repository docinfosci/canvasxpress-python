"""
A Warming World: NASA's global temperature record in Shiny for Python.

Run from the repository root (Python 3.8+):

    pip install "canvasxpress[shiny]"
    shiny run examples/shiny/app.py

then open http://127.0.0.1:8000.
"""

from pathlib import Path

import pandas as pd
from shiny import App, render, ui

from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph
from canvasxpress.render.shiny import output_canvasxpress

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


# The look: a dark header with a band of the palette under it, a light page,
# and the palette's blue and red for the controls and headline numbers.
STYLE = """
.bslib-page-sidebar > .navbar {
  background-color: #0b1f3a;
  border-bottom: 6px solid;
  border-image: var(--palette-band) 1;
  padding: 0.9rem 0.5rem;
}
.app-title { color: #fff; font-size: 1.5rem; font-weight: 500; margin: 0; }
.app-subtitle { color: #bbdefb; margin-left: 1rem; }
.bslib-page-main {
  background-color: #f5f7fa;
  display: flex; flex-direction: column; gap: 1rem;
}
.bslib-page-main > * { flex-shrink: 0; }
.overline {
  color: #757575; font-size: 0.75rem; font-weight: 500;
  letter-spacing: 0.12em; text-transform: uppercase;
}
.form-check-input:checked { background-color: #2166ac; border-color: #2166ac; }
.tile .value-box-area { padding-top: 0.75rem; padding-bottom: 0.75rem; }
.tile .value-box-title { color: #757575; font-size: 0.75rem; letter-spacing: 0.1em; }
.tile .value-box-value { color: #b2182b; font-weight: 700; }
.tile-note { color: #757575; font-size: 0.8rem; margin: 0; }
.bslib-sidebar-layout > .sidebar { font-size: 0.9rem; }
"""
# The palette as a CSS gradient, for the band under the header.
STYLE += (
    ":root { --palette-band: linear-gradient(90deg, " + ", ".join(SPECTRUM) + "); }"
)

app_ui = ui.page_sidebar(
    ui.sidebar(
        ui.input_radio_buttons(
            "region", ui.span("Region", class_="overline"), REGIONS, selected="Global"
        ),
        ui.hr(),
        ui.span("About the data", class_="overline"),
        ui.markdown(
            "Annual mean surface temperature, as the difference from the "
            "1951-1980 average. Source: "
            "[NASA GISTEMP v4](https://data.giss.nasa.gov/gistemp/)."
        ),
        width=240,
        bg="#ffffff",
    ),
    ui.head_content(ui.tags.style(STYLE)),
    ui.output_ui("tiles"),
    # An output's ID must differ from its chart's render_to: both become element IDs.
    ui.card(output_canvasxpress("stripes_view")),
    ui.card(output_canvasxpress("anomaly_view")),
    title=ui.div(
        ui.h1("A Warming World", class_="app-title"),
        ui.span(
            "NASA's global temperature record, 1880 to today", class_="app-subtitle"
        ),
        class_="d-flex align-items-baseline",
    ),
    window_title="A Warming World",
)


def server(input, output, session):
    @render.ui
    def tiles():
        return ui.layout_columns(
            *[
                ui.value_box(
                    label, value, ui.p(note, class_="tile-note"), class_="tile"
                )
                for label, value, note in facts(input.region())
            ]
        )

    @render.ui
    def stripes_view():
        return graph(stripes_chart(input.region()), fill_to_width=True)

    @render.ui
    def anomaly_view():
        return graph(anomaly_chart(input.region()), fill_to_width=True)


app = App(app_ui, server)

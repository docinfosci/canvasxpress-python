"""
A Warming World: NASA's global temperature record, from a plain Python script.

Prints a region's headline numbers and opens its two charts in your default
browser, as one page. Run from the repository root (Python 3.8+):

    pip install canvasxpress
    python examples/script/app.py                          # the globe
    python examples/script/app.py "Northern Hemisphere"    # or a hemisphere
    python examples/script/app.py --output warming.html    # save a page to share

`--no-browser` saves the page to examples/script/.capture/warming.html instead
of opening it, for examples/capture.py.
"""

import argparse
from pathlib import Path

import pandas as pd

from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.context import CXHtmlDocument, write_html_file
from canvasxpress.render.popup import CXBrowserPopup

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "global_temperature.csv"
CAPTURE = HERE / ".capture" / "warming.html"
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


def main() -> None:
    parser = argparse.ArgumentParser(
        description="NASA's global temperature record as warming stripes and bars."
    )
    parser.add_argument(
        "region", nargs="?", default="Global", choices=REGIONS, help="default: Global"
    )
    parser.add_argument(
        "--output", type=Path, help="save the page to this file instead of opening it"
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help=f"save the page to {CAPTURE.relative_to(HERE.parent.parent)}",
    )
    args = parser.parse_args()

    print(f"A Warming World: {args.region}")
    for label, value, note in facts(args.region):
        print(f"  {label:<16} {value:>9}  {note}")

    charts = [stripes_chart(args.region), anomaly_chart(args.region)]
    output = CAPTURE if args.no_browser else args.output

    if output is None:
        # Writes the page to the temporary folder and opens it in a new window.
        page = CXBrowserPopup(*charts).render(
            columns=1, fill_to_width=True, fill_to_height=True
        )
        print(f"Opened {page}")
    else:
        # The same page as a file that you keep: open it, email it, publish it.
        document = CXHtmlDocument(
            charts,
            columns=1,
            fill_to_width=True,
            fill_to_height=True,
            title=f"A Warming World: {args.region}",
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        print(f"Saved {write_html_file(document.page(), output)}")


if __name__ == "__main__":
    main()

"""
A Warming World: NASA's global temperature record in Streamlit.

Run from the repository root:

    pip install "canvasxpress[streamlit]"
    streamlit run examples/streamlit/app.py

then open http://localhost:8501.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import graph

# Must come first: older Streamlit releases reject it after any other st call.
st.set_page_config(page_title="A Warming World", layout="wide")

DATA = Path(__file__).resolve().parent.parent / "data" / "global_temperature.csv"
REGIONS = ["Global", "Northern Hemisphere", "Southern Hemisphere"]

# ColorBrewer's red-blue diverging palette, from cooler to warmer.
SPECTRUM = [
    "#053061", "#2166ac", "#4393c3", "#92c5de", "#d1e5f0", "#f7f7f7",
    "#fddbc7", "#f4a582", "#d6604d", "#b2182b", "#67001f",
]  # fmt: skip

HEADER = """
<style>
  [data-testid="stMetricValue"] { color: #b2182b; font-weight: 700; }
</style>
<div style="background:#0b1f3a;color:#fff;border-radius:0.5rem;overflow:hidden">
  <div style="padding:1rem 1.5rem;display:flex;align-items:baseline;gap:1rem;flex-wrap:wrap">
    <span style="font-size:1.6rem;font-weight:600">A Warming World</span>
    <span style="font-size:1rem;color:#bbdefb">
      NASA's global temperature record, 1880 to today</span>
  </div>
  <div style="height:6px;background:linear-gradient(90deg,{stops})"></div>
</div>
""".replace("{stops}", ",".join(SPECTRUM))


@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    """Reads the CSV once; later reruns reuse the cached frame."""
    return pd.read_csv(path)


df = load_data(DATA)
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


# Every interaction reruns this script from here down with the new choice.
with st.sidebar:
    region = st.radio("Region", REGIONS)
    st.divider()
    st.caption("About the data")
    st.markdown(
        "Annual mean surface temperature, as the difference from the "
        "1951-1980 average. Source: "
        "[NASA GISTEMP v4](https://data.giss.nasa.gov/gistemp/)."
    )

st.html(HEADER)

for column, (label, value, note) in zip(st.columns(3), facts(region)):
    with column.container(border=True):
        st.metric(label, value)
        st.caption(note)

with st.container(border=True):
    graph(stripes_chart(region), fill_to_width=True, key="stripes")
with st.container(border=True):
    graph(anomaly_chart(region), fill_to_width=True, key="anomaly")

"""
Refreshes global_temperature.csv from NASA's GISTEMP v4 tables.

The examples read the committed snapshot, so they run offline and their
screenshots stay reproducible. Run this to bring the snapshot up to date:

    python examples/data/refresh_data.py

Only years with a complete annual (January to December) mean are kept, so the
current year appears once it has ended.
"""

import csv
import io
import urllib.request
from pathlib import Path

SOURCE = "https://data.giss.nasa.gov/gistemp/tabledata_v4/{table}.Ts+dSST.csv"
TABLES = {
    "Global": "GLB",
    "Northern Hemisphere": "NH",
    "Southern Hemisphere": "SH",
}
OUTPUT = Path(__file__).with_name("global_temperature.csv")


def annual_means(table: str) -> dict:
    """
    Returns:
        A mapping of year to that year's January-December mean anomaly, in
        degrees Celsius relative to 1951-1980, for one GISTEMP table.
    """
    with urllib.request.urlopen(SOURCE.format(table=table), timeout=60) as response:
        text = response.read().decode("utf-8")
    lines = text.splitlines()
    header = next(i for i, line in enumerate(lines) if line.startswith("Year,"))
    means = {}
    for row in csv.DictReader(io.StringIO("\n".join(lines[header:]))):
        value = row.get("J-D", "").strip()
        if row["Year"].isdigit() and value and "*" not in value:
            means[int(row["Year"])] = float(value)
    return means


def main() -> None:
    columns = {name: annual_means(table) for name, table in TABLES.items()}
    years = sorted(set.intersection(*(set(means) for means in columns.values())))
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Year", *columns])
        for year in years:
            writer.writerow([year, *(f"{columns[name][year]:.2f}" for name in columns)])
    print(f"Wrote {OUTPUT.name}: {years[0]}-{years[-1]}, {len(years)} years")


if __name__ == "__main__":
    main()

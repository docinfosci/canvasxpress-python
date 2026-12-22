# Example data: global surface temperature

[`global_temperature.csv`](global_temperature.csv) is the data behind every example in this folder.

| Column | Meaning |
|---|---|
| `Year` | Calendar year, 1880 to the last complete year |
| `Global` | Global annual mean surface temperature anomaly, °C |
| `Northern Hemisphere` | The same for the Northern Hemisphere |
| `Southern Hemisphere` | The same for the Southern Hemisphere |

An anomaly is the difference from the 1951-1980 average. Each value is the January-December mean of
NASA's combined land-surface air and sea-surface water temperature analysis.

## Source

NASA Goddard Institute for Space Studies (GISS) Surface Temperature Analysis, version 4
([GISTEMP v4](https://data.giss.nasa.gov/gistemp/)), tables `GLB.Ts+dSST.csv`, `NH.Ts+dSST.csv` and
`SH.Ts+dSST.csv`. NASA data is not copyrighted in the United States; GISS asks that it be cited as:

> GISTEMP Team, 2026: GISS Surface Temperature Analysis (GISTEMP), version 4. NASA Goddard Institute for
> Space Studies. Dataset accessed 2026-12-21 at https://data.giss.nasa.gov/gistemp/.
>
> Lenssen, N., G.A. Schmidt, M. Hendrickson, P. Jacobs, M. Menne, and R. Ruedy, 2024: A GISTEMPv4
> observational uncertainty ensemble. *J. Geophys. Res. Atmos.*, **129**, no. 17, e2023JD040179,
> doi:10.1029/2023JD040179.

## Refreshing

The examples read this committed snapshot so that they run offline and their screenshots stay the
same. To bring it up to date, from the repository root:

```bash
python examples/data/refresh_data.py
```

Then update the access date above, and recapture the screenshots with `python examples/capture.py`.

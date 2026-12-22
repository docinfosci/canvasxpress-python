# CanvasXpress in FastAPI

**Serve a climate dashboard as plain, server-rendered HTML from an ASGI app, in about 140 lines of
Python, one template and one stylesheet.**

![A Warming World, built with FastAPI and CanvasXpress](screenshot.png)

This guide walks through [`app.py`](app.py), a [FastAPI](https://fastapi.tiangolo.com) app that tells
the story of NASA's global temperature record since 1880 with two CanvasXpress charts: a set of
*warming stripes*, one coloured stripe per year, and a bar chart of each year's difference from the
1951-1980 average. A side menu switches between the globe and each hemisphere.

FastAPI is best known for JSON APIs, but it serves HTML just as well. Here each menu entry is an
ordinary link, each click an ordinary `GET` request, and the app answers with a complete page rendered
from a Jinja2 template, with the charts' HTML built by canvasxpress. Along the way the guide covers
how to turn a chart into HTML with canvasxpress's own HTML layer, how FastAPI's templates, static files
and query parameters fit together, and how to accept a query parameter safely.

The [Flask version](../flask/README.md) of this example builds the same page. Both guides stand on
their own; the Flask guide goes deeper into a few concepts they share, and this one links to it where
it does.

- [What you need](#what-you-need)
- [Run the example](#run-the-example)
- [The data](#the-data)
- [Step 1: Load the data](#step-1-load-the-data)
- [Step 2: The warming stripes](#step-2-the-warming-stripes)
- [Step 3: Bars coloured by value](#step-3-bars-coloured-by-value)
- [Step 4: Turn a chart into HTML](#step-4-turn-a-chart-into-html)
- [Step 5: The app, templates and static files](#step-5-the-app-templates-and-static-files)
- [Step 6: The route](#step-6-the-route)
- [Step 7: The template](#step-7-the-template)
- [How it works](#how-it-works)
- [Going further](#going-further)
- [Troubleshooting](#troubleshooting)

## What you need

| | |
|---|---|
| Python | **3.8 or newer** |
| Packages | `canvasxpress`, `fastapi`, `uvicorn` and `jinja2` |
| Browser | Any current browser, with access to the CanvasXpress CDN |

```bash
pip install canvasxpress fastapi uvicorn jinja2
```

FastAPI does not install Jinja2 by itself; `fastapi.templating` needs it. (`pip install
"fastapi[standard]"` brings Jinja2 and Uvicorn along with other extras.) canvasxpress needs no FastAPI
extra: the HTML it produces works with any web framework. There is no JavaScript to build and nothing
to `npm install`.

## Run the example

From a clone of the repository:

```bash
python examples/fastapi/app.py
```

Uvicorn serves the app at <http://127.0.0.1:8000>; open it in your browser and pick a region in the side
menu. Set the `PORT` environment variable to use another port.

During development, run it with Uvicorn's reloader instead, which restarts the app when you save a file:

```bash
uvicorn app:app --reload --app-dir examples/fastapi
```

The files that make up the app:

```text
examples/fastapi/
├── app.py                # data, charts, the app and its route
├── templates/index.html  # the page, as a Jinja2 template
└── static/style.css      # the look
```

## The data

[`examples/data/global_temperature.csv`](../data/global_temperature.csv) holds the annual mean surface
temperature anomaly from NASA's [GISTEMP v4](https://data.giss.nasa.gov/gistemp/) analysis, from 1880
to the last complete year, for the globe and each hemisphere. An *anomaly* is the difference from a
baseline, here the 1951-1980 average, in degrees Celsius:

```text
Year,Global,Northern Hemisphere,Southern Hemisphere
1880,-0.17,-0.30,-0.04
...
2024,1.28,1.65,0.92
```

Every example reads this snapshot, so they run offline and look the same each time.
[`refresh_data.py`](../data/refresh_data.py) brings it up to date. See the
[data notes](../data/README.md) for the source and citation.

## Step 1: Load the data

```python
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "global_temperature.csv"
REGIONS = ["Global", "Northern Hemisphere", "Southern Hemisphere"]

df = pd.read_csv(DATA)
years = [f"{year} " for year in df["Year"]]
```

The CSV is read once, when the module is imported, and every request uses the same `DataFrame`. `HERE`
anchors every path to the app's own folder, so the app runs from any working directory.

The years become the charts' labels. They are kept as text, with a trailing space, because CanvasXpress
treats sample names that look like numbers as numbers, and its axis labels then start a year early.

`REGIONS` does double duty: it is the menu, and it is the list of values the app will accept from a
request (Step 6).

## Step 2: The warming stripes

Warming stripes, devised by climate scientist Ed Hawkins, drop the axes and numbers and keep only
colour: each year is a vertical stripe, blue for cooler and red for warmer. In CanvasXpress this is a
one-row heatmap.

```python
SPECTRUM = [
    "#053061", "#2166ac", "#4393c3", "#92c5de", "#d1e5f0", "#f7f7f7",
    "#fddbc7", "#f4a582", "#d6604d", "#b2182b", "#67001f",
]


def stripes_chart(region: str) -> CanvasXpress:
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
```

CanvasXpress data comes in an `x`/`y`/`z` structure. `y` is the numeric matrix: `vars` name its rows,
`smps` its columns, and `data` holds one list per row. A heatmap draws `vars` across and `smps` down,
so each year is a variable with a single value, and the region is the only sample.

| Setting | Effect |
|---|---|
| `render_to` | The chart's ID: the `id` of its `<canvas>` element, unique on the page |
| `colorSpectrum` | The colours from the lowest value to the highest: ColorBrewer's red-blue diverging palette |
| `heatmapCellBox: False` | No outline around each cell, so the stripes touch |
| `showSampleNames`, `showVariableNames: False` | No labels: the colour is the message |
| `showHeatmapIndicator: False` | No colour key |
| `width`, `height` | The chart's size in pixels; the width is overridden when the chart fills its container |

## Step 3: Bars coloured by value

The bar chart puts numbers to the stripes. Each bar is coloured by its own value, with the same
spectrum, so the two charts read together.

```python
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
```

Here the years are the samples, so the bars run left to right. `x` holds metadata about the samples:
one list per property, in sample order. `colorBy` names a property to colour by; a numeric property is
mapped onto `colorSpectrum`. `smpLabelInterval: 10` labels every tenth year.

The three headline tiles come from `facts(region)`, which returns `(label, value, note)` tuples such as
`("Warmest year", "2024", "+1.28 °C")`, plain text for the template to lay out.

## Step 4: Turn a chart into HTML

A `CanvasXpress` object is a description of a chart. To draw it, a page needs the CanvasXpress library
and stylesheet, a `<canvas>` element, and a little JavaScript that creates the chart on that canvas.
canvasxpress builds them in `canvasxpress.render.context`, the HTML layer its own renderers use:

```python
from canvasxpress.render.context import CXHtmlDocument, CXLibraryAssets


def chart_html(chart: CanvasXpress) -> str:
    """The chart's canvas and the script that draws it at the width of its card."""
    return CXHtmlDocument(chart, fill_to_width=True).fragment()
```

`CXHtmlDocument` arranges one or more charts, and `fragment()` returns them as one HTML string to place
inside a page: a small grid holding the `<canvas>`, then `<script>` elements that create the chart and,
with `fill_to_width=True`, keep it as wide as its container. The library is added once, in the page's
`<head>`, from `CXLibraryAssets.current().tags()`.

Every chart also has a lower-level `render_to_html_parts()` method, which returns a dictionary of the
bare canvas (`cx_canvas`) and the chart's JavaScript (`cx_js`). It is not a string: placed in an
f-string or template as it is, it prints the dictionary. Its parts work, but the `<script>` element,
the order after the library, filling the container and escaping `</script>` in chart data are then left
to you. `fragment()` does all of them, which is why this example uses it. The
[Flask guide](../flask/README.md#step-4-turn-a-chart-into-html) compares the two side by side and shows
the HTML a fragment contains.

## Step 5: The app, templates and static files

```python
app = FastAPI(title="A Warming World")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
templates = Jinja2Templates(directory=HERE / "templates")
```

- `app.mount()` serves the files in `static/` at `/static/...`. The `name="static"` lets the template
  build their URLs with `url_for('static', path='style.css')`.
- `Jinja2Templates` loads templates from `templates/`. It turns on Jinja2's autoescaping for `.html`
  files, so every `{{ ... }}` in the template is HTML-escaped unless it is marked safe.

## Step 6: The route

```python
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
```

**Query parameters are function parameters.** FastAPI reads `region` from the query string, as in
`/?region=Southern%20Hemisphere`, because it is a parameter that is not part of the path; its default
makes it optional. `request` is passed to the template, which needs it for `url_for()`.

**Validate, then use.** The value is whatever the visitor typed into the address bar. The region picks a
`DataFrame` column and is written into a chart title, so the route accepts only the three names in
`REGIONS` and falls back to `"Global"` for anything else: `?region=Mars`, an empty value, or an attempt
to inject HTML. An unknown region can then never raise a `KeyError` from pandas, and nothing the visitor
sends is reflected back into the page.

FastAPI could validate it for you with `region: Literal["Global", "Northern Hemisphere", "Southern
Hemisphere"] = "Global"` (`typing.Literal`, Python 3.8+), but it would answer an unknown region with a
`422` JSON error. For a page a person visits, falling back to a sensible view is kinder.

**`def`, not `async def`.** Building the charts is ordinary, blocking Python work with pandas. FastAPI
runs a plain `def` endpoint in a thread pool, so it does not hold up the server's event loop while it
works; an `async def` endpoint would run on the loop itself.

**What goes to the template.** `library` holds the `<link>` and `<script>` elements that load the
CanvasXpress stylesheet and library from `CanvasXpress.css_library_url()` and `js_library_url()`, the
CanvasXpress CDN by default. `stripes` and `anomaly` are the chart fragments from Step 4. The rest is
plain data for the menu, the palette band and the tiles. `TemplateResponse` renders the template and
returns it as an HTML response; `response_class=HTMLResponse` tells FastAPI's generated documentation
that the route returns HTML.

## Step 7: The template

[`templates/index.html`](templates/index.html) is an ordinary Jinja2 template. The interesting parts:

```html+jinja
<head>
  <link rel="stylesheet" href="{{ url_for('static', path='style.css') }}">
  {# The CanvasXpress stylesheet and library, loaded once for every chart. #}
  {{ library | safe }}
</head>
...
<ul class="menu">
  {% for name in regions %}
  <li>
    <a href="?region={{ name | urlencode }}"
       {%- if name == region %} class="selected" aria-current="page"{% endif %}>{{ name }}</a>
  </li>
  {% endfor %}
</ul>
...
<div class="tiles">
  {% for label, value, note in tiles %}
  <div class="card tile">
    <div class="overline">{{ label }}</div>
    <div class="tile-value">{{ value }}</div>
    <div class="tile-note">{{ note }}</div>
  </div>
  {% endfor %}
</div>
<div class="card">{{ stripes | safe }}</div>
<div class="card">{{ anomaly | safe }}</div>
```

- **The menu is links.** Each region is an `<a href="?region=...">`; `urlencode` turns
  `Northern Hemisphere` into `Northern%20Hemisphere`. The selected region gets a `selected` class for
  the stylesheet and `aria-current="page"` for screen readers. Every view has its own URL to bookmark
  or share, and the Back button works.
- **`| safe` for canvasxpress HTML only.** The library tags and chart fragments are HTML that
  canvasxpress built, so they are marked `| safe` to be inserted as they are. Everything else is
  escaped as usual. Never mark a value taken from the request as safe.
- **Order.** The library loads in the `<head>`, so it is ready before the browser reaches the charts'
  scripts in the `<body>`.

[`static/style.css`](static/style.css) lays the page out with CSS flexbox: a 240-pixel sidebar, and a
content column with `flex: 1; min-width: 0`, so that it takes the remaining width and can shrink below
the charts' configured 1000 pixels. That width is what each card, and so each filling chart, receives.
The menu links are drawn as radio buttons with a `::before` circle, filled in for the `selected` link.

## How it works

- **Server-rendered HTML.** Uvicorn passes each request to FastAPI, which calls `index()` and returns a
  finished page. The browser parses it top to bottom: the stylesheet and CanvasXpress library from the
  `<head>`, then the cards, then each chart's script, which creates the chart on the canvas just above
  it.
- **The library, once.** `CXLibraryAssets.current().tags()` writes the `<link>` and `<script src>`
  elements for the URLs configured on the `CanvasXpress` class. Each fragment is made with the default
  library mode, `LIBRARY_NONE`, so it carries only its canvas and scripts. Pin a CanvasXpress version
  with `CanvasXpress.set_cdn_edition("<version>")`, or serve your own copy with
  `CanvasXpress.set_js_library_url()` and `set_css_library_url()` (for example from this app's
  `static/` folder); the tags follow.
- **IDs.** `render_to` is the canvas's `id` and the name CanvasXpress knows the chart by, so it must be
  unique on the page. This page makes one `CXHtmlDocument` per card, so the charts need different
  `render_to` values of their own, as `stripes` and `anomaly` have. Leave it out for a generated ID.
- **Filling the width.** With `fill_to_width=True`, the fragment's grid takes the full width of its card
  and a script shipped with canvasxpress, `window.canvasxpress.fillContainer()`, redraws the chart at
  that width, and again after each resize. The `height` stays as configured. This is a
  canvasxpress-python feature, separate from the CanvasXpress `resizable` setting.
- **Why each request rebuilds the page.** HTTP is stateless, and the URL carries the only state there
  is, the region. Each request builds the charts and renders the page afresh, which takes a few
  milliseconds with the data in memory, and in return any number of visitors and worker processes share
  the app with nothing to synchronise. See [Caching](#going-further) to skip the rebuilding, and
  [Partial updates](#going-further) to skip the page load.

The Flask guide's [How it works](../flask/README.md#how-it-works) covers the library modes, filling and
escaping in more depth; all of it applies here unchanged.

## Going further

**A JSON API.** FastAPI's home ground. `convert_to_reproducible_json()` returns a chart's complete
definition as a JSON **string**, so return it in a `Response` with a JSON media type; `JSONResponse` or
a plain `return` would encode the string a second time.

```python
from fastapi import HTTPException, Response

from canvasxpress.plot import convert_to_reproducible_json

CHARTS = {"stripes": stripes_chart, "anomaly": anomaly_chart}


@app.get("/api/chart/{name}.json")
def chart_json(name: str, region: str = "Global"):
    if name not in CHARTS:
        raise HTTPException(status_code=404, detail="Unknown chart")
    if region not in REGIONS:
        region = "Global"
    return Response(convert_to_reproducible_json(CHARTS[name](region)), media_type="application/json")
```

`/api/chart/anomaly.json?region=Southern%20Hemisphere` returns an object with `renderTo`, `data`,
`config` and `events` keys, among others: everything needed to draw the chart again. The route also
appears in FastAPI's interactive documentation at <http://127.0.0.1:8000/docs>.

**Partial updates.** To change the charts without reloading the page, add a route that returns only the
charts. `fragment(LIBRARY_LOADER)` makes that HTML self-sufficient: it loads the CanvasXpress library if
the page does not have it yet, then draws the charts.

```python
from canvasxpress.render.context import LIBRARY_LOADER


@app.get("/charts", response_class=HTMLResponse)
def charts(region: str = "Global"):
    if region not in REGIONS:
        region = "Global"
    document = CXHtmlDocument([stripes_chart(region), anomaly_chart(region)], fill_to_width=True, gap=16)
    return document.fragment(LIBRARY_LOADER)
```

Scripts inserted with `innerHTML` do not run, so the page must recreate them after inserting the
fragment; the Flask guide's [Partial updates](../flask/README.md#going-further) has the dozen lines of
JavaScript, and a note on using [htmx](https://htmx.org) instead.

**Caching.** The page depends only on the region, and there are three. Cache the chart HTML per
validated region:

```python
from functools import lru_cache


@lru_cache(maxsize=None)
def chart_cards(region: str) -> tuple:
    return chart_html(stripes_chart(region)), chart_html(anomaly_chart(region))
```

Call it only after the region check, so the cache holds at most three entries; one keyed on raw request
values grows with every value a visitor invents. Cache the HTML strings, not the `CanvasXpress`
objects, which are mutable.

**Click events.** CanvasXpress events run in the browser, in JavaScript, and travel with the chart's
script:

```python
from canvasxpress.js.collection import CXEvents
from canvasxpress.js.function import CXEvent

events = CXEvents(
    CXEvent(id="click", script="t.showInfoSpan(e, o.y.smps[0] + ': ' + o.y.data[0][0]);")
)
cx = CanvasXpress(render_to="anomaly", data=data, config=config, events=events)
```

**Deployment.** Run Uvicorn without `--reload`, with as many worker processes as suit the machine, for
example `uvicorn app:app --app-dir examples/fastapi --host 0.0.0.0 --workers 4`, behind a reverse
proxy. Because each request is independent, workers need nothing shared. See FastAPI's
[deployment guide](https://fastapi.tiangolo.com/deployment/).

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| "jinja2 must be installed to use Jinja2Templates" | `pip install jinja2`. |
| The chart's HTML appears as text on the page | Jinja2 escaped it. Insert canvasxpress HTML with `{{ chart \| safe }}`. |
| `{'cx_js': ..., 'cx_canvas': ...}` appears on the page | `render_to_html_parts()` returns a dict. Use `CXHtmlDocument(...).fragment()`, which returns a string. |
| The page shows as text in the browser | A route returning an HTML string without `response_class=HTMLResponse` is sent as JSON. Add it, or return `HTMLResponse(html)`. |
| A blank card, and "CanvasXpress is not defined" in the browser console | The page has no library, or loads it after the charts. Put `CXLibraryAssets.current().tags()` in the `<head>`, or use `fragment(LIBRARY_TAGS)` or `fragment(LIBRARY_LOADER)`. |
| Nothing draws, and the browser cannot reach `canvasxpress.org` | The CanvasXpress CDN is blocked. Allow it, or serve the library yourself and point `CanvasXpress.set_js_library_url()` and `set_css_library_url()` at your copy. |
| `NoMatchFound` for `url_for('static', ...)` | The static mount needs `name="static"`. |
| An error from `TemplateResponse(request, "index.html", ...)` on an older FastAPI | Older Starlette releases took the template name first, with the request in the context: `TemplateResponse("index.html", {"request": request, ...})`. |
| Only one of two charts draws | Two charts share a `render_to` on the page. Give each its own. |

## Learn more

- [CanvasXpress](https://www.canvasxpress.org): chart types and every configuration setting
- [FastAPI documentation](https://fastapi.tiangolo.com): including
  [templates](https://fastapi.tiangolo.com/advanced/templates/) and
  [static files](https://fastapi.tiangolo.com/tutorial/static-files/)
- [The Flask version of this example](../flask/README.md), whose guide goes deeper into the shared
  concepts
- [canvasxpress for Python](../../README.md): installation, the other frameworks, and the full API,
  including "Arranging Multiple Charts and Producing HTML"
- The `canvasxpress_charts` agent skill's `flask_skill.md`, which covers FastAPI too, for AI coding agents

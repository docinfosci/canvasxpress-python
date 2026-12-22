# CanvasXpress in Flask

**Serve a climate dashboard as plain, server-rendered HTML in about 130 lines of Python, one template
and one stylesheet.**

![A Warming World, built with Flask and CanvasXpress](screenshot.png)

This guide walks through [`app.py`](app.py), a [Flask](https://flask.palletsprojects.com) app that tells
the story of NASA's global temperature record since 1880 with two CanvasXpress charts: a set of
*warming stripes*, one coloured stripe per year, and a bar chart of each year's difference from the
1951-1980 average. A side menu switches between the globe and each hemisphere.

Unlike the Dash, Shiny, Streamlit and NiceGUI examples, there is no live connection between the browser
and Python here. Each menu entry is an ordinary link, each click is an ordinary page request, and Flask
answers with a complete HTML page that canvasxpress helped write. Along the way the guide covers how
to turn a chart into HTML with canvasxpress's own HTML layer, how the CanvasXpress library and each
chart's JavaScript reach the page, how charts fill their container in plain HTML and CSS, and how to
handle a query parameter safely.

- [What you need](#what-you-need)
- [Run the example](#run-the-example)
- [The data](#the-data)
- [Step 1: Load the data](#step-1-load-the-data)
- [Step 2: The warming stripes](#step-2-the-warming-stripes)
- [Step 3: Bars coloured by value](#step-3-bars-coloured-by-value)
- [Step 4: Turn a chart into HTML](#step-4-turn-a-chart-into-html)
- [Step 5: The route](#step-5-the-route)
- [Step 6: The template](#step-6-the-template)
- [Step 7: Style it](#step-7-style-it)
- [How it works](#how-it-works)
- [Going further](#going-further)
- [Troubleshooting](#troubleshooting)

## What you need

| | |
|---|---|
| Python | **3.8 or newer** |
| Packages | `canvasxpress` and `flask` (Flask brings Jinja2) |
| Browser | Any current browser, with access to the CanvasXpress CDN |

```bash
pip install canvasxpress flask
```

canvasxpress needs no Flask extra: the HTML it produces works with any web framework. There is no
JavaScript to build and nothing to `npm install`.

## Run the example

From a clone of the repository:

```bash
python examples/flask/app.py
```

Flask serves the app at <http://127.0.0.1:5000>; open it in your browser and pick a region in the side
menu. Set the `PORT` environment variable to use another port.

The files that make up the app:

```text
examples/flask/
├── app.py                # data, charts and the route
├── templates/index.html  # the page, as a Jinja2 template
└── static/style.css      # the look
```

Flask finds `templates/` and `static/` next to the app on its own.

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
DATA = Path(__file__).resolve().parent.parent / "data" / "global_temperature.csv"
REGIONS = ["Global", "Northern Hemisphere", "Southern Hemisphere"]

df = pd.read_csv(DATA)
years = [f"{year} " for year in df["Year"]]
```

The CSV is read once, when the app starts, and every request uses the same `DataFrame`.

The years become the charts' labels. They are kept as text, with a trailing space, because CanvasXpress
treats sample names that look like numbers as numbers, and its axis labels then start a year early.

`REGIONS` does double duty: it is the menu, and it is the list of values the app will accept from a
request (Step 5).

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
| `render_to` | The chart's ID: the `id` of its `<canvas>` element (see [IDs](#how-it-works)) |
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
`("Warmest year", "2024", "+1.28 °C")`. They are plain text, so the template can lay them out however
it likes.

## Step 4: Turn a chart into HTML

A `CanvasXpress` object is a description of a chart. To draw it, a page needs three things: the
CanvasXpress library and stylesheet, a `<canvas>` element, and a little JavaScript that creates the
chart on that canvas. canvasxpress builds all three for you in `canvasxpress.render.context`, the same
HTML layer its Jupyter, Streamlit, Shiny and browser renderers use:

```python
from canvasxpress.render.context import CXHtmlDocument, CXLibraryAssets


def chart_html(chart: CanvasXpress) -> str:
    """The chart's canvas and the script that draws it at the width of its card."""
    return CXHtmlDocument(chart, fill_to_width=True).fragment()
```

`CXHtmlDocument` arranges one or more charts, and `fragment()` returns them as HTML to place inside a
page: a small grid holding the `<canvas>`, followed by `<script>` elements that create the chart and,
with `fill_to_width=True`, keep it as wide as its container. The library itself is added once, in the
page's `<head>`, from `CXLibraryAssets.current().tags()` (Step 5).

**Why `CXHtmlDocument` and not `render_to_html_parts()`?** Every chart also has a lower-level
`render_to_html_parts()` method, which the canvasxpress README's first Flask example uses. It returns a
dictionary with the bare `<canvas>` element (`cx_canvas`), the chart's JavaScript without a `<script>`
element around it (`cx_js`) and, for a licensed chart, `cx_license`. That is enough for a basic page,
but the rest is left to your template: wrapping the code in a `<script>` element, ordering it after the
library, making a chart follow its container, and guarding against chart data that contains
`</script>`. `CXHtmlDocument` does all of that, in one tested place:

| | `render_to_html_parts()` | `CXHtmlDocument(...).fragment()` |
|---|---|---|
| Returns | A dict of `cx_canvas`, `cx_js` (and `cx_license`) | One HTML string, ready for a template |
| `<script>` element | Yours to write | Included |
| `</script>` in chart data | Yours to escape | Escaped |
| Fill the container width or height | Not available | `fill_to_width=True`, `fill_to_height=True` |
| Several charts in a grid | Yours to lay out | `CXHtmlDocument([a, b], columns=2)` |
| Two charts with the same ID | Yours to keep unique | The second gets a unique ID |

Reach for `render_to_html_parts()` when you need the pieces separately, for example to put every
chart's code in one `<script>` element at the end of the page.

The HTML for one chart looks like this (the scripts shortened):

```html
<div class="canvasxpress-layout" style="display: grid; ...; width: 100%;">
  <div class="canvasxpress-chart" data-canvasxpress-cell="stripes"><canvas id="stripes" width=1000 height=200></canvas></div>
</div>
<script type="text/javascript">/* defines window.canvasxpress.fillContainer() */</script>
<script type="text/javascript">
  /* destroys an existing "stripes" chart, if any */
  var chart_stripes = new CanvasXpress({"renderTo": "stripes", "data": {...}, "config": {...}});
  window.canvasxpress.fillContainer(document.querySelector("[data-canvasxpress-cell=\"stripes\"]"), "stripes", {...});
</script>
```

## Step 5: The route

The whole app is one route. It reads the region from the query string, checks it, and renders the
template with everything the page needs:

```python
app = Flask(__name__)


@app.route("/")
def index():
    # Only a known region is used; anything else shows the globe.
    region = request.args.get("region", "Global")
    if region not in REGIONS:
        region = "Global"

    return render_template(
        "index.html",
        regions=REGIONS,
        region=region,
        spectrum=SPECTRUM,
        tiles=facts(region),
        library=CXLibraryAssets.current().tags(),
        stripes=chart_html(stripes_chart(region)),
        anomaly=chart_html(anomaly_chart(region)),
    )
```

**Validate, then use.** `request.args` is whatever the visitor typed into the address bar. The region
is used to pick a `DataFrame` column and is written into a chart title, so the route accepts only the
three names in `REGIONS` and falls back to `"Global"` for anything else: `?region=Mars`, an empty
value, or an attempt to inject HTML. Because only known values get past that check, an unknown region
can never raise a `KeyError` from pandas, and nothing the visitor sends is reflected back into the
page. (Jinja2 would escape it anyway; the check means it never has to.)

**What goes to the template.** `library` holds the `<link>` and `<script>` elements that load the
CanvasXpress stylesheet and library from `CanvasXpress.css_library_url()` and `js_library_url()`, the
CanvasXpress CDN by default:

```html
<link href="https://www.canvasxpress.org/dist/canvasXpress.css" rel="stylesheet" type="text/css" referrerpolicy="origin-when-cross-origin">
<script src="https://www.canvasxpress.org/dist/canvasXpress.min.js" type="text/javascript" referrerpolicy="origin-when-cross-origin"></script>
```

`stripes` and `anomaly` are the two chart fragments from Step 4. The rest is plain data for the menu,
the palette band and the tiles.

## Step 6: The template

[`templates/index.html`](templates/index.html) is an ordinary Jinja2 template. The interesting parts:

```html+jinja
<head>
  <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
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
  the stylesheet and `aria-current="page"` for screen readers. Links need no JavaScript, open in a new
  tab, and give every view its own URL to bookmark or share.
- **Autoescaping and `| safe`.** Flask turns on Jinja2's autoescaping for `.html` templates, so every
  `{{ ... }}` is HTML-escaped unless marked otherwise. The tiles and region names are escaped as
  usual. The library tags and chart fragments are HTML that canvasxpress built, so they are marked
  `| safe` to be inserted as they are. Mark only HTML you built this way as safe, never a value taken
  from the request.
- **Order.** The library loads in the `<head>`, so it is ready before the browser reaches the charts'
  scripts in the `<body>`, which run as they are parsed.

## Step 7: Style it

Flask serves the files in `static/` at `/static/...`, and the template links
[`static/style.css`](static/style.css) with `url_for('static', filename='style.css')`. The page is
laid out with CSS flexbox:

```css
.body    { display: flex; min-height: calc(100vh - 70px); }
.sidebar { flex: 0 0 240px; background: #ffffff; border-right: 1px solid #e0e0e0; }

/* min-width: 0 lets the column shrink below the charts' configured width. */
.content { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 16px; }

.tiles   { display: flex; gap: 32px; }
.tile    { flex: 1; min-width: 0; }
```

`flex: 1` gives the content column all the width the sidebar leaves, and that width is what each card,
and so each filling chart, receives. `min-width: 0` matters: a flex item will not otherwise shrink
below the width of its content, and the content here is a chart drawn 1000 pixels wide.

The menu links are drawn as radio buttons with a `::before` circle, filled in for the `selected` link,
so the page reads like the other examples while staying plain links.

## How it works

- **Server-rendered HTML.** Flask runs `index()` for every request and returns a finished page. The
  browser parses it top to bottom: the stylesheet and CanvasXpress library from the `<head>`, then the
  cards, then each chart's script, which creates the chart on the canvas just above it.
- **How the library reaches the page.** `CXLibraryAssets.current().tags()` writes `<link>` and
  `<script src>` elements for the URLs configured on the `CanvasXpress` class. The browser fetches the
  library once and caches it, so later pages, and every chart on a page, reuse it. Pin a version with
  `CanvasXpress.set_cdn_edition("<version>")`, or serve your own copy with
  `CanvasXpress.set_js_library_url()` and `set_css_library_url()`; the tags follow.
- **How each chart reaches the page.** `fragment()` is called with its default library mode,
  `LIBRARY_NONE`: the page already provides the library, so each fragment carries only its canvas and
  scripts (and the chart's license script, if one is set). The alternatives are `LIBRARY_TAGS`, which
  puts the `<link>`/`<script>` elements in the fragment itself, for HTML that must bring its own library,
  such as a page made of a single fragment, and `LIBRARY_LOADER`, which loads the library from JavaScript, for HTML inserted into a
  page that is already displayed ([Going further](#going-further)).
- **IDs.** `render_to` becomes the canvas's `id` and the name CanvasXpress knows the chart by. It must
  be unique on the page. `CXHtmlDocument` renames a duplicate within one document, but this page uses
  one document per card, so the two charts must have different `render_to` values themselves, as
  `stripes` and `anomaly` do. `render_to` keeps only letters, digits and `_`. Leave it out for a
  generated, unique ID.
- **Filling the width in plain HTML.** With `fill_to_width=True`, the fragment's grid takes the full
  width of its card (`width: 100%`), and `window.canvasxpress.fillContainer()`, a script shipped with
  canvasxpress, measures the chart's cell and redraws the chart at that width, again after each resize,
  with a short pause. The configured `width` applies only until the cell has been measured; the
  `height` stays as configured. The script defines itself once per page however many fragments include
  it. This is a canvasxpress-python feature, separate from the CanvasXpress `resizable` setting.
- **Why each request rebuilds the page.** HTTP is stateless: the server keeps nothing between requests,
  and the URL carries the only state there is, the region. So each request builds the two charts and
  renders the page afresh, which takes a few milliseconds here because the data is already in memory.
  In return, every view has its own URL, the Back button works, and any number of visitors and server
  processes can share the app with nothing to synchronise. The cost is a full page load per click,
  though the library comes from the browser's cache. See [Caching](#going-further) to skip the
  rebuilding, and [Partial updates](#going-further) to skip the page load.
- **Escaping.** Chart titles and data travel as JSON inside the chart's `<script>` element, and
  canvasxpress writes any `</script>` in them as `<\/script>`, so data cannot end the element early.

## Going further

**A JSON API.** `convert_to_reproducible_json()` returns a chart's complete definition, data and
configuration included, as a JSON **string**: return it as the response body with a JSON content type,
rather than through `jsonify()`, which would encode the string a second time.

```python
from flask import Response

from canvasxpress.plot import convert_to_reproducible_json

CHARTS = {"stripes": stripes_chart, "anomaly": anomaly_chart}


@app.route("/api/chart/<name>.json")
def chart_json(name):
    if name not in CHARTS:
        return Response("Unknown chart", status=404)
    region = request.args.get("region", "Global")
    if region not in REGIONS:
        region = "Global"
    return Response(convert_to_reproducible_json(CHARTS[name](region)), mimetype="application/json")
```

`/api/chart/anomaly.json?region=Southern%20Hemisphere` then returns an object with `renderTo`, `data`,
`config` and `events` keys, among others: everything needed to draw the chart again, for another
client, a test, or an archive next to an analysis.

**Partial updates.** To change the charts without reloading the page, add a route that returns just the
charts, and fetch it from the page. `fragment(LIBRARY_LOADER)` makes the fragment self-sufficient: it
loads the CanvasXpress library if the page does not have it yet, then draws the charts.

```python
from canvasxpress.render.context import LIBRARY_LOADER


@app.route("/charts")
def charts():
    region = request.args.get("region", "Global")
    if region not in REGIONS:
        region = "Global"
    document = CXHtmlDocument([stripes_chart(region), anomaly_chart(region)], fill_to_width=True, gap=16)
    return document.fragment(LIBRARY_LOADER)
```

```html
<div id="charts"></div>
<script>
  async function showRegion(region) {
    const response = await fetch("/charts?region=" + encodeURIComponent(region));
    const box = document.getElementById("charts");
    box.innerHTML = await response.text();
    // Scripts inserted with innerHTML do not run: replace each with a live copy.
    box.querySelectorAll("script").forEach(function (old) {
      const script = document.createElement("script");
      script.text = old.text;
      old.replaceWith(script);
    });
  }
  showRegion("Global");
</script>
```

Each chart's script first destroys any existing chart with the same ID, so swapping in new charts
under the same `render_to` replaces the old ones. With [htmx](https://htmx.org), which runs the
scripts in swapped content itself, leave `render_to` out of charts that are swapped in
(`render_to=None` gives each response new IDs). htmx keeps track of elements whose `id` survives a
swap, and in testing with htmx 2 that stopped charts redrawn under an unchanged ID from working.

**Caching.** The page depends only on the region, and there are three. Cache the chart HTML per region
so that repeat requests skip building the charts:

```python
from functools import lru_cache


@lru_cache(maxsize=None)
def chart_cards(region: str) -> tuple:
    return chart_html(stripes_chart(region)), chart_html(anomaly_chart(region))
```

Call it only with a validated region, so the cache holds at most three entries; a cache keyed on raw
request values grows with every value a visitor invents. Cache the HTML strings, not the
`CanvasXpress` objects, which are mutable. For browser and proxy caching, set a `Cache-Control` header
on the response.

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

**Development mode.** `flask --app examples/flask/app.py run --debug` reloads the app when you save a
file and shows tracebacks in the browser. Never enable the debugger on a server others can reach.

**Deployment.** `app.run()` is Flask's development server. In production, serve `app` with a WSGI
server, such as Gunicorn (Linux and macOS) or Waitress (any platform), for example `gunicorn app:app`
from `examples/flask`. See Flask's [deployment guide](https://flask.palletsprojects.com/en/stable/deploying/).

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| The chart's HTML appears as text on the page | Jinja2 escaped it. Insert canvasxpress HTML with `{{ chart \| safe }}` (or wrap it in `markupsafe.Markup`). |
| `{'cx_js': ..., 'cx_canvas': ...}` appears on the page | `render_to_html_parts()` returns a dict. Insert its parts separately, or use `CXHtmlDocument(...).fragment()`, which returns a string. |
| A blank card, and "CanvasXpress is not defined" in the browser console | The page has no library, or loads it after the charts. Put `CXLibraryAssets.current().tags()` in the `<head>`, or use `fragment(LIBRARY_TAGS)` or `fragment(LIBRARY_LOADER)`. |
| Nothing draws, and the browser cannot reach `canvasxpress.org` | The CanvasXpress CDN is blocked. Allow it, or serve the library yourself and point `CanvasXpress.set_js_library_url()` and `set_css_library_url()` at your copy. |
| Only one of two charts draws, or one draws over the other | Two charts share a `render_to` on the page. Give each its own. |
| A filling chart overflows its card, or stays narrow, in a flex row | Flex items size to their content. Give the card `flex: 1` and `min-width: 0`. |
| `fill_to_height` has no effect | The card takes its height from its content. Give it a height, such as `style="height: 60vh"`. |
| `TemplateNotFound: index.html` | Flask looks in `templates/` next to the app module. Keep that layout, or pass `template_folder=` to `Flask()`. |
| Charts inserted with `innerHTML` stay blank | Scripts inserted that way do not run. Recreate them, as in [Partial updates](#going-further). |

## Learn more

- [CanvasXpress](https://www.canvasxpress.org): chart types and every configuration setting
- [Flask documentation](https://flask.palletsprojects.com): routing, templates and deployment
- [The FastAPI version of this example](../fastapi/README.md): the same page from an ASGI app
- [canvasxpress for Python](../../README.md): installation, the other frameworks, and the full API,
  including "Arranging Multiple Charts and Producing HTML"
- The `canvasxpress_charts` agent skill's `flask_skill.md`, for AI coding agents

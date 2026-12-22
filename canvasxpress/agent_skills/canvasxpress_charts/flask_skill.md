# Flask/FastAPI Subskill for CanvasXpress

## Prerequisites

**Ensure canvasxpress is installed. Flask and FastAPI are not canvasxpress extras; install the framework alongside
the base package:**

```bash
pip install canvasxpress flask
# or, for FastAPI (jinja2 only if you use templates):
pip install canvasxpress fastapi uvicorn jinja2
```

If you use `uv`:
```bash
uv add canvasxpress flask
# or:
uv add canvasxpress fastapi uvicorn jinja2
```

## Core CanvasXpress Flask/FastAPI Usage

`graph()` has no Flask or FastAPI renderer: in a web app you turn a chart into HTML yourself and return it from a
route or pass it to a template. The package's HTML layer, `CXHtmlDocument`, does this:

| You need | Use | Returns |
|---|---|---|
| A whole page with the chart(s) | `CXHtmlDocument(cx, title="...").page()` | Complete HTML document (string), library in `<head>` |
| Chart(s) inside your own template | `CXHtmlDocument(cx).fragment()` | Canvas + `<script>` elements (string); the page loads the library once in `<head>` with `CXLibraryAssets.current().tags()` |
| A fragment that brings its own library | `CXHtmlDocument(cx).fragment(LIBRARY_TAGS)` | Library tags + canvas + scripts |
| A fragment inserted later by JavaScript | `CXHtmlDocument(cx).fragment(LIBRARY_LOADER)` | Canvas + a script that loads the library on demand, then draws |
| The raw pieces | `cx.render_to_html_parts()` | A **dict**: `cx_canvas`, `cx_js` (no `<script>` wrapper) and, for a licensed chart, `cx_license` |

Prefer `CXHtmlDocument`: it wraps the code in `<script>` elements, escapes `</script>` in chart data, lays out
several charts in a grid (`CXHtmlDocument([a, b], columns=2)`), and supports `fill_to_width=True` (the chart
takes its container's width and redraws when it changes) and `fill_to_height=True` (only where the container's
height is set by the layout).

### Imports

```python
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import convert_to_reproducible_json, convert_to_image
from canvasxpress.render.context import (
    CXHtmlDocument,
    CXLibraryAssets,
    LIBRARY_LOADER,
    LIBRARY_TAGS,
)
```

### Rules for Web Pages

1. **Unique `render_to` per chart on a page.** `render_to` becomes the canvas element's `id`. Charts in one
   `CXHtmlDocument` are given unique IDs; a fragment whose chart ID is already in the page draws its chart under a
   unique `<id>_<token>` ID (with a console warning), so page JavaScript that looks it up by `render_to` will not
   find it. Fragments swapped in by htmx are drawn after htmx settles.
2. **Load the library once, before the charts:** `CXLibraryAssets.current().tags()` in `<head>`, or use `page()`.
   Without it the browser reports `CanvasXpress is not defined`.
3. **`| safe` only canvasxpress-built HTML.** Flask (for `.html` templates) and Starlette's `Jinja2Templates` turn
   on autoescaping. Mark the library tags and chart fragments `| safe`; never mark user input (query parameters,
   form fields, file names, uploaded content) `| safe` — let Jinja escape it.
4. **Validate user choices** such as a chart type against an allowlist before using them.

### Rendering CanvasXpress in Flask (whole page)

```python
from flask import Flask
from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.context import CXHtmlDocument

app = Flask(__name__)


@app.route("/")
def index():
    cx = CanvasXpress(
        render_to="chart_1",
        data={
            "y": {
                "vars": ["GeneA", "GeneB"],
                "smps": ["S1", "S2", "S3"],
                "data": [[10, 20, 30], [15, 25, 35]],
            }
        },
        config={"graphType": "Bar", "title": "Flask Dashboard"},
    )
    return CXHtmlDocument(cx, fill_to_width=True, title="Flask Dashboard").page()


if __name__ == "__main__":
    app.run(debug=True)
```

### Rendering CanvasXpress in FastAPI (whole page)

```python
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.context import CXHtmlDocument

app = FastAPI()


@app.get("/", response_class=HTMLResponse)
def index():
    cx = CanvasXpress(
        render_to="chart_1",
        data={
            "y": {
                "vars": ["GeneA", "GeneB"],
                "smps": ["S1", "S2", "S3"],
                "data": [[10, 20, 30], [15, 25, 35]],
            }
        },
        config={"graphType": "Scatter2D", "title": "FastAPI Dashboard"},
    )
    return CXHtmlDocument(cx, fill_to_width=True, title="FastAPI Dashboard").page()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
```

## Essential Flask/FastAPI Concepts for CanvasXpress

### The Shared Template

The template examples below use this Jinja2 template, saved as `templates/index.html` next to the app. It loads
the library once in `<head>` and inserts each chart fragment in a card. `title`, `chart_types` and `selected` are
escaped as usual; only `library` and the chart fragments are marked `| safe`.

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>{{ title }}</title>
  {# The CanvasXpress stylesheet and library, once for every chart. Built by canvasxpress. #}
  {{ library | safe }}
</head>
<body>
  <h1>{{ title }}</h1>
  {% if chart_types %}
  <form method="get">
    <select name="type" onchange="this.form.submit()">
      {% for t in chart_types %}
      <option{% if t == selected %} selected{% endif %}>{{ t }}</option>
      {% endfor %}
    </select>
  </form>
  {% endif %}
  {% for chart in charts %}
  {# Each chart's canvas and scripts, built by canvasxpress. #}
  <div class="card">{{ chart | safe }}</div>
  {% endfor %}
</body>
</html>
```

### 1. Minimal Flask App with a Template

```python
from flask import Flask, render_template
from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.context import CXHtmlDocument, CXLibraryAssets

app = Flask(__name__)


@app.route("/")
def home():
    cx = CanvasXpress(
        render_to="sales_chart",
        data={
            "y": {
                "vars": ["Sales"],
                "smps": ["Jan", "Feb", "Mar", "Apr", "May"],
                "data": [[120, 150, 180, 200, 250]],
            }
        },
        config={"graphType": "Bar", "title": "Monthly Sales"},
    )
    return render_template(
        "index.html",
        title="Sales",
        library=CXLibraryAssets.current().tags(),
        charts=[CXHtmlDocument(cx, fill_to_width=True).fragment()],
    )


if __name__ == "__main__":
    app.run(debug=True)
```

### 2. Several Charts on One Page

Give each chart its own `render_to`. Either render one fragment per card, or let one `CXHtmlDocument` arrange
them in a grid.

```python
from flask import Flask, render_template
from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.context import CXHtmlDocument, CXLibraryAssets

DATA = {
    "y": {
        "vars": ["Gene1", "Gene2", "Gene3"],
        "smps": ["S1", "S2", "S3", "S4"],
        "data": [[10, 12, 15, 11], [5, 7, 6, 9], [20, 18, 22, 25]],
    }
}

app = Flask(__name__)


def make_charts():
    return [
        CanvasXpress(render_to="chart1", data=DATA, config={"graphType": "Scatter2D", "title": "Chart 1"}),
        CanvasXpress(render_to="chart2", data=DATA, config={"graphType": "Heatmap", "title": "Chart 2"}),
        CanvasXpress(render_to="chart3", data=DATA, config={"graphType": "Bar", "title": "Chart 3"}),
    ]


@app.route("/")
def dashboard():
    # One card per chart.
    fragments = [CXHtmlDocument(c, fill_to_width=True).fragment() for c in make_charts()]
    return render_template(
        "index.html",
        title="Dashboard",
        library=CXLibraryAssets.current().tags(),
        charts=fragments,
    )


@app.route("/grid")
def grid():
    # All charts in one fragment, three columns sharing the width.
    fragment = CXHtmlDocument(make_charts(), columns=3, fill_to_width=True).fragment()
    return render_template(
        "index.html",
        title="Grid",
        library=CXLibraryAssets.current().tags(),
        charts=[fragment],
    )


if __name__ == "__main__":
    app.run(debug=True)
```

### 3. Flask App with Dynamic Charts (Validated Input)

```python
from flask import Flask, render_template, request
from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.context import CXHtmlDocument, CXLibraryAssets

CHART_TYPES = ["Bar", "Line", "Area", "Heatmap"]
DATA = {
    "y": {
        "vars": ["Revenue", "Cost"],
        "smps": ["Q1", "Q2", "Q3", "Q4"],
        "data": [[100, 120, 140, 160], [80, 90, 95, 110]],
    }
}

app = Flask(__name__)


@app.route("/")
def index():
    chart_type = request.args.get("type", "Bar")
    if chart_type not in CHART_TYPES:  # only known values reach the chart
        chart_type = "Bar"
    cx = CanvasXpress(
        render_to="dynamic_chart",
        data=DATA,
        config={"graphType": chart_type, "title": f"Dynamic: {chart_type}"},
    )
    return render_template(
        "index.html",
        title="Dynamic Chart",
        chart_types=CHART_TYPES,
        selected=chart_type,
        library=CXLibraryAssets.current().tags(),
        charts=[CXHtmlDocument(cx, fill_to_width=True).fragment()],
    )


if __name__ == "__main__":
    app.run(debug=True)
```

### 4. Flask App with JSON API Endpoints

`convert_to_reproducible_json()` returns a JSON **string**. Return it as the body with a JSON content type;
`jsonify()` would encode the string a second time.

```python
import pandas as pd
from flask import Flask, Response, jsonify
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import convert_to_reproducible_json

df = pd.DataFrame(
    {"S1": [10, 5], "S2": [12, 7], "S3": [15, 6]},
    index=["Gene1", "Gene2"],
)

app = Flask(__name__)


@app.route("/api/chart_config")
def get_chart_config():
    cx = CanvasXpress(render_to="chart", data=df, config={"graphType": "Scatter2D"})
    return Response(convert_to_reproducible_json(cx), mimetype="application/json")


@app.route("/api/data")
def get_data():
    return jsonify(
        {
            "vars": df.index.tolist(),
            "smps": df.columns.tolist(),
            "data": df.values.tolist(),
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
```

### 5. FastAPI App with Templates and Dynamic Charts

Uses the shared `templates/index.html` above. Never build HTML by interpolating user input into an f-string;
let the template escape it.

```python
from pathlib import Path

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.context import CXHtmlDocument, CXLibraryAssets

CHART_TYPES = ["Scatter2D", "Heatmap", "Bar"]
DATA = {
    "y": {
        "vars": ["Gene1", "Gene2", "Gene3"],
        "smps": ["S1", "S2", "S3", "S4"],
        "data": [[10, 12, 15, 11], [5, 7, 6, 9], [20, 18, 22, 25]],
    }
}

app = FastAPI()
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request, chart_type: str = Query("Scatter2D", alias="type")):
    if chart_type not in CHART_TYPES:  # only known values reach the chart
        chart_type = "Scatter2D"
    cx = CanvasXpress(
        render_to="chart",
        data=DATA,
        config={"graphType": chart_type, "title": f"Analysis: {chart_type}"},
    )
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title": "Dynamic Dashboard",
            "chart_types": CHART_TYPES,
            "selected": chart_type,
            "library": CXLibraryAssets.current().tags(),
            "charts": [CXHtmlDocument(cx, fill_to_width=True).fragment()],
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
```

### 6. Flask App with File Upload and Charts

The uploaded file name is shown through the template's escaped `title`; inside the chart it travels as JSON,
which canvasxpress escapes. Limit the upload size.

```python
import io

import pandas as pd
from flask import Flask, render_template, request
from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.context import CXHtmlDocument, CXLibraryAssets

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB

UPLOAD_FORM = """<!DOCTYPE html>
<html><body>
<form method="post" action="/upload" enctype="multipart/form-data">
  <input type="file" name="file" accept=".csv">
  <button type="submit">Plot</button>
</form>
</body></html>"""


@app.route("/")
def index():
    return UPLOAD_FORM


@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("file")
    if file is None or file.filename == "":
        return "No file selected", 400

    # A CSV with variable names in the first column and one column per sample.
    try:
        df = pd.read_csv(io.BytesIO(file.read()), index_col=0)
    except Exception:
        return "Could not read the file as CSV", 400

    cx = CanvasXpress(
        render_to="uploaded_chart",
        data=df,
        config={"graphType": "Heatmap", "title": f"Uploaded: {file.filename}"},
    )
    return render_template(
        "index.html",
        title=f"Uploaded: {file.filename}",  # escaped by Jinja
        library=CXLibraryAssets.current().tags(),
        charts=[CXHtmlDocument(cx, fill_to_width=True).fragment()],
    )


if __name__ == "__main__":
    app.run(debug=True)
```

### 7. FastAPI App with REST API, Partial Updates and Image Export

```python
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, Response
from canvasxpress.canvas import CanvasXpress
from canvasxpress.plot import convert_to_image, convert_to_reproducible_json
from canvasxpress.render.context import CXHtmlDocument, LIBRARY_LOADER

CHART_TYPES = ["Scatter2D", "Bar", "Heatmap"]
DATA = {
    "y": {
        "vars": ["Gene1", "Gene2"],
        "smps": ["S1", "S2", "S3"],
        "data": [[10, 12, 15], [5, 7, 6]],
    }
}

app = FastAPI()


def make_chart(chart_type: str = "Scatter2D") -> CanvasXpress:
    return CanvasXpress(
        render_to="chart",
        data=DATA,
        config={"graphType": chart_type, "title": chart_type},
    )


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return CXHtmlDocument(make_chart(), fill_to_width=True, title="Dashboard").page()


@app.get("/api/config")
def get_config():
    # A JSON string: send it as the body, not through JSONResponse (double encoding).
    return Response(
        content=convert_to_reproducible_json(make_chart()),
        media_type="application/json",
    )


@app.get("/api/chart", response_class=HTMLResponse)
def get_chart(chart_type: str = "Scatter2D"):
    # An HTML fragment for a page to fetch and insert. LIBRARY_LOADER loads the
    # library if the page lacks it. Scripts inserted with innerHTML do not run:
    # the page must replace each <script> with a new one (htmx does this itself).
    if chart_type not in CHART_TYPES:
        chart_type = "Scatter2D"
    return CXHtmlDocument(make_chart(chart_type), fill_to_width=True).fragment(LIBRARY_LOADER)


@app.get("/api/export/png")
def export_png():
    # Image export runs the canvasxpress-cli Node.js package: it needs Node.js
    # and npm on the server. It returns None if conversion fails, and raises if
    # Node.js/npm cannot be run.
    try:
        png = convert_to_image(make_chart(), type="png")
    except Exception:
        png = None
    if png is None:
        return Response("Image export is unavailable", status_code=503)
    return Response(content=png, media_type="image/png")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
```

### 8. Complete Flask Application Template

Data is loaded once when the module is imported and shared by all requests (do not reload it per request).
`data.csv` sits next to the app, with variable names in the first column and one column per sample.

```python
"""
CanvasXpress Flask Application Template
"""
from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, render_template, request
from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.context import CXHtmlDocument, CXLibraryAssets

CHART_TYPES = ["Heatmap", "Bar", "Line"]

# Loaded once, at startup.
DF = pd.read_csv(Path(__file__).with_name("data.csv"), index_col=0)

app = Flask(__name__)


@app.route("/")
def index():
    chart_type = request.args.get("type", "Heatmap")
    if chart_type not in CHART_TYPES:
        chart_type = "Heatmap"

    cx = CanvasXpress(
        render_to="main_chart",
        data=DF,
        config={
            "graphType": chart_type,
            "title": f"Analysis: {chart_type}",
            "showLegend": True,
        },
    )
    return render_template(
        "index.html",
        title="Analysis",
        chart_types=CHART_TYPES,
        selected=chart_type,
        library=CXLibraryAssets.current().tags(),
        charts=[CXHtmlDocument(cx, fill_to_width=True).fragment()],
    )


@app.route("/api/data")
def api_data():
    return jsonify(
        {
            "vars": DF.index.tolist(),
            "smps": DF.columns.tolist(),
            "data": DF.values.tolist(),
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
```

### Using `render_to_html_parts()` Directly

Only when you need the pieces separately. It returns a dict, so never interpolate it whole into HTML. The
`<script>` wrapper and library loading are yours to write, and it does not escape `</script>` in chart data or
support `fill_to_width`.

```python
parts = cx.render_to_html_parts()
canvas_html = parts["cx_canvas"]     # '<canvas id="..." width=... height=...></canvas>'
chart_js = parts["cx_js"]            # JavaScript that creates the chart, no <script> tag
license_html = parts.get("cx_license", "")  # only present for a licensed chart
```

```html
{{ library | safe }}
{{ license_html | safe }}
{{ canvas_html | safe }}
<script>{{ chart_js | safe }}</script>
```

## Key Takeaways

1. **Install canvasxpress plus your framework** (`pip install canvasxpress flask`, or `fastapi uvicorn jinja2`);
   no canvasxpress extra is needed
2. **`graph(cx)` does not apply to Flask/FastAPI** — build HTML with `CXHtmlDocument` and return it or pass it to
   a template
3. **Whole page:** `CXHtmlDocument(cx, fill_to_width=True, title="...").page()`
4. **Inside a template:** `CXHtmlDocument(cx).fragment()`, with the library loaded once in `<head>` via
   `CXLibraryAssets.current().tags()` (or `fragment(LIBRARY_TAGS)` for a self-contained fragment,
   `fragment(LIBRARY_LOADER)` for HTML inserted by JavaScript)
5. **`render_to_html_parts()` returns a dict** (`cx_canvas`, `cx_js`, maybe `cx_license`) — never put it whole in
   an f-string or template
6. **Always use unique `render_to` identifiers** for charts on the same page
7. **Use `| safe` only for canvasxpress-built HTML**, never for user input; let Jinja2 escape everything else
8. **Validate user input** (chart types, regions) against allowlists
9. **Serve reproducible JSON as-is:** `Response(json_str, mimetype="application/json")` in Flask,
   `Response(content=json_str, media_type="application/json")` in FastAPI — not `jsonify()`/`JSONResponse`
10. **Image export** with `convert_to_image()` needs Node.js and npm on the server; handle both a `None` result
    and an exception
11. **Load data once at startup** (module level, or a cache keyed on validated values), not per request

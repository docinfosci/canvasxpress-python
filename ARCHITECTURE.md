# ARCHITECTURE.md

The authoritative description of the canvasxpress-python architecture, for both
human and agent contributors. Process-level detail (environment setup, build,
CI, testing) lives in `AGENTS.md` and the project skills (`.opencode/skills/`);
this document describes **how the code is organized and the rules that keep it
that way**. When a change alters anything described here, update this file in
the same change (see "Keeping this file current").

---

## 1. The Big Picture

canvasxpress-python is a Python proxy to the CanvasXpress **JavaScript**
charting library (loaded from a CDN at render time). Python objects describe a
chart — data, configuration, events, dimensions — and the package's job is to
turn that description into HTML/CSS/JavaScript in whatever context the user is
in: Jupyter, Streamlit, Dash, Shiny, NiceGUI, RStudio, a browser page, an
image, or plain JSON.

Two invariants follow from that design:

1. **All HTML, CSS and JavaScript the package produces flows through one
   layer** — `canvasxpress/render/context/` (with its shipped JavaScript in
   `canvasxpress/render/resources/`). No renderer, display hook, or utility
   builds chart HTML or a library loader on its own.
2. **The JavaScript library is the single source of runtime truth.** The Python
   package never reimplements chart behavior; it emits a `<canvas>` element and
   a `new CanvasXpress({...})` script. Library behavior (license-before-library
   loading, element creation, resize) is owned by the JS.

---

## 2. Package Map

```
canvasxpress/
├── __init__.py              Version stamp + installs the agent skills on import
├── canvas.py                CanvasXpress: the core object (spec → HTML parts, repr, display hook)
├── plot.py                  graph(): detects the target context and dispatches to a renderer
├── eval.py                  cx_* model-evaluation plot builders (ROC, PR, confusion, calibration, learning curve, importance, SHAP)
├── data/                    The data subsystem: CXData, CXDictData, CXDataframeData, CXTextData, CXUrlData
├── config/                  The configuration subsystem: CXConfig, CXConfigs (typed config collections)
├── js/                      The event subsystem: CXEvent, CXEvents (JavaScript as first-class citizens)
├── context/
│   └── platform.py          OS and default-browser detection (for the browser popup renderer)
├── render/
│   ├── base.py              CXRenderable / CXRenderAssociation: the renderer base classes
│   ├── environment.py       Context detection for graph(), CANVASXPRESS_TARGET_CONTEXT override, platform gates (require_nicegui_support, CXUnsupportedPlatformError)
│   ├── jupyter.py           CXNoteBook (IPython display objects) + inject_cx_assets()
│   ├── streamlit.py         plot(): Custom Components v2 (or iframes on old releases)
│   ├── dash.py              CXDashElement: the Dash component, defined in Python
│   ├── shiny.py             Shiny tags/outputs + render objects for Shiny
│   ├── nicegui.py           CXNiceGUIElement: a NiceGUI element (NiceGUI 2.24+, the newest edition per Python; gated)
│   ├── rstudio.py           show_in_rstudio_viewer() (graph() in RStudio) + CXHtml; imports neither Shiny nor IPython at load
│   ├── popup.py             CXBrowserPopup: saved page + local browser window
│   ├── image.py             PNG/SVG export through Node.js (canvasxpress-cli, installed into temp_directory()/node)
│   ├── json.py              Reproducible JSON (convert_to_reproducible_json)
│   ├── context/             ★ The centralized HTML/JS/CSS layer (see §3)
│   │   ├── assets.py        CXLibraryAssets, CXChartAssets, escape_script(), script_element()
│   │   ├── document.py      CXHtmlDocument: layout, scripts, loader, fragment, page
│   │   └── files.py         temp_directory(), page_file_name(), write_html_file()
│   └── resources/           ★ JavaScript shipped with the package (see §6)
├── agent_skills/            ★ The AI agent skills shipped with the package (see §8)
└── util/                    render_from_template(), logging, version stamping
```

★ marks the layers that contributors most often misunderstand.

---

## 3. The HTML/JS/CSS Pipeline (the core rule)

Every chart that ends up in a page is built by the same chain:

```
CanvasXpress.render_to_html_parts()          # core: unescaped chart JS, <canvas>, license tag
        │
        ▼
CXChartAssets.from_canvas() / from_canvases()   # render/context/assets.py
        │  fixes anonymous-chart IDs on a copy; dedupes shared render_to IDs
        ▼
CXHtmlDocument                               # render/context/document.py
        │  grid layout, fill_to_width/fill_to_height, library mode
        ▼
page() / fragment(library) / layout_html()+scripts_html() / layout_html()+loader_js()
        │
        ▼
each renderer (jupyter, streamlit, dash, shiny, nicegui, rstudio, popup, ...)
```

### 3.1 The three building blocks

| Component | Owns |
|---|---|
| `CXLibraryAssets` | The CanvasXpress library/stylesheet/license URLs. `CXLibraryAssets.current()` reads the class-level configuration (`set_js_library_url`, `set_css_library_url`, `set_cdn_edition`). `tags()` emits `<link>`/`<script>` elements for pages parsed as a whole; `loader_js(code)` wraps chart code in the shared on-demand loader for pages that are already displayed; `to_loader_dict()` is the `{jsUrl, cssUrl, licenseUrl}` argument of the JS loader |
| `CXChartAssets` | One chart's `<canvas>` element and creation JS, width, height, license. `from_canvas()` renders without changing the caller's object and **pins the ID on a copy** — an anonymous chart (no `render_to`) mints a new UUID on every access, so any code that reads `render_to` more than once without this pinning will drift. It renders once, under a placeholder ID, and builds both `js` (drawing under the chart's ID) and `placed_js` (drawing under the ID held by the JS variable `TARGET_VARIABLE`, `__cxTarget`). `from_canvases()` gives unique IDs to charts that share a `render_to` |
| `CXHtmlDocument` | Arranges charts in a grid (`columns`, `gap`) and provides the HTML in the four forms contexts need: `page()` (complete document), `fragment(library)` (for insertion into an existing page; `library` is `LIBRARY_NONE` / `LIBRARY_TAGS` / `LIBRARY_LOADER`), and the separate parts `layout_html()` (canvases only) plus `scripts_html()` / `chart_js()` / `loader_js()`. `fill_to_width` / `fill_to_height` (via `FILL_JS`) make charts follow their container; in `page()` the body then takes the window's height and does not scroll in a filled dimension (CanvasXpress's edge toolbars sit a border's width past the chart, and a classic scrollbar brought in by that overflow would shrink the chart and start a redraw loop). Every chart is created through `window.canvasxpress.placeChart()` (`PLACE_JS`, §3.4), found in the page by its cell's `data-canvasxpress-render` token (`tokens`, one per chart and document), and exposed as the global `chart_<id>` in every library mode |

### 3.2 Library modes

| Mode | How the library arrives | Used by |
|---|---|---|
| `LIBRARY_NONE` | The page already provides it (e.g. a Shiny app head); only a license tag is added | embedded contexts |
| `LIBRARY_TAGS` | `<link>` + license + library `<script>` elements precede the charts; the browser parses them in order | saved pages, Quarto/RMD documents, classic notebooks' exported pages |
| `LIBRARY_LOADER` | A `<script>` element runs `window.canvasxpress.loadLibrary(...)` from `canvasxpress-loader.js`, which loads the stylesheet, then the **license, then the library**, once per page, and only then runs the chart code | live pages that are already displayed: Jupyter outputs, Streamlit components, the Dash and NiceGUI components, the repr display hook |

**There is exactly one on-demand loader** (`canvasxpress-loader.js`, exposed as
`LOADER_JS` in Python). It dedupes script loads by URL on
`window.canvasxpress._scriptLoads` so every chart in a page shares one library
load, loads the license before the library so charts are created under the
license, and reuses `window.CanvasXpress` if the page already provides it. New
code that injects library or stylesheet tags on its own is a bug; extend the
loader or use `CXLibraryAssets` instead.

### 3.3 Escaping rule

`CanvasXpress.render_to_html_parts()` returns chart JavaScript **unescaped** —
chart data may legitimately contain `</script>` (in labels, tooltips, ...). Any
JavaScript that enters a `<script>` element must go through
`escape_script()` (via `script_element()`), which writes `</script` as
`<\/script`. Rendering paths that splice chart JS into HTML text without this
step break on such data.

### 3.4 ID rules

- A chart's `render_to` is its element ID and its CanvasXpress `renderTo`.
- Anonymous charts generate a fresh UUID per access; **capture the ID once**
  (this is what `CXChartAssets.from_canvas()` does by fixing it on a copy).
- Charts that share an ID in one document get unique variants
  (`CXChartAssets.from_canvases()`, Streamlit's duplicate-ID handling).
- Charts can still meet an ID already in the page: an earlier notebook output
  with the same `render_to`, or a Shiny output named like its chart.
  `placeChart()` (`canvasxpress-place.js`) checks at draw time: if another
  element has the chart's ID, the chart's canvas is renamed `<id>_<token>` and
  drawn under that, and such renamed charts are destroyed once their canvas
  leaves the page. Otherwise the chart keeps exactly its `render_to`, so
  re-rendering an output replaces its chart (the creation JS destroys an
  existing chart with the same ID first).
- `placeChart()` also waits for htmx to settle before drawing a chart that an
  htmx swap inserted (while the cell is inside `.htmx-settling`/`.htmx-added`):
  during settle htmx copies the replaced canvas's attributes onto the new one
  and restores them afterwards, which would wipe the drawing and shrink the
  chart. Charts are therefore never drawn by `CXHtmlDocument` scripts except
  through `placeChart()`.

### 3.5 Import direction

```
canvasxpress.canvas  ◄──  canvasxpress.render.*  (all of them)
canvasxpress.data/config/js  ◄──  canvasxpress.canvas
```

The core (`canvas.py`, `data/`, `config/`, `js/`, `util/`) **never imports
`canvasxpress.render` at module level** — the dependency points the other way.
Code in the core that needs the render layer (today: only
`CanvasXpress._repr_mimebundle_`) imports it **locally, inside the function**,
which is safe because such code runs at display time, not import time. Do not
"fix" this with top-level imports; it creates a cycle.

---

## 4. Entry Points

| Entry | What it does |
|---|---|
| `graph(cx, ...)` (`plot.py`) | Detects the context at each call (a running framework app, or `CANVASXPRESS_TARGET_CONTEXT`) and dispatches to the matching renderer. The primary user API |
| `cx_*` builders (`eval.py`) | Convenience builders (`cx_roc`, `cx_pr`, `cx_confusion`, `cx_calibration`, `cx_learning_curve`, `cx_importance`, `cx_shap`) that compute ROC/PR sweeps, AUC, average precision, calibration bins/ECE, confusion counts, and mean absolute SHAP in pure Python from a caller's DataFrame and return ready-to-render `CanvasXpress` objects; a WARNING is logged on the `canvasxpress-python` logger when built against a pinned engine edition older than 73.8.0 |
| The renderers (`render/*.py`) | Explicit, per-platform rendering: `CXNoteBook`, Streamlit `plot()`, `CXDashElement`, Shiny outputs, `CXNiceGUIElement` / NiceGUI `plot()`, `CXHtml` (RStudio), `CXBrowserPopup`, image export |
| `CanvasXpress._repr_mimebundle_` | The IPython display hook: a `CanvasXpress` object that is the result of a notebook cell (or passed to `display()`) renders on its own. It emits `text/plain` (= `repr()`), `text/html` (`CXHtmlDocument.fragment(LIBRARY_LOADER)` — canvas + escaped shared-loader script), and `application/javascript` (`CXHtmlDocument.loader_js()` — the same loader, which is exactly what `IPython.display.Javascript` emits). It is built from the shared layer per §3, so the hook and `CXNoteBook` cannot drift. Only IPython's display machinery invokes it; plain-Python platforms are never affected |
| `render/context` directly | Advanced users build pages themselves: `CXHtmlDocument([...]).page()` / `.fragment(LIBRARY_TAGS)` |

**Display-hook rule:** new IPython representations for a chart (mime types,
`display()` behavior) are expressed through the shared layer the same way
`_repr_mimebundle_` is — never with bespoke templates in `canvas.py`.

---

## 5. How Each Platform Renders

| Platform | Renderer | Library mode | Notes |
|---|---|---|---|
| Jupyter / IPython | `CXNoteBook` + `_repr_mimebundle_` | `LIBRARY_LOADER` | Two representations per render: HTML (canvases) and `application/javascript` (shared loader). Frontends that sanitize HTML output (JupyterLab, Notebook 7) rely on the JavaScript representation, which is the one `IPython.display.Javascript` produces |
| Streamlit | `plot()` | `LIBRARY_LOADER` (in-app) | Custom Components v2 renders in the app DOM (charts share one library copy, can broadcast); iframes + `page()` on older releases. `fill_to_width`/`fill_to_height` via `FILL_JS` |
| Dash | `CXDashElement` | `LIBRARY_LOADER` (in-app) | Component defined in Python (`render/dash.py`), backed by `canvasxpress-react.js` which uses the shared loader |
| Shiny | tags/outputs in `shiny.py` | `LIBRARY_NONE` | The app head provides the library; a license is still loaded |
| NiceGUI | `CXNiceGUIElement` | `LIBRARY_LOADER` (in-app) | A NiceGUI element backed by the Vue component `canvasxpress_nicegui.js`, which NiceGUI loads as an ES module; the shared loader and fill scripts are registered as NiceGUI libraries and imported by it. Charts render in the page DOM (one library copy, can broadcast); duplicate `render_to` IDs get a suffix as in Streamlit. Gated: see §5.1 |
| RStudio | `show_in_rstudio_viewer()`, `CXHtml` | `page()` / `LIBRARY_TAGS` | `graph()` writes a full `page()` to R's temp folder and opens it with `rstudioapi::viewer()`, calling R through reticulate's `r` object in `__main__` when reticulate runs Python (`reticulate_r()`), else through rpy2 where it is installed (the `rstudio` extra installs nothing). rpy2 is not used under reticulate: in the RStudio window it cannot start the `R CMD config` subprocess it runs on import (`WinError 6`). Neither Shiny nor IPython is imported (`CXShinyWidget._repr_rstudio_viewer_` delegates to it). `CXHtml` gives HTML for Quarto and saved pages, with the same naming as Jupyter for `output_file` directories |
| Browser | `CXBrowserPopup` | `LIBRARY_TAGS` | Saved in a per-user temp folder, named after the charts (`files.py`), opened locally; browser/OS detection via `context/platform.py` |
| Image | `image.py` | — | PNG/SVG through Node.js + `canvasxpress-cli` (headless Chromium via Playwright), installed once into `temp_directory()/node` (staged, then renamed into place) and run as `node <cli> ...` from an argument list, never a shell string; each export writes to a short-lived `images-*` folder there. No HTML of our own. Without Node.js the renderers warn (`RuntimeWarning`) and return no images, and `convert_to_image` returns None |
| JSON | `json.py` | — | `convert_to_reproducible_json`: the `{data, config, ...}` spec with no HTML/JS |

`graph()` detects the context at every call (`get_target_context()`). A valid
`CANVASXPRESS_TARGET_CONTEXT` wins; otherwise it checks, in order: Jupyter, NiceGUI, Dash, Shiny, Streamlit, RStudio. A framework is chosen only
while one of its apps is running, never because it is installed or imported, and
detection never imports a framework that the app has not imported itself:

| Framework | Running when |
|---|---|
| NiceGUI | a NiceGUI page or script is being built (`is_nicegui_active()`) |
| Dash | `dash.get_app()` returns an app (`is_dash_available()`) |
| Shiny | `shiny.session.get_current_session()` returns a session (`is_shiny_available()`; `SHINY_HOST` still works) |
| Streamlit | `runtime.exists()` or a script-run context (`is_streamlit_active()`) |

RStudio comes last, so an app running inside the IDE renders for its framework.
When a call finds no context, `graph()` uses the context detected at import time
(`CANVASXPRESS_TARGET_CONTEXT` included). If that is also unknown, it raises an
error that `unknown_context_hint()` makes specific, for example when Dash is
imported but no `Dash` app exists yet. `is_streamlit_available()` still means
"installed"; nothing uses it for detection.

### 5.1 Platform gates and framework editions

The package supports Python 3.8+, while frameworks drop older Pythons over time.
NiceGUI is the example: 4.x needs Python 3.11+, 3.7-3.19 need 3.10, 3.0-3.6 need
3.9, and 2.24 is the last line for 3.8. The NiceGUI renderer works unchanged on
all of them (tested: 2.24.2 on 3.8, 3.0.0 and 3.6.0 on 3.9, 3.19.0 on 3.10, 4.2.0
on 3.13), so every supported Python gets the newest framework edition it can run
(`NICEGUI_EDITIONS` / `nicegui_edition()` in `render/environment.py`). Two layers
carry this:

1. **Install**: the framework extra has one requirement per Python range, each
   flooring the framework at the edition that range should get
   (`nicegui>=2.24 ; python_full_version < '3.9'`, `>=3.0` on 3.9, `>=3.7` on
   3.10, `>=4` on 3.11+; also in `all`). The floors matter for uv's universal
   lock, which would otherwise settle every Python on the oldest edition; pip
   and `uv pip` pick the newest release whose `requires-python` admits the
   running Python. A unit test keeps the extra and `NICEGUI_EDITIONS` in step.
2. **Use**: the renderer module calls its gate (`require_nicegui_support()`) at
   import, before importing the framework. Without the framework, or with a
   release older than the renderer supports (`NICEGUI_MIN_VERSION`, 2.24), it
   logs at ERROR on the `canvasxpress-python` logger and raises
   `CXUnsupportedPlatformError` (a `RuntimeError`, so `except ImportError` does
   not hide it), naming what was found and the edition the running Python
   should get. `graph()` reaches the same gate through the renderer import, so a
   detected context on an unsupported platform fails loudly rather than drawing
   elsewhere.

A renderer whose framework has no edition for some supported Python adds a
Python check to its gate and an environment marker that leaves the framework out
of the extra there. The renderer module itself stays Python 3.8 syntax (vermin
checks it).

---

## 6. Shipped JavaScript Resources (`render/resources/`)

Plain JavaScript, no build step, no npm dependency; each is read into Python at
import time (`LOADER_JS`, `FILL_JS`) or served to the host page (Dash, React,
NiceGUI). They must stay readable, ES5-compatible, and free of build tooling.
The one exception is `canvasxpress_nicegui.js`, which must be an ES module
(`import`/`export default`) because NiceGUI loads Vue components that way; it is
otherwise ES5. Its name uses an underscore because NiceGUI turns a component's
file name into a JavaScript identifier. The loader and fill scripts stay classic scripts that also work
when imported as modules (they only touch `window.canvasxpress`).

| File | Defines |
|---|---|
| `canvasxpress-loader.js` | `window.canvasxpress.loadLibrary({jsUrl, cssUrl, licenseUrl})` — the single on-demand loader (§3.2) |
| `canvasxpress-place.js` | `window.canvasxpress.placeChart(id, token, create)` — creates each `CXHtmlDocument` chart in its cell: under a unique ID when another element has the chart's ID, after htmx has settled, releasing renamed charts whose canvas has left the page (§3.4). Included before the chart scripts in every page, fragment and loader script; defines itself once per page |
| `canvasxpress-fill.js` | `window.canvasxpress.fillContainer(...)` — `fill_to_width`/`fill_to_height` via a debounced `ResizeObserver`/window resize; package behavior, distinct from the CanvasXpress `resizable` config |
| `canvasxpress-react.js` | The CanvasXpress React wrapper used by the Dash component; uses the loader |
| `canvasxpress-dash.js` | The `CXDashElement` Dash component script |
| `canvasxpress_nicegui.js` | The Vue component behind `CXNiceGUIElement`; imports the loader and fill scripts, which the element registers as NiceGUI libraries named `canvasxpress-loader` and `canvasxpress-fill` |

Non-Python files must be listed in `[tool.setuptools.package-data]` in
`pyproject.toml` (and `MANIFEST.in`) or they are left out of the wheel.

---

## 7. Python 3.8 Rule (applies to all package logic)

Everything under `canvasxpress/` — including the agent-skills `.py` modules —
must be pure Python 3.8: `typing.List/Dict/Optional/Union` (never `list[int]`
or `X | Y`), no `str.removeprefix()`, no `match`, no `importlib.resources.files()`
without a guarded backport (reference pattern:
`canvasxpress/agent_skills/canvasxpress_charts/__init__.py`). Version-guarded
code marks the newer-API line with `# novermin`. Enforced by ruff
(`target-version = "py38"`) and vermin; agent-skill **content** (`.md` files)
may use modern Python. Tests run on 3.8 in CI and must execute there too.
Full detail: `AGENTS.md` and the `project_development` skill.

---

## 8. Agent Skills

The package ships four skills for end-user coding agents
(`canvasxpress_charts`, `canvasxpress_events`, `canvasxpress_notebooks`,
`canvasxpress_validator`) under `canvasxpress/agent_skills/`. `canvasxpress/__init__.py`
installs/refreshes them into standard agent directories on import
(`install_skills` in `agent_skills/registry.py`). These are **product
documentation**: whenever a user-facing capability changes, the corresponding
skill content changes with it. The project's own working skills
(`project_development`, `project_testing`) live in `.opencode/skills/`, are
tracked in git, and are never installed into user directories.

---

## 9. Extension Recipes

**Add a new platform renderer.** Create `render/<platform>.py` as a thin
adapter: build the HTML/JS/CSS through `CXHtmlDocument` / `CXChartAssets` /
`CXLibraryAssets` (picking a library mode from §3.2), add the framework extra
in `pyproject.toml`, wire detection into `plot.py`, add a subskill under
`canvasxpress/agent_skills/canvasxpress_charts/`, and add platform visual tests
under `tests/functional/platform/<platform>/` (canon shared across platforms —
see `tests/functional/platform/README.md`). If newer framework releases
drop older Pythons, floor the extra per Python range and gate the renderer
(§5.1), as `render/nicegui.py` does.

**Add a representation to the IPython display hook.** Extend
`CanvasXpress._repr_mimebundle_`. The new representation must be produced by the
shared layer (§4 display-hook rule), and `text/plain` must remain `repr()` so
frontends that understand nothing new behave as before.

**Change library loading or sizing behavior.** Change
`canvasxpress-loader.js` / `canvasxpress-fill.js` (or `CXLibraryAssets`), not
the call sites. Every consumer — Jupyter, Streamlit, Dash, the display hook —
picks up the change at once.

**Add chart data/config/event types.** Work in `data/`, `config/`, `js/`; the
HTML pipeline consumes them through `render_to_html_parts()` and
`prepare_html_element_parts()`, which should stay the only two spec→HTML seams
in the core.

**Add shipped JavaScript.** Put it in `render/resources/`, list it in
`[tool.setuptools.package-data]` and `MANIFEST.in`, and read it into Python in
`render/context/assets.py` (or serve it like the Dash/React resources).

---

## 10. Keeping this file current

Update `ARCHITECTURE.md` in the same change as:

- adding, removing, or renaming a module, renderer, or shipped resource;
- changing the HTML/JS/CSS pipeline (`render/context/`, `render/resources/`),
  including new library modes, loader behavior, or escaping rules;
- changing import direction or adding a new core→render seam;
- adding or changing an IPython display representation;
- adding a skill or changing which skills ship with the package.

The corresponding docstrings and agent-skill content change in the same commit.
`AGENTS.md` remains the source for process (environment, build, CI, testing);
this document is the source for structure.

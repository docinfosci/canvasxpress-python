"""
Captures the screenshot of each example for its guide and the README.

Each example is started (or its page built), opened in headless Chromium at a
fixed window size, and saved as examples/<platform>/screenshot.png once its
charts have drawn. Run from the repository root with the dev extra installed:

    python examples/capture.py              # every example
    python examples/capture.py nicegui dash # some of them

Needs Playwright's Chromium (`python -m playwright install chromium`) and
network access, as CanvasXpress loads from its CDN. The rstudio example also
needs R with the reticulate and rstudioapi packages; Rscript is found on the
PATH or, on Windows, from R's registry entry.
"""

import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Tuple

import psutil
from playwright.sync_api import sync_playwright

EXAMPLES = Path(__file__).resolve().parent
REPO = EXAMPLES.parent
WINDOW = {"width": 1280, "height": 960}
CHARTS = ("stripes", "anomaly")
STARTUP_TIMEOUT_S = 120
SETTLE_MS = 2500


class Example(NamedTuple):
    """How to start an example and where to look at it."""

    command: List[str]
    """The command, with {port} for a server's port and {python} for this interpreter."""
    path: str = "/"
    """The page to open: a URL path for a server, or a file the command writes."""
    server: bool = True
    """True for a server to open at http://127.0.0.1:{port}{path}; False for a page file."""
    charts: Tuple[str, ...] = CHARTS
    """The IDs of the charts to wait for."""
    window: Optional[Dict[str, int]] = None
    """The window size, if not WINDOW."""


EXAMPLE_LIST: Dict[str, Example] = {
    "nicegui": Example(["{python}", "examples/nicegui/app.py"]),
    "streamlit": Example(
        [
            "{python}",
            "-m",
            "streamlit",
            "run",
            "examples/streamlit/app.py",
            "--server.port",
            "{port}",
            "--server.headless",
            "true",
        ]
    ),  # fmt: skip
    "dash": Example(["{python}", "examples/dash/app.py"]),
    "shiny": Example(
        ["{python}", "-m", "shiny", "run", "--port", "{port}", "examples/shiny/app.py"]
    ),
    "flask": Example(["{python}", "examples/flask/app.py"]),
    "fastapi": Example(["{python}", "examples/fastapi/app.py"]),
    "jupyter": Example(
        ["{python}", "examples/jupyter/build_page.py", "--highlights"],
        path="examples/jupyter/.capture/highlights.html",
        server=False,
    ),
    "script": Example(
        ["{python}", "examples/script/app.py", "--no-browser"],
        path="examples/script/.capture/warming.html",
        server=False,
    ),
    # RStudio's Viewer pane shows one chart per graph() call: the last of them.
    "rstudio": Example(
        ["{rscript}", "examples/rstudio/preview_viewer.R"],
        path="examples/rstudio/.capture/viewer-2.html",
        server=False,
        charts=("anomaly",),
        window={"width": 960, "height": 600},
    ),
}


def rscript() -> str:
    """The Rscript program, from the PATH or, on Windows, R's registry entry."""
    found = shutil.which("Rscript")
    if found:
        return found
    if sys.platform == "win32":
        import winreg

        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(hive, r"Software\R-core\R") as key:
                    home = winreg.QueryValueEx(key, "InstallPath")[0]
            except OSError:
                continue
            candidate = Path(home) / "bin" / "Rscript.exe"
            if candidate.exists():
                return str(candidate)
    raise RuntimeError("Rscript not found: install R, or put it on the PATH")


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def stop_tree(process: subprocess.Popen) -> None:
    try:
        parent = psutil.Process(process.pid)
        procs = parent.children(recursive=True) + [parent]
    except psutil.NoSuchProcess:
        return
    for proc in procs:
        try:
            proc.kill()
        except psutil.NoSuchProcess:
            pass
    psutil.wait_procs(procs, timeout=15)


def wait_for(url: str, process: subprocess.Popen) -> None:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.monotonic() + STARTUP_TIMEOUT_S
    while True:
        try:
            opener.open(url, timeout=5)
            return
        except Exception:
            if process.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError(f"{url} did not come up")
            time.sleep(1)


def capture(name: str, example: Example, browser) -> Optional[str]:
    """Captures one example. Returns a problem, or None on success."""
    port = free_port()
    tools = {"port": port, "python": sys.executable}
    if any("{rscript}" in part for part in example.command):
        tools["rscript"] = rscript()
    command = [part.format(**tools) for part in example.command]
    # RETICULATE_PYTHON has R's reticulate host this interpreter.
    env = dict(
        os.environ,
        PORT=str(port),
        PYTHONUNBUFFERED="1",
        RETICULATE_PYTHON=sys.executable,
    )
    env.pop("PYTEST_CURRENT_TEST", None)
    process = subprocess.Popen(command, cwd=str(REPO), env=env)
    try:
        if example.server:
            url = f"http://127.0.0.1:{port}{example.path}"
            wait_for(url, process)
        else:
            process.wait(timeout=STARTUP_TIMEOUT_S)
            url = (REPO / example.path).resolve().as_uri()

        page = browser.new_page(viewport=example.window or WINDOW)
        errors: List[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        for chart in example.charts:
            page.wait_for_function(
                "id => [...document.querySelectorAll('canvas')].some("
                "c => c.id === id || c.id.startsWith(id + '_'))"
                " && window.CanvasXpress",
                arg=chart,
                timeout=60000,
            )
        page.wait_for_timeout(SETTLE_MS)
        out = EXAMPLES / name / "screenshot.png"
        page.screenshot(path=str(out))
        page.close()
        print(f"{name}: wrote {out.relative_to(REPO)}")
        return "; ".join(errors) or None
    finally:
        stop_tree(process)


def main(names: List[str]) -> int:
    unknown = [name for name in names if name not in EXAMPLE_LIST]
    if unknown:
        print(
            f"Unknown examples: {', '.join(unknown)}; known: {', '.join(EXAMPLE_LIST)}"
        )
        return 2
    problems = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for name in names or list(EXAMPLE_LIST):
            try:
                problem = capture(name, EXAMPLE_LIST[name], browser)
            except Exception as error:  # report and carry on with the rest
                problem = str(error)
            if problem:
                problems[name] = problem
        browser.close()
    for name, problem in problems.items():
        print(f"{name}: {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

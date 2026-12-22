"""
Runs warming.ipynb without a notebook server and saves the result as a web page.

The notebook is executed in a fresh Jupyter kernel, exactly as "Run All" would,
and exported to HTML with nbconvert. The export keeps every cell's HTML and
JavaScript output, so the page draws the same interactive charts the notebook
does. From the repository root:

    python examples/jupyter/build_page.py               # the whole notebook
    python examples/jupyter/build_page.py --highlights  # the screenshot's view

writes examples/jupyter/.capture/warming.html, or highlights.html: the title and
the cells that draw the global charts, which examples/capture.py photographs for
the guide. The notebook file itself is not changed. Needs the jupyter extra:
pip install "canvasxpress[jupyter]".
"""

import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbconvert import HTMLExporter

HERE = Path(__file__).resolve().parent
NOTEBOOK = HERE / "warming.ipynb"
PAGE = HERE / ".capture" / "warming.html"
TIMEOUT_S = 180


def build(highlights: bool = False) -> Path:
    """
    Executes the notebook and saves it as a page.

    Args:
        highlights: Keep only the title and the two cells that draw the global
            charts, so that they fit in one screenshot. Every cell still runs.

    Returns:
        The page's path.
    """
    notebook = nbformat.read(str(NOTEBOOK), as_version=4)

    # The kernel starts in the notebook's folder, as it would in Jupyter, so the
    # notebook's relative path to the data resolves.
    NotebookClient(
        notebook,
        timeout=TIMEOUT_S,
        kernel_name="python3",
        resources={"metadata": {"path": str(HERE)}},
    ).execute()

    if highlights:
        notebook.cells = [notebook.cells[0]] + [
            cell for cell in notebook.cells if cell.source.startswith("graph(")
        ]

    html, _ = HTMLExporter().from_notebook_node(notebook)

    page = PAGE.with_name("highlights.html") if highlights else PAGE
    page.parent.mkdir(exist_ok=True)
    page.write_text(html, encoding="utf-8")
    return page


if __name__ == "__main__":
    print(f"wrote {build(highlights='--highlights' in sys.argv)}")

"""
Image export: renders CanvasXpress charts into PNG or SVG files with Node.js and the
`canvasxpress-cli` package, which draws each chart in a headless Chromium through
Playwright.

The Node packages are installed once into a `node` folder in the package's per-user
working directory (`temp_directory()`), never into the current working directory or
the package, and reused on later calls. Node.js and npm are found on the `PATH` with
`shutil.which`, so that npm is found as `npm.cmd` on Windows, and every command is
run from an argument list rather than a shell string.

When Node.js is not available, or its packages cannot be installed, image export
warns and produces no images instead of raising.
"""

import json
import os
import shutil
import subprocess
import tempfile
import threading
import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from canvasxpress.canvas import CanvasXpress
from canvasxpress.render.base import CXRenderable
from canvasxpress.render.context import temp_directory
from canvasxpress.render.json import CXJSON

PNG_IMAGE: str = "png"
SVG_IMAGE: str = "svg"

MAX_NODE_WAIT_SECONDS: int = 60
"""The longest wait for Node.js to render the images of one chart or page."""

MAX_NODE_INSTALL_SECONDS: int = 600
"""The longest wait for each installation step, which downloads the Node packages
and, the first time, Playwright's Chromium."""

CX_CLI_PACKAGE: str = "canvasxpress-cli"

NODE_DIRECTORY_NAME: str = "node"
"""The folder of `temp_directory()` into which the Node packages are installed."""

_INSTALL_LOCK = threading.Lock()


class CXImageExportUnavailable(RuntimeError):
    """
    Raised internally when Node.js, npm or the Node packages needed for image
    export are not available. The renderers catch it and produce no images.
    """


def node_directory() -> Path:
    """
    Provides the folder into which the Node packages for image export are
    installed: `node` in the package's per-user working directory.

    Returns:
        The path of the folder, which may not exist yet.
    """
    return temp_directory() / NODE_DIRECTORY_NAME


def _cli_script(directory: Path) -> Path:
    return directory / "node_modules" / CX_CLI_PACKAGE / "bin" / "canvasxpress"


def _find_executable(name: str) -> str:
    """
    Finds a Node.js program on the PATH, including Windows' `npm.cmd`.

    Raises:
        CXImageExportUnavailable: If the program cannot be found.
    """
    executable = shutil.which(name)
    if executable is None:
        raise CXImageExportUnavailable(
            f"Image rendering is unavailable: `{name}` was not found on the PATH. "
            f"Install Node.js (https://nodejs.org) to export images."
        )

    return executable


def _run_install_step(command: List[str], directory: Path) -> None:
    try:
        result = subprocess.run(
            command,
            cwd=str(directory),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=MAX_NODE_INSTALL_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise CXImageExportUnavailable(
            f"Image rendering is unavailable. Cannot interact with Node: {error}"
        )

    if result.returncode != 0:
        output = (result.stdout or b"").decode("utf-8", errors="replace")
        raise CXImageExportUnavailable(
            f"Image rendering is unavailable. "
            f"Cannot install the canvasxpress NodeJS package: {output}"
        )


def install_cx_in_nodejs() -> Path:
    """
    Installs the canvasxpress-cli NodeJS package, and the Chromium it renders
    with, into `node_directory()` if they are not installed there yet.

    The packages are installed into a new folder beside it, which is then renamed,
    so that a process never sees a half-finished installation. If another process
    finishes first, its installation is kept and this one is discarded.

    Returns:
        The folder holding the installation.

    Raises:
        CXImageExportUnavailable: If Node.js or npm cannot be found, or the
            packages cannot be installed.
    """
    directory = node_directory()
    if _cli_script(directory).exists():
        return directory

    with _INSTALL_LOCK:
        if _cli_script(directory).exists():
            return directory

        npm = _find_executable("npm")
        node = _find_executable("node")

        staging = Path(
            tempfile.mkdtemp(
                prefix=f"{NODE_DIRECTORY_NAME}-", dir=str(directory.parent)
            )
        )
        try:
            (staging / "package.json").write_text(
                json.dumps(
                    {"name": "canvasxpress-python-image-export", "private": True}
                ),
                encoding="utf-8",
            )
            _run_install_step(
                [
                    npm,
                    "install",
                    CX_CLI_PACKAGE,
                    "--prefix",
                    str(staging),
                    "--no-audit",
                    "--no-fund",
                ],
                staging,
            )
            playwright_cli = staging / "node_modules" / "playwright" / "cli.js"
            if playwright_cli.exists():
                _run_install_step(
                    [node, str(playwright_cli), "install", "chromium"], staging
                )

            if not _cli_script(staging).exists():
                raise CXImageExportUnavailable(
                    f"Image rendering is unavailable: {CX_CLI_PACKAGE} was not "
                    f"installed."
                )

            if directory.exists():
                # An unfinished installation left by an interrupted process.
                shutil.rmtree(str(directory), ignore_errors=True)
            try:
                staging.rename(directory)
            except OSError:
                # Another process installed it first; keep that installation.
                if not _cli_script(directory).exists():
                    raise CXImageExportUnavailable(
                        f"Image rendering is unavailable: cannot create {directory}."
                    )

        finally:
            if staging.exists():
                shutil.rmtree(str(staging), ignore_errors=True)

    return directory


def nodejs_modules_path() -> Path:
    """
    Returns the path to the node_modules folder holding the canvasxpress-cli
    package, installing it first if needed.

    Returns:
        The path to the node_modules directory, under `node_directory()`.

    Raises:
        CXImageExportUnavailable: If the package cannot be installed.
    """
    return install_cx_in_nodejs() / "node_modules"


CX_NODEJS_PATH: Optional[Path] = None


def get_nodejs_path() -> Path:
    """
    Returns the path to the CanvasXpress NodeJS CLI script, installing it first if
    needed. The script is run with `node`, not executed directly, so that it also
    runs on Windows.

    Returns:
        The path to the canvasxpress CLI script.

    Raises:
        CXImageExportUnavailable: If the package cannot be installed.
    """
    global CX_NODEJS_PATH
    if CX_NODEJS_PATH is None or not CX_NODEJS_PATH.exists():
        CX_NODEJS_PATH = _cli_script(nodejs_modules_path().parent)

    return CX_NODEJS_PATH


def _run_cli(arguments: List[str], image_format: str) -> List[Tuple[str, bytes]]:
    """
    Runs the CanvasXpress CLI with `node`, from the installation folder, writing
    into a new output folder that is removed afterwards.

    Returns:
        The name, without extension, and content of each image written.

    Raises:
        CXImageExportUnavailable: If Node.js or the CLI is not available.
        subprocess.TimeoutExpired: If Node.js takes too long.
    """
    script = get_nodejs_path()
    node = _find_executable("node")
    installation = script.parents[3]
    environment = dict(os.environ)
    environment["NODE_PATH"] = str(installation / "node_modules")

    output_directory = Path(
        tempfile.mkdtemp(prefix="images-", dir=str(temp_directory()))
    )
    try:
        result = subprocess.run(
            [node, str(script), image_format]
            + arguments
            + ["-o", str(output_directory)],
            cwd=str(installation),
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=MAX_NODE_WAIT_SECONDS,
        )
        if result.returncode != 0:
            return []

        images = []
        for image_file_path in sorted(output_directory.glob(f"*.{image_format}")):
            images.append((image_file_path.stem, image_file_path.read_bytes()))
        return images

    finally:
        shutil.rmtree(str(output_directory), ignore_errors=True)


def _warn_unavailable(error: Exception) -> None:
    warnings.warn(str(error), RuntimeWarning, stacklevel=3)


def render_html_as_image(
    url: str,
    format: Union[str, list] = PNG_IMAGE,
    width: Union[int, None] = None,
    height: Union[int, None] = None,
) -> list:
    """
    Renders a Web page with CanvasXpress chart declarations into one image per chart.

    Args:
        url: The URL to the HTML. Can be file:// or http[s]://.
        format: A str or list indicating whether PNG or SVG images should be produced.
        width: The width of the rendered image in pixels.
        height: The height of the rendered image in pixels.

    Returns:
        A list of dicts containing image data, if any. Each dict contains the chart
        id and the image binary data with format information. The list is empty,
        with a `RuntimeWarning`, if Node.js is not available.

    Raises:
        ValueError: If width or height are not integers or None, or if format is not
            PNG_IMAGE or SVG_IMAGE.
    """
    formats = format if isinstance(format, list) else [format]

    if not (isinstance(width, int) or width is None):
        raise ValueError("width must be an int or None.")
    if not (isinstance(height, int) or height is None):
        raise ValueError("height must be an int or None.")
    for image_format in formats:
        if image_format not in [PNG_IMAGE, SVG_IMAGE]:
            raise ValueError(
                "format must be one of PNG_IMAGE or SVG_IMAGE, or a list of each."
            )

    size_arguments: List[str] = []
    if width is not None:
        size_arguments += ["-x", str(width)]
    if height is not None:
        size_arguments += ["-y", str(height)]

    rendered_images: list = []
    for image_format in formats:
        try:
            images = _run_cli(size_arguments + ["-i", url], image_format)
        except CXImageExportUnavailable as error:
            _warn_unavailable(error)
            return []
        except subprocess.TimeoutExpired:
            continue

        for image_id, image in images:
            rendered_images.append(
                {
                    "id": image_id,
                    "image": {
                        "binary": image,
                        "format": image_format,
                    },
                }
            )

    return rendered_images


class CXImage(CXRenderable):
    """
    CXImage is a CXRenderable that renders CanvasXpress objects into PNG or SVG images
    without the need for a Web session at the client code level. NodeJS must be installed
    in the system, and the Python process must have permission to interact with NodeJS.
    The Node packages it uses are installed on first use into a `node` folder in the
    package's per-user working directory.
    """

    def __init__(self, *cx: Union[List[CanvasXpress], CanvasXpress, None]):
        """
        Initializes a new CXImage object.

        Args:
            cx: The CanvasXpress object(s) to be tracked. See the `canvas`
                property, except that on initialization cx can be None.
                Multiple CanvasXpress objects are supported provided that
                they have distinct `render_to` targets.

        Raises:
            TypeError: If any cx member is not a CanvasXpress instance.
        """
        super().__init__(*cx)

    def render(self, **kwargs: Any) -> list:
        """
        Renders the associated CanvasXpress objects into images using NodeJS.

        Args:
            kwargs: Supports the following parameters:
                format: A str or list[str] with the values 'png' or 'svg'.
                    Each tracked CanvasXpress object will be rendered into the
                    specified image formats. If not provided, then 'png' is assumed.

        Returns:
            A list of dicts, each containing image data and the render_to ID
            of the corresponding CanvasXpress chart. A chart that cannot be
            rendered is left out; the list is empty, with a `RuntimeWarning`, if
            Node.js is not available.

        Raises:
            ValueError: If format is not PNG_IMAGE or SVG_IMAGE.
        """
        format_arg = kwargs.get("format", [PNG_IMAGE])
        formats = format_arg if isinstance(format_arg, list) else [format_arg]
        for image_format in formats:
            if image_format not in [PNG_IMAGE, SVG_IMAGE]:
                raise ValueError(
                    "format must be one of PNG_IMAGE or SVG_IMAGE, or a list of each."
                )

        # Without Node.js there is nothing to do, so check first: the
        # reproducible JSON below also detects the platform, which runs programs.
        try:
            _find_executable("node")
        except CXImageExportUnavailable as error:
            _warn_unavailable(error)
            return []

        json_renderer = CXJSON(self.canvas)
        reproducible_jsons = json_renderer.render()

        rendered_images: List[Dict[str, Any]] = []

        for image_format in formats:
            for reproducible_json in reproducible_jsons:
                reproducible_data = json.loads(reproducible_json)
                data_text = json.dumps(reproducible_data.get("data"))
                config_text = json.dumps(reproducible_data.get("config"))

                try:
                    images = _run_cli(
                        ["-d", data_text, "-c", config_text], image_format
                    )
                except CXImageExportUnavailable as error:
                    _warn_unavailable(error)
                    return []
                except subprocess.TimeoutExpired:
                    continue

                for _, image in images:
                    rendered_images.append(
                        {
                            "id": reproducible_data.get("renderTo", "anonymous"),
                            "image": {
                                "binary": image,
                                "format": image_format,
                            },
                        }
                    )

        return rendered_images

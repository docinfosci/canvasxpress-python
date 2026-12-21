"""
This module provides functionality for detecting the platform context that is active, such as RStudio.
"""

import os
import sys
from os import environ
from typing import Optional, Tuple

from canvasxpress.util.cx_logger import get_logger

CANVASXPRESS_TARGET_CONTEXT: str = "CANVASXPRESS_TARGET_CONTEXT"
"""The ENV variable that can be set to indicate which context should be targetted regardless of what is detected.

Valid options are:

- rstudio
- shiny
- jupyter
- dash
- streamlit
- nicegui
- browser
"""

CONTEXT_BROWSER: str = "browser"
CONTEXT_DASH: str = "dash"
CONTEXT_JUPYTER: str = "jupyter"
CONTEXT_NICEGUI: str = "nicegui"
CONTEXT_RSTUDIO: str = "rstudio"
CONTEXT_SHINY: str = "shiny"
CONTEXT_STREAMLIT: str = "streamlit"
CONTEXT_UNKNOWN: str = "UNKNOWN"

VALID_CONTEXTS: list = [
    CONTEXT_BROWSER,
    CONTEXT_DASH,
    CONTEXT_JUPYTER,
    CONTEXT_NICEGUI,
    CONTEXT_RSTUDIO,
    CONTEXT_SHINY,
    CONTEXT_STREAMLIT,
]

NICEGUI_MIN_PYTHON: Tuple[int, int] = (3, 11)
"""The oldest Python release with which the NiceGUI renderer can be used. The
package itself supports Python 3.8, but NiceGUI 4 requires Python 3.11."""

NICEGUI_MIN_VERSION: Tuple[int, int] = (4, 0)
"""The oldest NiceGUI release supported by the NiceGUI renderer."""


class CXUnsupportedPlatformError(RuntimeError):
    """
    Raised when a renderer is used on a platform it does not support, such as
    the NiceGUI renderer on a Python release older than NiceGUI 4 requires.
    """


def _nicegui_version() -> Optional[str]:
    """
    Returns:
        The installed NiceGUI version, or None if NiceGUI is not installed.
    """
    try:
        from importlib.metadata import PackageNotFoundError, version

    except ImportError:  # pragma: no cover - importlib.metadata is in 3.8+
        return None

    try:
        return version("nicegui")

    except PackageNotFoundError:
        return None


def _version_tuple(text: str) -> Tuple[int, ...]:
    """
    Returns:
        The leading numeric release segments of a version, such as (4, 2) for
        "4.2.0rc1".
    """
    parts = []
    for part in text.split("."):
        digits = ""
        for character in part:
            if not character.isdigit():
                break
            digits += character
        if not digits:
            break
        parts.append(int(digits))
        if digits != part:
            break

    return tuple(parts)


def require_nicegui_support() -> None:
    """
    Confirms that the NiceGUI renderer can run: the Python release is at least
    `NICEGUI_MIN_PYTHON` and NiceGUI is installed at `NICEGUI_MIN_VERSION` or
    newer. The `nicegui` extra installs NiceGUI only on a supported Python, so
    this is what reports an unsupported platform, however NiceGUI was installed.

    Raises:
        CXUnsupportedPlatformError: If the Python release or NiceGUI is too old,
            or NiceGUI is not installed. The error is also logged on the
            `canvasxpress-python` logger.
    """
    python = sys.version_info[:3]
    nicegui = _nicegui_version()

    problems = []
    if python[:2] < NICEGUI_MIN_PYTHON:
        problems.append(
            "Python {} is older than the required {}".format(
                ".".join(str(part) for part in python),
                ".".join(str(part) for part in NICEGUI_MIN_PYTHON),
            )
        )
    if nicegui is None:
        problems.append("nicegui is not installed")
    elif _version_tuple(nicegui)[:2] < NICEGUI_MIN_VERSION:
        problems.append(
            "nicegui {} is older than the required {}".format(
                nicegui, ".".join(str(part) for part in NICEGUI_MIN_VERSION)
            )
        )

    if not problems:
        return

    message = (
        "CanvasXpress NiceGUI support requires Python {}+ and nicegui>={}, but {}. "
        'Use Python {} or newer and install "canvasxpress[nicegui]".'.format(
            ".".join(str(part) for part in NICEGUI_MIN_PYTHON),
            ".".join(str(part) for part in NICEGUI_MIN_VERSION),
            "; ".join(problems),
            ".".join(str(part) for part in NICEGUI_MIN_PYTHON),
        )
    )
    get_logger().error(message)
    raise CXUnsupportedPlatformError(message)


def is_rstudio_active() -> bool:
    """
    Indicates if RStudio is active at the time of function call.

    Returns:
        True if the RStudio IDE is running, False otherwise.
    """
    return bool(environ.get("RSTUDIO", False))


def is_shiny_available() -> bool:
    """
    Indicates if shiny is available at the time of function call.

    Returns:
        True if shiny is available, False otherwise.
    """
    try:
        import shiny  # noqa: F401
    except ModuleNotFoundError:
        return False

    return os.environ.get("SHINY_HOST") is not None


def is_dash_available() -> bool:
    """
    Indicates if dash is available at the time of function call.

    Returns:
        True if dash is available, False otherwise.
    """
    try:
        import dash

        return dash.get_app() is not None

    except ModuleNotFoundError:
        return False

    except Exception:
        return False


def is_ipython_available() -> bool:
    """
    Indicates if IPython is available at the time of function call.

    Returns:
        True if IPython is available with an active shell (Jupyter notebook or qtconsole),
        False otherwise.
    """
    try:
        from IPython import get_ipython

        ipython_instance = get_ipython()
        if ipython_instance is None:
            return False

        shell = ipython_instance.__class__.__name__
        if shell == "ZMQInteractiveShell":
            return True  # Jupyter notebook or qtconsole

        elif shell == "TerminalInteractiveShell":
            return False  # Terminal running IPython

        else:
            return False  # Other type (?)

    except ImportError:
        return False  # IPython is not installed, e.g. without the jupyter extra

    except NameError:
        return False

    # try:
    #     from IPython import get_ipython
    #
    #     return get_ipython().__class__.__name__ != "NoneType"
    #
    # except ModuleNotFoundError:
    #     return False
    #
    # except NameError:
    #     return False


def is_nicegui_active() -> bool:
    """
    Indicates if a NiceGUI page is being built at the time of function call:
    NiceGUI has been imported by the application and UI is being created, either
    in a page function or in a NiceGUI script. NiceGUI is not imported here, so
    an installed but unused NiceGUI is not detected.

    This does not check whether the NiceGUI renderer supports the platform, so
    that `graph()` reports an unsupported Python or NiceGUI release rather than
    drawing the chart somewhere else; see `require_nicegui_support()`.

    Returns:
        True if a NiceGUI page is being built, False otherwise.
    """
    if "nicegui" not in sys.modules:
        return False

    try:
        from nicegui import core
        from nicegui.slot import Slot

        # Slot.get_stack() is read directly: nicegui.context.slot_stack would
        # create a page as a side effect outside of a page.
        return bool(Slot.get_stack()) or bool(getattr(core, "script_mode", False))

    except Exception:
        return False


def is_streamlit_available() -> bool:
    """
    Indicates if streamlit is available at the time of function call.

    Returns:
        True if streamlit is available, False otherwise.
    """
    try:
        import importlib.util

        return importlib.util.find_spec("streamlit") is not None

    except ModuleNotFoundError:
        return False


def get_target_context() -> str:
    """
    Indicates the runtime context that should be targetted for illustrating charts.

    The context is determined by checking the environment variable CANVASXPRESS_TARGET_CONTEXT,
    then checking in order: Jupyter/IPython, NiceGUI, Dash, RStudio, Shiny, Streamlit.
    NiceGUI precedes Streamlit, which is chosen whenever it is installed.

    Returns:
        One of the options from VALID_CONTEXTS, or CONTEXT_UNKNOWN if no context is detected.
    """
    target = environ.get(CANVASXPRESS_TARGET_CONTEXT)

    if target is not None:
        if target in VALID_CONTEXTS:
            return target

    else:
        if is_ipython_available():
            return CONTEXT_JUPYTER
        if is_nicegui_active():
            return CONTEXT_NICEGUI
        if is_dash_available():
            return CONTEXT_DASH
        if is_rstudio_active():
            return CONTEXT_RSTUDIO
        if is_shiny_available():
            return CONTEXT_SHINY
        if is_streamlit_available():
            return CONTEXT_STREAMLIT

        return CONTEXT_UNKNOWN

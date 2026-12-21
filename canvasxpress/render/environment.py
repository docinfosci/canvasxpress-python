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

NICEGUI_MIN_VERSION: Tuple[int, int] = (2, 24)
"""The oldest NiceGUI release supported by the NiceGUI renderer: 2.24, the last
line of NiceGUI that supports Python 3.8, the package's own minimum."""

NICEGUI_EDITIONS: Tuple[Tuple[Tuple[int, int], str], ...] = (
    ((3, 8), "2.24"),
    ((3, 9), "3.6"),
    ((3, 10), "3.19"),
    ((3, 11), "4"),
)
"""The newest NiceGUI line each Python release can run, oldest Python first: a
Python release uses the line of the newest entry it reaches. Later NiceGUI
releases dropped the older Pythons, so the `nicegui` extra installs the newest
NiceGUI that the running Python supports, and these are the releases that it
reaches: 2.24 on Python 3.8, 3.6 on 3.9, 3.19 on 3.10 and 4.x on 3.11+."""


class CXUnsupportedPlatformError(RuntimeError):
    """
    Raised when a renderer is used on a platform it does not support, such as
    the NiceGUI renderer without NiceGUI, or with a NiceGUI release older than
    it supports.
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


def nicegui_edition(python: Optional[Tuple[int, ...]] = None) -> str:
    """
    Provides the newest NiceGUI line a Python release can run.

    Args:
        python: A Python release, such as (3, 9). Defaults to the running one.

    Returns:
        The NiceGUI line from `NICEGUI_EDITIONS`, such as "3.6".
    """
    release = tuple(python if python is not None else sys.version_info[:2])[:2]
    edition = NICEGUI_EDITIONS[0][1]
    for first_python, line in NICEGUI_EDITIONS:
        if release >= first_python:
            edition = line
    return edition


def require_nicegui_support() -> None:
    """
    Confirms that the NiceGUI renderer can run: NiceGUI is installed at
    `NICEGUI_MIN_VERSION` or newer. Every Python release the package supports
    can run a supported NiceGUI; `NICEGUI_EDITIONS` lists the newest each one
    gets. This reports an unsupported platform however NiceGUI was installed.

    Raises:
        CXUnsupportedPlatformError: If NiceGUI is not installed or is too old.
            The error is also logged on the `canvasxpress-python` logger.
    """
    nicegui = _nicegui_version()

    if nicegui is None:
        problem = "nicegui is not installed"
    elif _version_tuple(nicegui)[:2] < NICEGUI_MIN_VERSION:
        problem = f"nicegui {nicegui} is installed"
    else:
        return

    message = (
        "CanvasXpress NiceGUI support requires nicegui>={}, but {}. "
        'Install "canvasxpress[nicegui]", which installs the newest NiceGUI '
        "Python {} supports ({}).".format(
            ".".join(str(part) for part in NICEGUI_MIN_VERSION),
            problem,
            ".".join(str(part) for part in sys.version_info[:2]),
            nicegui_edition(),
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
    Indicates if a Shiny for Python session is active at the time of function
    call: a Shiny app is running the calling code, such as a `@render.ui`
    function, for a connected browser session. Shiny is not imported here, so
    an installed but unused Shiny is not detected.

    A `SHINY_HOST` environment variable is also accepted as a sign of Shiny, as
    in earlier releases, although Shiny for Python does not set it itself.

    Returns:
        True if a Shiny session is active, False otherwise.
    """
    if os.environ.get("SHINY_HOST") is not None:
        try:
            import shiny  # noqa: F401
        except ModuleNotFoundError:
            return False
        return True

    if "shiny" not in sys.modules:
        return False

    try:
        from shiny.session import get_current_session

        return get_current_session() is not None

    except Exception:
        return False


def is_dash_available() -> bool:
    """
    Indicates if a Dash app exists at the time of function call. Dash is never
    imported here: an app that has not imported Dash cannot have created one.

    Returns:
        True if a Dash app has been created, False otherwise.
    """
    if "dash" not in sys.modules:
        return False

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
    # A running IPython shell has imported IPython; importing it here would only
    # slow scripts down.
    if "IPython" not in sys.modules:
        return False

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
    that `graph()` reports an unsupported NiceGUI release rather than drawing
    the chart somewhere else; see `require_nicegui_support()`.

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


def is_streamlit_active() -> bool:
    """
    Indicates if a Streamlit app is running at the time of function call: the
    calling code runs under `streamlit run`, or in a Streamlit `AppTest`.
    Streamlit is not imported here, so an installed but unused Streamlit is not
    detected; see `is_streamlit_available()` for whether it is installed.

    Returns:
        True if a Streamlit app is running, False otherwise.
    """
    if "streamlit" not in sys.modules:
        return False

    try:
        from streamlit import runtime

        if runtime.exists():
            return True

    except Exception:
        pass

    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx

        try:
            return get_script_run_ctx(suppress_warning=True) is not None
        except TypeError:  # older Streamlit without suppress_warning
            return get_script_run_ctx() is not None

    except Exception:
        return False


def get_target_context() -> str:
    """
    Indicates the runtime context that should be targetted for illustrating charts.

    The context is determined by checking the environment variable
    CANVASXPRESS_TARGET_CONTEXT, then checking in order: Jupyter/IPython, NiceGUI,
    Dash, Shiny, Streamlit, RStudio. Each framework is detected only while one of
    its apps is running (a NiceGUI page being built, a Dash app created, a Shiny
    session or a Streamlit script running), never because it is installed, so
    one framework's app is not mistaken for another's when both are installed.
    RStudio, detected from its environment, comes last so that an app run from
    RStudio is drawn by its framework.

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
        if is_shiny_available():
            return CONTEXT_SHINY
        if is_streamlit_active():
            return CONTEXT_STREAMLIT
        if is_rstudio_active():
            return CONTEXT_RSTUDIO

        return CONTEXT_UNKNOWN


def unknown_context_hint() -> str:
    """
    Explains, where it can, why no context was detected: a framework that has
    been imported but is not running an app at the time of the call.

    Returns:
        A sentence to add to the error, or an empty string.
    """
    if "dash" in sys.modules:
        return (
            " Dash is imported but no Dash app exists yet: create the app with"
            " Dash(__name__) before calling graph()."
        )
    if "shiny" in sys.modules:
        return (
            " Shiny is imported but no Shiny session is active: call graph() inside"
            " a render function such as @render.ui, run by `shiny run`."
        )
    if "streamlit" in sys.modules:
        return (
            " Streamlit is imported but no Streamlit app is running: start the app"
            " with `streamlit run`."
        )
    return ""

"""
Tests for build_pkg_setup.py: the version string and the PyPI long description.
"""

import importlib.util
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parents[2] / "build_pkg_setup.py"
_spec = importlib.util.spec_from_file_location("build_pkg_setup", str(_SCRIPT))
build_pkg_setup = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_pkg_setup)

RAW = "https://raw.githubusercontent.com/docinfosci/canvasxpress-python/{}/examples/dash/screenshot.png"
PAGE = "https://github.com/docinfosci/canvasxpress-python/{}/{}/examples/dash/README.md"


@pytest.mark.parametrize("branch", ["main", "master"])
def test_release_branches_publish_the_readme_unchanged(branch):
    text = f"![shot]({RAW.format('main')}) [guide]({PAGE.format('blob', 'main')})"
    assert build_pkg_setup.pypi_readme(text, branch) == text


@pytest.mark.parametrize("branch", ["develop", "nicegui", "feat/examples"])
def test_other_branches_link_to_develop(branch):
    text = (
        f"![shot]({RAW.format('main')})\n"
        f"[guide]({PAGE.format('blob', 'main')})\n"
        f"[folder]({PAGE.format('tree', 'main')})\n"
        f"[file]({PAGE.format('raw', 'main')})\n"
    )
    expected = (
        f"![shot]({RAW.format('develop')})\n"
        f"[guide]({PAGE.format('blob', 'develop')})\n"
        f"[folder]({PAGE.format('tree', 'develop')})\n"
        f"[file]({PAGE.format('raw', 'develop')})\n"
    )
    assert build_pkg_setup.pypi_readme(text, branch) == expected


def test_other_links_are_left_alone():
    text = (
        "[pypi](https://pypi.org/project/canvasxpress)\n"
        "[badge](https://coveralls.io/github/docinfosci/canvasxpress-python?branch=main)\n"
        "[other repo](https://github.com/someone/else/blob/main/README.md)\n"
        "[pinned](https://github.com/docinfosci/canvasxpress-python/blob/v1.0/README.md)\n"
        "[repo home](https://github.com/docinfosci/canvasxpress-python)\n"
        "the main/ folder\n"
    )
    assert build_pkg_setup.pypi_readme(text, "develop") == text


@pytest.mark.parametrize(
    "branch, is_dev",
    [("main", False), ("master", False), ("develop", True), ("x", True)],
)
def test_version_marks_development_builds(branch, is_dev):
    version = build_pkg_setup.get_version(branch)
    assert (".dev" in version) is is_dev
    assert version.split(".")[0].isdigit()

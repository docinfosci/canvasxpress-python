"""Generate canvasxpress/version.txt and README.pypi.md at build time.

The date-based version string is written to canvasxpress/version.txt, which
setuptools reads dynamically via [tool.setuptools.dynamic] in pyproject.toml.

The file has a non-Python extension on purpose: a bare version string is not
valid Python, and coverage/coveralls would try to parse any ``.py`` file in
the package and fail (see coveralls NotPython errors on canvasxpress/version.py).

README.pypi.md is the package's long description, shown on PyPI and TestPyPI.
PyPI cannot follow relative links, so README.md links to this repository's
files on GitHub's main branch, which holds the released docs. Builds from any
other branch publish development editions to TestPyPI, so their copy links to
the develop branch instead. Both files are git-ignored.

Usage:
    python build_pkg_setup.py       # generate version.txt and README.pypi.md
    uv build                        # build the package (reads both dynamically)

Build process (CI / build_local.sh):
    python build_pkg_setup.py && uv build
"""

import os
import re
from datetime import datetime

import pytz
from git import Repo

buildtime = pytz.utc.localize(datetime.now())

RELEASE_BRANCHES = ("main", "master")
DEVELOPMENT_DOCS_BRANCH = "develop"

# Links to this repository's files on its main branch: rendered pages
# (github.com/<repo>/blob|tree|raw/main/...) and raw files
# (raw.githubusercontent.com/<repo>/main/...).
_MAIN_BRANCH_LINK = re.compile(
    r"(https://(?:github\.com/docinfosci/canvasxpress-python/(?:blob|tree|raw)"
    r"|raw\.githubusercontent\.com/docinfosci/canvasxpress-python))/main/"
)


def is_release_branch(branch_name: str) -> bool:
    """Whether a branch builds release editions, published to PyPI."""
    return branch_name in RELEASE_BRANCHES


def get_version(branch_name: str) -> str:
    """Return a PEP 440-compliant date-based version string.

    main/master  →  2026.10.21.200702292       (date + time, no .dev)
    other        →  2026.10.21.dev200702292    (date + .dev + time)
    """
    time_suffix = buildtime.strftime("%H%M%S") + buildtime.strftime("%f")[:3]

    if is_release_branch(branch_name):
        return f"{buildtime.year}.{buildtime.month}.{buildtime.day}.{time_suffix}"
    else:
        return f"{buildtime.year}.{buildtime.month}.{buildtime.day}.dev{time_suffix}"


def pypi_readme(text: str, branch_name: str) -> str:
    """Return the long description for a build from a branch.

    Release branches publish README.md as it is. Other branches publish it with
    its links to this repository's main branch pointed at the develop branch.
    """
    if is_release_branch(branch_name):
        return text
    return _MAIN_BRANCH_LINK.sub(rf"\1/{DEVELOPMENT_DOCS_BRANCH}/", text)


if __name__ == "__main__":
    branch_name = Repo(".").active_branch.name
    version = get_version(branch_name)

    # Remove the legacy version.py (a bare string in a .py file broke coveralls).
    legacy_py = os.path.join("canvasxpress", "version.py")
    if os.path.exists(legacy_py):
        os.remove(legacy_py)

    # Write version.txt (read by setuptools via [tool.setuptools.dynamic] file:)
    with open("canvasxpress/version.txt", "w") as fh:
        fh.write(f"{version}\n")
    print(f"Generated version.txt: '{version}'")

    # Write README.pypi.md (read by setuptools via [tool.setuptools.dynamic] readme)
    with open("README.md", encoding="utf-8") as fh:
        readme = fh.read()
    with open("README.pypi.md", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(pypi_readme(readme, branch_name))
    docs = branch_name if is_release_branch(branch_name) else DEVELOPMENT_DOCS_BRANCH
    print(f"Generated README.pypi.md: links to the {docs} branch")

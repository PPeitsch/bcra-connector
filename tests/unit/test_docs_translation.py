"""
The docs in Spanish follow the ones in English.

What has no translation shows up in English, in the middle of a page in Spanish, and
nothing fails. This does.
"""

import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("sphinx")
pofile = pytest.importorskip("babel.messages.pofile")

DOCS = Path(__file__).parents[2] / "docs"
CATALOGS = DOCS / "locale" / "es" / "LC_MESSAGES"
PAGES = [
    "api_reference",
    "configuration",
    "contributing",
    "examples",
    "index",
    "installation",
    "usage",
]


@pytest.fixture(scope="module")
def templates(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The texts of the docs, as Sphinx extracts them."""
    out = tmp_path_factory.mktemp("gettext")
    subprocess.run(
        [sys.executable, "-m", "sphinx", "-q", "-b", "gettext"]
        + [str(DOCS / "source"), str(out)],
        check=True,
        capture_output=True,
    )
    return out


@pytest.mark.parametrize("page", PAGES)
def test_every_text_has_a_translation(templates: Path, page: str) -> None:
    with open(templates / f"{page}.pot", "rb") as f:
        template = pofile.read_po(f)
    with open(CATALOGS / f"{page}.po", "rb") as f:
        catalog = pofile.read_po(f)

    missing = []
    for message in template:
        # The docstrings and the files in examples/ stay in English.
        ours = any(path.endswith(f"{page}.rst") for path, _ in message.locations)
        example = page == "examples" and "\n" in str(message.id)
        if not message.id or not ours or example:
            continue
        translation = catalog.get(message.id)
        if translation is None or not translation.string:
            missing.append(message.id)
    assert not missing, f"Without translation in docs/locale: {missing}"

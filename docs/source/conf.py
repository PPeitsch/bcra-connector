import os
import sys

# Add the parent directory to the Python path to allow importing bcra_connector
sys.path.insert(0, os.path.abspath("../.."))

# -- Project information -----------------------------------------------------
project = "BCRA API Connector"
copyright = "2024, Pablo Peitsch"
author = "Pablo Peitsch"

# Import version dynamically from package (single source of truth)
from bcra_connector.__about__ import __version__  # noqa: E402

release = __version__

# -- General configuration ---------------------------------------------------
extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "myst_parser",
]

# -- Languages ---------------------------------------------------------------
# The source is in English and the Spanish catalogs are in docs/locale. Read the Docs
# has a project per language and passes ``-D language=es`` to the Spanish one. What a
# catalog doesn't have shows up in English.
language = "en"
locale_dirs = ["../locale"]
gettext_compact = False
gettext_additional_targets = ["literal-block"]

# Support both RST and Markdown files
source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}

# Add any paths that contain templates here, relative to this directory.
templates_path = ["_templates"]

# List of patterns, relative to source directory, that match files and
# directories to ignore when looking for source files.
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

# -- Options for HTML output -------------------------------------------------
html_theme = "sphinx_rtd_theme"

# Correct the static path
# No static assets are shipped with the docs: the plots the examples produce are
# written to docs/build/ by whoever runs them, not published here.
html_static_path: list[str] = []

# -- Extension configuration -------------------------------------------------
autodoc_member_order = "bysource"
napoleon_google_docstring = False
napoleon_use_param = False
napoleon_use_ivar = True

# Add the examples directory to the list of extra paths
html_extra_path = ["../../examples"]

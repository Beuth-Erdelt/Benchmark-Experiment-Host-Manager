# Configuration file for the Sphinx documentation builder.

# -- Project information

project = 'Bexhoma'
copyright = '2021, Patrick K. Erdelt'
author = 'Patrick K. Erdelt'

import importlib.metadata

release = importlib.metadata.version('bexhoma')
version = release

#release = '0.6'
#version = '0.6.1'
language = 'en'

# -- General configuration

extensions = [
    'sphinx.ext.duration',
    'sphinx.ext.doctest',
    'sphinx.ext.autodoc',
    'sphinx.ext.autosummary',
    'sphinx.ext.intersphinx',
    #'sphinx_mdinclude',
    'myst_parser',
    #'m2r2',
]

# Anchors for headings up to level 4, as GitHub creates them, so that links like Page.md#heading resolve
myst_heading_anchors = 4

intersphinx_mapping = {
    'python': ('https://docs.python.org/3/', None),
    'sphinx': ('https://www.sphinx-doc.org/en/master/', None),
}
intersphinx_disabled_domains = ['std']

templates_path = ['_templates']
exclude_patterns = ['_build', 'logo/README.md']

# -- Options for HTML output

#html_theme = 'bizstyle'
html_theme = 'sphinx_rtd_theme'
html_theme_options = {
    'style_nav_header_background': '#FFFFFF',
}
html_static_path = ['_static']
html_css_files = ['custom.css']
html_logo = 'logo/bexhoma-logo-1-icon.svg'
html_favicon = 'logo/favicon.ico'

# -- Options for EPUB output
epub_show_urls = 'footnote'

#source_suffix = ['.rst', '.md']

todo_include_todos = True

import os
import sys
#sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, os.path.abspath('../'))

# Mock heavy optional dependencies so autodoc can import all subpackages
# without requiring scipy, seaborn, IPython, etc. in the build environment.
autodoc_mock_imports = [
    "scipy",
    "seaborn",
    "IPython",
    "dbmsbenchmarker",
    "kubernetes",
]

"""Sphinx configuration for the aitextbook skill plugin."""

import json
from pathlib import Path

project = "aitextbook"
author = "aitextbook contributors"
copyright = "2026, aitextbook contributors"
# The plugin version lives only in the manifests; scripts/check-plugins.py fails if they disagree.
release = json.loads(
    (Path(__file__).resolve().parents[1] / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
)["version"]
extensions = ["myst_parser"]
# Without dollarmath the build succeeds but prints raw dollar signs.
myst_enable_extensions = ["dollarmath"]
myst_fence_as_directive = ["math"]
html_theme = "furo"
exclude_patterns = ["_build"]
nitpicky = True

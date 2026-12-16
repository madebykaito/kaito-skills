"""Single source of truth for toolkit, methodology, schema, and manifest versions.

Bump rules:

- ``TOOLKIT_VERSION`` follows semver and reflects the published package version.
  Bump for any user-visible change (CLI flag added, error message reworded,
  default behavior changed).
- ``METHODOLOGY_VERSION`` follows semver and reflects the vendored
  methodology body. Bump whenever any file under
  ``src/pmf_skill/data/templates/`` materially changes. Generated packages
  record this in their manifest; a mismatch on regenerate triggers a full
  re-render with a one-line note.
- ``CONFIG_SCHEMA_VERSION`` follows ``MAJOR.MINOR``. Bump MAJOR on a
  breaking change to ``data/schemas/config.schema.json``; bump MINOR on
  additive changes. ``pmf-skill`` refuses configs whose
  ``schema_version`` does not match the installed MAJOR.
- ``MANIFEST_VERSION`` follows ``MAJOR.MINOR``. Bump MAJOR on a breaking
  change to ``.pmf-skill/manifest.json`` (e.g., removed/renamed field).
"""

from __future__ import annotations

TOOLKIT_VERSION: str = "0.2.0"
METHODOLOGY_VERSION: str = "0.2.0"
CONFIG_SCHEMA_VERSION: str = "1.1"
MANIFEST_VERSION: str = "1.0"

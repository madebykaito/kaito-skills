"""File ownership helpers and the package manifest model.

Two layers of ownership tracking work together:

1. The on-disk manifest at ``<package_dir>/.pmf-skill/manifest.json``
   is the authoritative ownership record (per FR-008 and the
   skill-package-layout contract).
2. Per-file ``pmf-skill:generated`` markers are a secondary safeguard
   that lets the toolkit recover if the manifest is missing or makes
   ownership obvious to a human reader.

If the manifest claims a file the per-file marker says is foreign (or
vice versa), the manifest wins.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .version import MANIFEST_VERSION, TOOLKIT_VERSION

FileKind = Literal["skill-md", "reference", "schema", "sample", "agents-md", "readme", "manifest"]


# ---------------------------------------------------------------------------
# Hashing / normalization
# ---------------------------------------------------------------------------


def normalize_content(text: str) -> str:
    """Apply the four normalization rules from the skill-package-layout contract.

    1. Strip trailing horizontal whitespace from every line.
    2. Convert any CRLF or CR line endings to LF.
    3. Strip trailing empty lines.
    4. Append exactly one trailing LF.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip(" \t") for line in text.split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines) + "\n"


def compute_content_hash(text: str) -> str:
    """Return the SHA-256 hex digest of the normalized content."""
    return hashlib.sha256(normalize_content(text).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Ownership markers
# ---------------------------------------------------------------------------


_OWNERSHIP_TOKEN = "pmf-skill:generated"


def marker_for_kind(kind: FileKind, version: str = TOOLKIT_VERSION) -> str:
    """Return the ownership marker string for the given file kind.

    For Markdown, the marker is an HTML comment intended for the file's
    head. For JSON Schema, the marker is a top-level ``$comment``
    string. For sample JSON files, the marker is a top-level ``_meta``
    object. The manifest file does not carry a marker because it IS the
    marker.
    """
    if kind in ("skill-md", "reference", "agents-md", "readme"):
        return f"<!-- {_OWNERSHIP_TOKEN} v={version} -->"
    if kind == "schema":
        return f"{_OWNERSHIP_TOKEN} v={version}"  # placed in $comment
    if kind == "sample":
        return _OWNERSHIP_TOKEN  # encoded into _meta block
    if kind == "manifest":
        return ""  # manifest is its own marker
    raise ValueError(f"unknown FileKind: {kind!r}")


def file_carries_marker(content: str) -> bool:
    """Return True if ``content`` contains the ownership token in its first three non-empty lines."""
    seen = 0
    for line in content.splitlines():
        if not line.strip():
            continue
        seen += 1
        if _OWNERSHIP_TOKEN in line:
            return True
        if seen >= 3:
            break
    return False


# ---------------------------------------------------------------------------
# Manifest model
# ---------------------------------------------------------------------------


class ManifestEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str
    content_hash: str
    kind: FileKind


class SkillPackageManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    manifest_version: str = MANIFEST_VERSION
    toolkit_version: str
    methodology_version: str
    config_hash: str
    generated_at: str = Field(default_factory=lambda: _dt.datetime.now(_dt.UTC).isoformat())
    files: list[ManifestEntry] = Field(default_factory=list)

    def hashes_by_path(self) -> dict[str, str]:
        return {entry.path: entry.content_hash for entry in self.files}

    def owned_paths(self) -> set[str]:
        return {entry.path for entry in self.files}


class ManifestError(Exception):
    """Raised when an on-disk manifest cannot be read or is corrupt."""


def manifest_path(package_dir: Path) -> Path:
    return package_dir / ".pmf-skill" / "manifest.json"


def read_manifest(package_dir: Path) -> SkillPackageManifest | None:
    """Return the on-disk manifest, or None if missing.

    Raises:
        ManifestError: If the manifest file exists but is unreadable JSON
            or carries an unknown ``manifest_version``.
    """
    path = manifest_path(package_dir)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(
            f"{path}: cannot read manifest file: {exc}. "
            "Delete the .pmf-skill/ directory to regenerate from scratch, "
            "or restore the file from version control."
        ) from exc
    try:
        manifest = SkillPackageManifest.model_validate(data)
    except Exception as exc:
        raise ManifestError(
            f"{path}: manifest file failed validation: {exc}. "
            "Delete the .pmf-skill/ directory to regenerate from scratch."
        ) from exc

    if manifest.manifest_version != MANIFEST_VERSION:
        raise ManifestError(
            f"{path}: manifest_version {manifest.manifest_version!r} is not supported "
            f"by this toolkit (expects {MANIFEST_VERSION!r}). "
            "Upgrade the toolkit, or delete the .pmf-skill/ directory to regenerate "
            "with the installed version."
        )
    return manifest


def write_manifest(package_dir: Path, manifest: SkillPackageManifest) -> None:
    """Atomically write the manifest to disk."""
    target = manifest_path(package_dir)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = manifest.model_dump_json(indent=2) + "\n"
    # Atomic write: temp file + rename.
    fd, tmp_path = tempfile.mkstemp(dir=target.parent, prefix=".manifest-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp_path, target)
    except Exception:
        # Best-effort cleanup of the temp file on failure.
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise

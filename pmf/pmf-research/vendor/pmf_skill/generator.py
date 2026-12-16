"""Render a Skill Package from a configuration document.

The generator is a pure function of (config, methodology version) → file
contents. Idempotency is enforced by hashing each rendered file and
comparing to the on-disk manifest. Files outside the manifest are NEVER
touched.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Literal

import jinja2

from .config import PMFConfiguration
from .ownership import (
    FileKind,
    ManifestEntry,
    ManifestError,
    SkillPackageManifest,
    compute_content_hash,
    file_carries_marker,
    normalize_content,
    read_manifest,
    write_manifest,
)
from .presets import ResolvedCollector, resolve_collectors
from .version import METHODOLOGY_VERSION, TOOLKIT_VERSION

Operation = Literal["create", "update", "skip-unchanged", "refuse-foreign", "restore-deleted"]


@dataclass(frozen=True)
class ChangeRecord:
    path: str
    operation: Operation


@dataclass
class GenerateResult:
    output_root: Path
    package_dir: Path
    changes: list[ChangeRecord] = field(default_factory=list)

    @property
    def summary(self) -> dict[str, int]:
        counts = {"created": 0, "updated": 0, "unchanged": 0, "refused": 0, "restored": 0}
        for change in self.changes:
            if change.operation == "create":
                counts["created"] += 1
            elif change.operation == "update":
                counts["updated"] += 1
            elif change.operation == "skip-unchanged":
                counts["unchanged"] += 1
            elif change.operation == "refuse-foreign":
                counts["refused"] += 1
            elif change.operation == "restore-deleted":
                counts["restored"] += 1
        return counts

    def to_json_dict(self) -> dict[str, object]:
        return {
            "output_root": str(self.output_root),
            "package_dir": str(self.package_dir),
            "summary": self.summary,
            "changes": [{"path": c.path, "operation": c.operation} for c in self.changes],
        }


class GenerateError(Exception):
    def __init__(self, message: str, kind: str = "generic") -> None:
        super().__init__(message)
        self.kind = kind


# ---------------------------------------------------------------------------
# Jinja environment
# ---------------------------------------------------------------------------


def _build_environment() -> jinja2.Environment:
    loader = jinja2.FileSystemLoader([])
    env = jinja2.Environment(
        loader=loader,
        autoescape=False,
        keep_trailing_newline=True,
        trim_blocks=False,
        lstrip_blocks=False,
        undefined=jinja2.StrictUndefined,
    )
    return env


def _render_resource(env: jinja2.Environment, resource_path: str, ctx: dict[str, object]) -> str:
    """Render a Jinja template from package data."""
    text = (resources.files("pmf_skill.data") / resource_path).read_text()
    return env.from_string(text).render(**ctx)


def _render_user_template(env: jinja2.Environment, path: Path, ctx: dict[str, object]) -> str:
    text = path.read_text(encoding="utf-8")
    return env.from_string(text).render(**ctx)


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


_SUPPORT_REFERENCES = (
    "product-context",
    "evidence-schema",
    "source-registry",
    "scheduler-prompts",
)


def _config_hash(config: PMFConfiguration) -> str:
    payload = config.model_dump_json()
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _primary_segment(config: PMFConfiguration):
    return next(s for s in config.segments if s.is_primary)


def _active_phase(config: PMFConfiguration):
    """The phase marked status='active', or None when no phases are configured."""
    return next((p.model_dump() for p in config.phases if p.status == "active"), None)


def _build_render_context(
    config: PMFConfiguration, collectors: list[ResolvedCollector]
) -> dict[str, object]:
    return {
        "toolkit_version": TOOLKIT_VERSION,
        "methodology_version": METHODOLOGY_VERSION,
        "skill_dir_name": f"pmf-{config.product.short_id}",
        "product": config.product.model_dump(),
        "primary_segment": _primary_segment(config).model_dump(),
        "segments": [s.model_dump() for s in config.segments],
        "phases": [p.model_dump() for p in config.phases],
        "active_phase": _active_phase(config),
        "competitors": [c.model_dump() for c in config.competitors],
        "regions": list(config.regions),
        "source_seeds": [s.model_dump() for s in config.source_seeds],
        "metadata": config.metadata.model_dump(),
        "collectors": collectors,
    }


def _render_all(
    config: PMFConfiguration, collectors: list[ResolvedCollector]
) -> dict[Path, tuple[str, FileKind]]:
    """Return a mapping from package-relative paths to (content, kind)."""
    env = _build_environment()
    ctx = _build_render_context(config, collectors)
    rendered: dict[Path, tuple[str, FileKind]] = {}

    # Top-level files.
    rendered[Path("SKILL.md")] = (_render_resource(env, "templates/SKILL.md.j2", ctx), "skill-md")
    rendered[Path("AGENTS.md")] = (
        _render_resource(env, "templates/AGENTS.md.j2", ctx),
        "agents-md",
    )
    rendered[Path("README.md")] = (_render_resource(env, "templates/README.md.j2", ctx), "readme")

    # Support references.
    for name in _SUPPORT_REFERENCES:
        rendered[Path("references") / f"{name}.md"] = (
            _render_resource(env, f"templates/references/{name}.md.j2", ctx),
            "reference",
        )

    # Per-collector files.
    for collector in collectors:
        if collector.is_builtin:
            ref_text = _render_resource(
                env, f"templates/references/{collector.reference_template}", ctx
            )
            schema_text = (
                resources.files("pmf_skill.data.schemas")
                .joinpath(collector.schema_resource)
                .read_text()
            )
            sample_text = _render_resource(env, f"samples/{collector.sample_template}", ctx)
        else:
            ref_text = _render_user_template(env, collector.user_defined_reference_path, ctx)  # type: ignore[arg-type]
            schema_text = collector.user_defined_schema_path.read_text(encoding="utf-8")  # type: ignore[union-attr]
            sample_text = _MINIMAL_USER_SAMPLE_TEMPLATE.format(
                effective_id=collector.effective_id, toolkit_version=TOOLKIT_VERSION
            )

        rendered[Path("references") / f"{collector.effective_id}.md"] = (ref_text, "reference")
        rendered[Path("schemas") / f"{collector.effective_id}.schema.json"] = (
            schema_text,
            "schema",
        )
        rendered[Path("samples") / f"{collector.effective_id}.sample.json"] = (
            sample_text,
            "sample",
        )

    # Always-present skeletons.
    rendered[Path("schemas") / "normalized-finding.schema.json"] = (
        (resources.files("pmf_skill.data.schemas") / "normalized-finding.schema.json").read_text(),
        "schema",
    )
    rendered[Path("schemas") / "source-registry-entry.schema.json"] = (
        (
            resources.files("pmf_skill.data.schemas") / "source-registry-entry.schema.json"
        ).read_text(),
        "schema",
    )
    rendered[Path("schemas") / "scheduler-task-brief.schema.json"] = (
        (
            resources.files("pmf_skill.data.schemas") / "scheduler-task-brief.schema.json"
        ).read_text(),
        "schema",
    )
    rendered[Path("samples") / "source-registry.seed.json"] = (
        _render_resource(env, "samples/source-registry.seed.j2", ctx),
        "sample",
    )

    return rendered


_MINIMAL_USER_SAMPLE_TEMPLATE = (
    '{{\n  "_meta": {{"generator": "pmf-skill", "version": "{toolkit_version}", "do_not_edit": true}},\n'
    '  "schema_version": "1.0",\n'
    '  "task": "{effective_id}",\n'
    '  "note": "Replace this placeholder with real output from your user-defined collector. The toolkit does not ship a generic sample for custom-* collectors."\n}}\n'
)


# ---------------------------------------------------------------------------
# Top-level orchestrator
# ---------------------------------------------------------------------------


def run_generate(
    *,
    config: PMFConfiguration,
    output_root: Path,
    project_root: Path,
    dry_run: bool = False,
    force: bool = False,
) -> GenerateResult:
    """Render the skill package and apply the change set.

    Args:
        config: Validated configuration document.
        output_root: Directory under which ``pmf-{short_id}/`` will be written.
        project_root: Directory containing ``pmf-skill.yaml`` (used to resolve
            user-defined collector paths).
        dry_run: When True, compute changes but write nothing.
        force: When True, overwrite toolkit-owned files even if the on-disk
            manifest is missing or version-mismatched. Never touches files
            outside the would-be-generated set.
    """
    package_dir = output_root / f"pmf-{config.product.short_id}"
    result = GenerateResult(output_root=output_root, package_dir=package_dir)

    collectors = resolve_collectors(config, project_root)
    rendered = _render_all(config, collectors)

    # Read existing manifest (may be missing on first run).
    try:
        existing_manifest = read_manifest(package_dir)
    except ManifestError:
        if not force:
            raise
        existing_manifest = None

    # Detect methodology version mismatch (informational; treat as full re-render).
    if existing_manifest and existing_manifest.methodology_version != METHODOLOGY_VERSION:
        # No exception — full re-render proceeds normally.
        # The CLI prints a note based on this fact (handled by caller).
        pass

    existing_hashes = existing_manifest.hashes_by_path() if existing_manifest else {}

    # Determine each file's operation.
    manifest_entries: list[ManifestEntry] = []
    for rel_path, (content, kind) in sorted(rendered.items()):
        normalized = normalize_content(content)
        content_hash = compute_content_hash(content)
        on_disk = package_dir / rel_path
        on_disk_exists = on_disk.exists()
        is_in_manifest = rel_path.as_posix() in existing_hashes

        if on_disk_exists and not is_in_manifest and existing_manifest is not None:
            # File exists but the manifest never claimed it → foreign.
            existing_text = _safe_read_text(on_disk)
            if existing_text is None or not file_carries_marker(existing_text):
                result.changes.append(ChangeRecord(rel_path.as_posix(), "refuse-foreign"))
                continue
            # Marker present → behave as if it's toolkit-owned (manifest will reclaim it).
        if not on_disk_exists and is_in_manifest:
            # File deleted between runs but manifest claims it → restore.
            operation: Operation = "restore-deleted"
        elif not on_disk_exists:
            operation = "create"
        else:
            existing_hash = existing_hashes.get(rel_path.as_posix())
            disk_hash = compute_content_hash(_safe_read_text(on_disk) or "")
            if disk_hash == content_hash:
                operation = "skip-unchanged"
            else:
                operation = "update"

        result.changes.append(ChangeRecord(rel_path.as_posix(), operation))
        manifest_entries.append(
            ManifestEntry(path=rel_path.as_posix(), content_hash=content_hash, kind=kind)
        )

        if not dry_run and operation in ("create", "update", "restore-deleted"):
            on_disk.parent.mkdir(parents=True, exist_ok=True)
            on_disk.write_text(normalized, encoding="utf-8")

    # If anything was refused, raise after recording the change set.
    refused = [c.path for c in result.changes if c.operation == "refuse-foreign"]
    if refused:
        raise GenerateError(
            f"refusing to overwrite foreign file(s): {refused}. "
            "Either delete the offending file(s), move them outside the package "
            "directory, or pass --force (which only overrides the manifest "
            "version-mismatch safeguard, not the unowned-file safeguard).",
            kind="foreign-file",
        )

    # Write or update the manifest unless nothing changed.
    import datetime as _dt

    if existing_manifest and result.summary["created"] + result.summary["updated"] == 0:
        generated_at = existing_manifest.generated_at
    else:
        generated_at = _dt.datetime.now(_dt.UTC).isoformat()
    new_manifest = SkillPackageManifest(
        toolkit_version=TOOLKIT_VERSION,
        methodology_version=METHODOLOGY_VERSION,
        config_hash=_config_hash(config),
        files=manifest_entries,
        generated_at=generated_at,
    )

    if not dry_run:
        # Only rewrite the manifest if any tracked file changed.
        any_changes = (
            result.summary["created"] + result.summary["updated"] + result.summary["restored"]
        )
        if any_changes or existing_manifest is None:
            package_dir.mkdir(parents=True, exist_ok=True)
            write_manifest(package_dir, new_manifest)

    return result


def _safe_read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None

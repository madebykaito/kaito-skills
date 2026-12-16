"""Built-in collector preset registry.

Each :class:`CollectorPreset` bundles the reference template path, the
JSON Schema path, and the sample template path. The generator resolves
every enabled collector to either a preset (for built-in IDs) or a
:class:`ResolvedCollector` carrying user-supplied paths.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .config import BUILTIN_PRESET_IDS, PMFConfiguration

TaskKind = Literal["pmf_market_collector", "capability_intelligence"]


@dataclass(frozen=True)
class CollectorPreset:
    """Static description of a built-in collector."""

    id: str
    task_kind: TaskKind
    reference_template: str  # package resource path under data/templates/references
    schema_resource: str  # package resource path under data/schemas
    sample_template: str  # package resource path under data/samples


BUILTIN_PRESETS: dict[str, CollectorPreset] = {
    "communities": CollectorPreset(
        id="communities",
        task_kind="pmf_market_collector",
        reference_template="communities.md.j2",
        schema_resource="communities.schema.json",
        sample_template="communities.sample.j2",
    ),
    "competitors": CollectorPreset(
        id="competitors",
        task_kind="pmf_market_collector",
        reference_template="competitors.md.j2",
        schema_resource="competitors.schema.json",
        sample_template="competitors.sample.j2",
    ),
    "market-behavior": CollectorPreset(
        id="market-behavior",
        task_kind="pmf_market_collector",
        reference_template="market-behavior.md.j2",
        schema_resource="market-behavior.schema.json",
        sample_template="market-behavior.sample.j2",
    ),
    "search-trends": CollectorPreset(
        id="search-trends",
        task_kind="pmf_market_collector",
        reference_template="search-trends.md.j2",
        schema_resource="search-trends.schema.json",
        sample_template="search-trends.sample.j2",
    ),
}


@dataclass(frozen=True)
class ResolvedCollector:
    """One enabled collector, after preset resolution."""

    effective_id: str
    task_kind: TaskKind
    reference_template: str
    schema_resource: str
    sample_template: str
    is_builtin: bool
    user_defined_reference_path: Path | None = None
    user_defined_schema_path: Path | None = None


class CollectorResolutionError(Exception):
    """Raised when a configured collector cannot be resolved.

    The exception message names the offending collector ID AND states the
    action the user can take (per FR-020).
    """


def resolve_collectors(
    config: PMFConfiguration, project_root: Path
) -> list[ResolvedCollector]:
    """Return the resolved list of enabled collectors for a configuration.

    Raises:
        CollectorResolutionError: When a collector references an unknown
            built-in preset, or a ``user_defined`` block's paths cannot be
            resolved safely inside the project root.
    """
    resolved: list[ResolvedCollector] = []

    for entry in config.collectors:
        if not entry.enabled:
            continue
        effective_id = entry.effective_id

        if entry.id in BUILTIN_PRESETS:
            preset = BUILTIN_PRESETS[entry.id]
            resolved.append(
                ResolvedCollector(
                    effective_id=effective_id,
                    task_kind=preset.task_kind,
                    reference_template=preset.reference_template,
                    schema_resource=preset.schema_resource,
                    sample_template=preset.sample_template,
                    is_builtin=True,
                )
            )
            continue

        if entry.id.startswith("custom-"):
            if entry.user_defined is None:  # belt-and-braces; model already enforces this
                raise CollectorResolutionError(
                    f"collector {entry.id!r}: custom-* IDs require a `user_defined` block. "
                    "Add `user_defined.reference_path`, `user_defined.schema_path`, and "
                    "`user_defined.task_kind` to the collector entry."
                )
            ref_path = _safe_resolve(project_root, entry.user_defined.reference_path, "reference_path")
            schema_path = _safe_resolve(project_root, entry.user_defined.schema_path, "schema_path")
            resolved.append(
                ResolvedCollector(
                    effective_id=effective_id,
                    task_kind=entry.user_defined.task_kind,  # type: ignore[arg-type]
                    reference_template=str(ref_path),
                    schema_resource=str(schema_path),
                    sample_template="",  # user-defined collectors do not ship a sample template
                    is_builtin=False,
                    user_defined_reference_path=ref_path,
                    user_defined_schema_path=schema_path,
                )
            )
            continue

        valid_ids = sorted(BUILTIN_PRESET_IDS) + ["custom-*"]
        raise CollectorResolutionError(
            f"collector {entry.id!r} is not a known preset. "
            f"Valid IDs: {valid_ids}. "
            "Either rename the collector to a built-in preset or change the ID to start "
            "with `custom-` and supply a `user_defined` block."
        )

    return resolved


def _safe_resolve(project_root: Path, candidate: str, field: str) -> Path:
    """Resolve ``candidate`` against ``project_root``, refusing escape."""
    project_root = project_root.resolve()
    target = (project_root / candidate).resolve()
    try:
        target.relative_to(project_root)
    except ValueError as exc:
        raise CollectorResolutionError(
            f"user-defined collector field {field}={candidate!r} resolves outside the "
            f"project root {project_root}. Move the file under the project root or fix "
            "the path."
        ) from exc
    if not target.exists():
        raise CollectorResolutionError(
            f"user-defined collector field {field}={candidate!r} does not exist on disk "
            f"(resolved to {target}). Create the file or fix the path."
        )
    return target

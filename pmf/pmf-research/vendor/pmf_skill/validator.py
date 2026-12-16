"""Validator for a generated Skill Package.

Run with ``pmf-skill validate`` (CLI) or :func:`run_validate` (Python).
Reports pass/fail per check; exits non-zero if any check fails (exit
code 7 per ``contracts/cli-commands.md``).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import jsonschema

from .ownership import (
    ManifestError,
    compute_content_hash,
    manifest_path,
    read_manifest,
)
from .version import MANIFEST_VERSION, TOOLKIT_VERSION

SKILL_MD_LINE_BUDGET = 50
SKILL_MD_WORD_BUDGET = 4500


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str


@dataclass
class ValidateResult:
    package_dir: Path
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(check.ok for check in self.checks)

    def to_json_dict(self) -> dict[str, object]:
        return {
            "package_dir": str(self.package_dir),
            "ok": self.ok,
            "checks": [
                {"name": c.name, "ok": c.ok, "detail": c.detail} for c in self.checks
            ],
        }


class ValidationFailure(Exception):
    """Raised when the validator cannot run (not when a check fails)."""


def run_validate(*, package_dir: Path, strict: bool = False) -> ValidateResult:
    """Run the validator and return a :class:`ValidateResult`.

    Args:
        package_dir: The ``pmf-{short_id}/`` directory to validate.
        strict: When True, warnings are promoted to errors.
    """
    if not package_dir.exists():
        raise ValidationFailure(
            f"{package_dir}: package directory not found. "
            "Run `pmf-skill generate` to produce it."
        )

    result = ValidateResult(package_dir=package_dir)

    try:
        manifest = read_manifest(package_dir)
    except ManifestError as exc:
        raise ValidationFailure(str(exc)) from exc
    if manifest is None:
        raise ValidationFailure(
            f"{manifest_path(package_dir)}: manifest missing. "
            "Run `pmf-skill generate` to produce it."
        )

    # Manifest version compatibility.
    if manifest.manifest_version == MANIFEST_VERSION:
        result.checks.append(CheckResult("manifest_version", True, f"matches {MANIFEST_VERSION}"))
    else:
        result.checks.append(
            CheckResult(
                "manifest_version",
                False,
                f"manifest says {manifest.manifest_version!r}, toolkit expects {MANIFEST_VERSION!r}",
            )
        )

    # Toolkit version compatibility (warning in non-strict mode).
    if manifest.toolkit_version == TOOLKIT_VERSION:
        result.checks.append(CheckResult("toolkit_version", True, f"matches {TOOLKIT_VERSION}"))
    else:
        msg = (
            f"manifest says {manifest.toolkit_version!r}, installed {TOOLKIT_VERSION!r}"
        )
        if strict:
            result.checks.append(CheckResult("toolkit_version", False, msg))
        else:
            result.checks.append(CheckResult("toolkit_version", True, f"WARN: {msg}"))

    # Every manifest entry exists and content-hashes match.
    seen_paths: set[str] = set()
    for entry in manifest.files:
        if entry.path in seen_paths:
            result.checks.append(
                CheckResult(f"manifest_unique:{entry.path}", False, "path appears twice")
            )
            continue
        seen_paths.add(entry.path)
        on_disk = package_dir / entry.path
        if not on_disk.exists():
            result.checks.append(
                CheckResult(f"file_present:{entry.path}", False, "missing on disk")
            )
            continue
        result.checks.append(
            CheckResult(f"file_present:{entry.path}", True, "on disk")
        )
        actual_hash = compute_content_hash(on_disk.read_text(encoding="utf-8"))
        if actual_hash == entry.content_hash:
            result.checks.append(
                CheckResult(f"hash_match:{entry.path}", True, "content hash matches manifest")
            )
        else:
            result.checks.append(
                CheckResult(
                    f"hash_match:{entry.path}",
                    False,
                    "content hash mismatch — file was edited after generate",
                )
            )

    # SKILL.md size budget.
    skill_md = package_dir / "SKILL.md"
    if skill_md.exists():
        text = skill_md.read_text(encoding="utf-8")
        non_empty = sum(1 for line in text.splitlines() if line.strip())
        words = sum(len(line.split()) for line in text.splitlines())
        line_ok = non_empty <= SKILL_MD_LINE_BUDGET
        word_ok = words <= SKILL_MD_WORD_BUDGET
        result.checks.append(
            CheckResult(
                "skill_md_lines",
                line_ok,
                f"{non_empty} non-empty lines (budget {SKILL_MD_LINE_BUDGET})",
            )
        )
        result.checks.append(
            CheckResult(
                "skill_md_words",
                word_ok,
                f"{words} words (budget {SKILL_MD_WORD_BUDGET})",
            )
        )

    # Every collector listed in SKILL.md has reference and schema.
    if skill_md.exists():
        skill_text = skill_md.read_text(encoding="utf-8")
        collector_ids = _extract_skill_md_collectors(skill_text)
        for cid in collector_ids:
            ref = package_dir / "references" / f"{cid}.md"
            schema = package_dir / "schemas" / f"{cid}.schema.json"
            ref_ok = ref.exists()
            schema_ok = schema.exists()
            result.checks.append(
                CheckResult(
                    f"collector_files:{cid}",
                    ref_ok and schema_ok,
                    f"reference={'OK' if ref_ok else 'MISSING'}, schema={'OK' if schema_ok else 'MISSING'}",
                )
            )

    # Every shipped schema parses as Draft 2020-12.
    schemas_dir = package_dir / "schemas"
    if schemas_dir.exists():
        for schema_path in sorted(schemas_dir.glob("*.schema.json")):
            try:
                schema = json.loads(schema_path.read_text(encoding="utf-8"))
                jsonschema.Draft202012Validator.check_schema(schema)
                result.checks.append(
                    CheckResult(
                        f"schema_parses:{schema_path.name}",
                        True,
                        "valid Draft 2020-12",
                    )
                )
            except (json.JSONDecodeError, jsonschema.exceptions.SchemaError) as exc:
                result.checks.append(
                    CheckResult(
                        f"schema_parses:{schema_path.name}",
                        False,
                        str(exc),
                    )
                )

    # Every shipped sample validates against its schema.
    samples_dir = package_dir / "samples"
    if samples_dir.exists() and schemas_dir.exists():
        for sample_path in sorted(samples_dir.glob("*.sample.json")):
            collector_id = sample_path.stem.removesuffix(".sample")
            schema_path = schemas_dir / f"{collector_id}.schema.json"
            if not schema_path.exists():
                result.checks.append(
                    CheckResult(
                        f"sample_schema:{sample_path.name}",
                        False,
                        f"no schema at {schema_path}",
                    )
                )
                continue
            try:
                schema = json.loads(schema_path.read_text(encoding="utf-8"))
                sample = json.loads(sample_path.read_text(encoding="utf-8"))
                jsonschema.Draft202012Validator(schema).validate(sample)
                result.checks.append(
                    CheckResult(
                        f"sample_validates:{sample_path.name}",
                        True,
                        "sample validates against schema",
                    )
                )
            except jsonschema.ValidationError as exc:
                result.checks.append(
                    CheckResult(
                        f"sample_validates:{sample_path.name}",
                        False,
                        f"{exc.message} at {list(exc.absolute_path)}",
                    )
                )
            except json.JSONDecodeError as exc:
                result.checks.append(
                    CheckResult(
                        f"sample_validates:{sample_path.name}",
                        False,
                        f"sample is not valid JSON: {exc}",
                    )
                )

        # The source-registry seed (array of entries).
        seed = samples_dir / "source-registry.seed.json"
        seed_schema = schemas_dir / "source-registry-entry.schema.json"
        if seed.exists() and seed_schema.exists():
            try:
                entries = json.loads(seed.read_text(encoding="utf-8"))
                schema = json.loads(seed_schema.read_text(encoding="utf-8"))
                validator = jsonschema.Draft202012Validator(schema)
                for i, entry in enumerate(entries):
                    validator.validate(entry)
                result.checks.append(
                    CheckResult(
                        "source_registry_seed",
                        True,
                        f"{len(entries)} entries validate",
                    )
                )
            except (json.JSONDecodeError, jsonschema.ValidationError) as exc:
                result.checks.append(
                    CheckResult(
                        "source_registry_seed",
                        False,
                        str(exc),
                    )
                )

    return result


def _extract_skill_md_collectors(text: str) -> list[str]:
    """Pull collector IDs from the SKILL.md routing table.

    Looks for the pattern `| ``<id>`` |` in the table rows.
    """
    import re

    ids: list[str] = []
    for line in text.splitlines():
        m = re.match(r"^\|\s*`([a-z][a-z0-9-]+)`\s*\|", line)
        if m:
            ids.append(m.group(1))
    return ids

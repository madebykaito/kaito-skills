"""Configuration model for the PMF Skill Toolkit.

This module owns:

1. The Pydantic v2 model graph for the PMF Configuration Document.
2. The :func:`load_and_validate_config` entry point used by the CLI and
   the generator. It does YAML parsing, JSON Schema validation, and
   model binding in that order so that validation errors surface from
   the layer most useful to the user.

The shape is duplicated in two places intentionally: the JSON Schema at
``src/pmf_skill/data/schemas/config.schema.json`` (consumed by editors
and external validators) and these Pydantic models (consumed by the
toolkit at runtime). Drift between them is caught by
``tests/test_config.py``.
"""

from __future__ import annotations

import json
import re
from importlib import resources
from pathlib import Path
from typing import Annotated, Any, ClassVar, Literal

import jsonschema
import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)

from .version import CONFIG_SCHEMA_VERSION

KEBAB_ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,31}$")
SEED_ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,63}$")
BCP47_PATTERN = re.compile(r"^[a-zA-Z]{2,3}(-[a-zA-Z]{2,4})?(-[a-zA-Z]{2,8})?$")
REGION_PATTERN = re.compile(r"^(GLOBAL|[A-Z]{2})$")
COLLECTOR_ID_PATTERN = re.compile(
    r"^(communities|competitors|market-behavior|search-trends|custom-[a-z0-9-]+)$"
)
TASK_KIND_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,31}$")

BUILTIN_PRESET_IDS = frozenset({"communities", "competitors", "market-behavior", "search-trends"})


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)


# ---------------------------------------------------------------------------
# Leaf models
# ---------------------------------------------------------------------------


class Segment(_Base):
    id: Annotated[str, Field(pattern=KEBAB_ID_PATTERN.pattern)]
    display_name: Annotated[str, Field(min_length=1)]
    is_primary: bool
    phase: Annotated[str, Field(pattern=KEBAB_ID_PATTERN.pattern)] | None = None
    description: Annotated[str, Field(min_length=1, max_length=500)]
    locales: list[str] = Field(default_factory=lambda: ["en"])

    @field_validator("locales")
    @classmethod
    def _validate_locales(cls, value: list[str]) -> list[str]:
        for locale in value:
            if not BCP47_PATTERN.match(locale):
                raise ValueError(f"locale {locale!r} is not a valid BCP-47 tag")
        return value


class Phase(_Base):
    """One stage in a product's rollout sequence (e.g. private -> share -> discover).

    Phases are optional. When present, segments may bind to a phase via
    ``Segment.phase`` and exactly one phase carries ``status: "active"`` — the
    current validation focus. A product with no staged rollout simply omits
    ``phases``; the generated skill then falls back to the flat primary-wedge
    model and renders byte-identically to the pre-phase methodology.
    """

    id: Annotated[str, Field(pattern=KEBAB_ID_PATTERN.pattern)]
    display_name: Annotated[str, Field(min_length=1)]
    status: Literal["active", "next", "later"]
    description: Annotated[str, Field(min_length=1, max_length=500)] | None = None


class Competitor(_Base):
    id: Annotated[str, Field(pattern=KEBAB_ID_PATTERN.pattern)]
    display_name: Annotated[str, Field(min_length=1)]
    url: HttpUrl | None = None
    notes: Annotated[str, Field(min_length=1, max_length=500)] | None = None


class SourceSeed(_Base):
    id: Annotated[str, Field(pattern=SEED_ID_PATTERN.pattern)]
    source_type: str
    url_or_locator: Annotated[str, Field(min_length=1)]
    notes: Annotated[str, Field(max_length=500)] | None = None

    _ALLOWED_TYPES: ClassVar[frozenset[str]] = frozenset(
        {
            "community",
            "blog",
            "newsletter",
            "news_outlet",
            "social_account",
            "search_query_cluster",
            "product_page",
            "review_page",
            "organization",
            "public_person",
            "user_provided_lead",
        }
    )

    @field_validator("source_type")
    @classmethod
    def _validate_source_type(cls, value: str) -> str:
        if value not in cls._ALLOWED_TYPES:
            raise ValueError(f"source_type {value!r} is not one of {sorted(cls._ALLOWED_TYPES)}")
        return value


class UserDefinedCollector(_Base):
    reference_path: str
    schema_path: str
    task_kind: Annotated[str, Field(pattern=TASK_KIND_PATTERN.pattern)]

    @field_validator("reference_path", "schema_path")
    @classmethod
    def _no_parent_traversal(cls, value: str) -> str:
        if ".." in Path(value).parts or Path(value).is_absolute():
            raise ValueError(
                f"path {value!r} must be project-relative and must not contain '..' segments"
            )
        return value


class CollectorEntry(_Base):
    id: Annotated[str, Field(pattern=COLLECTOR_ID_PATTERN.pattern)]
    enabled: bool = True
    rename_to: Annotated[str, Field(pattern=KEBAB_ID_PATTERN.pattern)] | None = None
    user_defined: UserDefinedCollector | None = None

    @model_validator(mode="after")
    def _custom_requires_user_defined(self) -> CollectorEntry:
        if self.id.startswith("custom-") and self.user_defined is None:
            raise ValueError(f"collector {self.id!r}: custom-* IDs require a `user_defined` block")
        return self

    @model_validator(mode="after")
    def _rename_collision(self) -> CollectorEntry:
        if (
            self.rename_to is not None
            and self.rename_to in BUILTIN_PRESET_IDS
            and self.rename_to != self.id
        ):
            raise ValueError(
                f"collector {self.id!r}: rename_to={self.rename_to!r} collides with a "
                f"built-in preset ID. Reserved IDs: {sorted(BUILTIN_PRESET_IDS)}"
            )
        return self

    @property
    def effective_id(self) -> str:
        return self.rename_to or self.id


class Product(_Base):
    display_name: Annotated[str, Field(min_length=1, max_length=80)]
    short_id: Annotated[str, Field(pattern=KEBAB_ID_PATTERN.pattern)]
    value_prop: Annotated[str, Field(min_length=1, max_length=280)]
    is_ai_product: bool = False
    category: Annotated[str, Field(min_length=1, max_length=120)] | None = None
    context_doc: Annotated[str, Field(min_length=1, max_length=256)] | None = None


class Metadata(_Base):
    author_name: str | None = None
    author_email: EmailStr | None = None
    license: str = "MIT"


# ---------------------------------------------------------------------------
# Root model
# ---------------------------------------------------------------------------


class PMFConfiguration(_Base):
    schema_version: Annotated[str, Field(pattern=r"^[0-9]+\.[0-9]+$")]
    product: Product
    segments: list[Segment] = Field(min_length=1, max_length=8)
    phases: list[Phase] = Field(default_factory=list, max_length=6)
    competitors: list[Competitor] = Field(default_factory=list, max_length=12)
    regions: list[str] = Field(default_factory=lambda: ["GLOBAL"])
    source_seeds: list[SourceSeed] = Field(default_factory=list, max_length=50)
    collectors: list[CollectorEntry] = Field(min_length=1)
    metadata: Metadata = Field(default_factory=Metadata)

    @field_validator("regions")
    @classmethod
    def _validate_regions(cls, value: list[str]) -> list[str]:
        for region in value:
            if not REGION_PATTERN.match(region):
                raise ValueError(f"region {region!r} must be 'GLOBAL' or an ISO-3166 alpha-2 code")
        return value

    @model_validator(mode="after")
    def _exactly_one_primary_segment(self) -> PMFConfiguration:
        primaries = [s.id for s in self.segments if s.is_primary]
        if len(primaries) != 1:
            raise ValueError(
                f"exactly one segment must have is_primary=true; found {len(primaries)} "
                f"({primaries})"
            )
        return self

    @model_validator(mode="after")
    def _validate_phases(self) -> PMFConfiguration:
        """Enforce phase invariants when (and only when) phases are configured.

        With no phases the methodology stays in flat primary-wedge mode, so a
        stray ``segment.phase`` is a config error. With phases: ids unique,
        exactly one ``active`` phase, every referenced phase exists, and the
        primary segment lives in the active phase.
        """
        if not self.phases:
            stray = [s.id for s in self.segments if s.phase is not None]
            if stray:
                raise ValueError(
                    f"segments {stray} set `phase` but no top-level `phases` are "
                    "configured; add a `phases:` list or drop the segment `phase` field"
                )
            return self

        phase_ids = [p.id for p in self.phases]
        if len(phase_ids) != len(set(phase_ids)):
            raise ValueError(f"phases[].id values must be unique; got {phase_ids}")

        active = [p.id for p in self.phases if p.status == "active"]
        if len(active) != 1:
            raise ValueError(
                f"exactly one phase must have status='active'; found {len(active)} ({active})"
            )

        known = set(phase_ids)
        for segment in self.segments:
            if segment.phase is not None and segment.phase not in known:
                raise ValueError(
                    f"segment {segment.id!r} references unknown phase {segment.phase!r}; "
                    f"known phases: {sorted(known)}"
                )

        primary = next((s for s in self.segments if s.is_primary), None)
        if primary is not None and primary.phase is not None and primary.phase != active[0]:
            raise ValueError(
                f"primary segment {primary.id!r} is bound to phase {primary.phase!r}, but "
                f"the active phase is {active[0]!r}; the primary wedge must live in the "
                "active phase"
            )
        return self

    @model_validator(mode="after")
    def _unique_ids(self) -> PMFConfiguration:
        for label, items in (
            ("segments", self.segments),
            ("competitors", self.competitors),
            ("source_seeds", self.source_seeds),
        ):
            ids = [item.id for item in items]
            if len(ids) != len(set(ids)):
                raise ValueError(f"{label}[].id values must be unique; got {ids}")
        effective_collector_ids = [c.effective_id for c in self.collectors]
        if len(effective_collector_ids) != len(set(effective_collector_ids)):
            raise ValueError(
                "collectors[] effective IDs (after rename_to) must be unique; "
                f"got {effective_collector_ids}"
            )
        return self

    @model_validator(mode="after")
    def _supported_schema_version(self) -> PMFConfiguration:
        # Compatibility is keyed on MAJOR (per version.py): a config pinned to an
        # older minor of the same major still validates, since minor bumps are
        # additive. Only a major mismatch is refused.
        config_major = self.schema_version.split(".", 1)[0]
        toolkit_major = CONFIG_SCHEMA_VERSION.split(".", 1)[0]
        if config_major != toolkit_major:
            raise ValueError(
                f"unsupported schema_version {self.schema_version!r}; this toolkit "
                f"supports {CONFIG_SCHEMA_VERSION!r} (major {toolkit_major}.x). Upgrade "
                "the toolkit or pin the config to a matching major version."
            )
        return self


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------


class ConfigError(Exception):
    """Raised when a configuration document is invalid.

    The exception message is the formatted, human-readable error string;
    one error per line, each prefixed with a JSON pointer path.
    """


def _load_json_schema() -> dict[str, Any]:
    schema_resource = resources.files("pmf_skill.data.schemas") / "config.schema.json"
    return json.loads(schema_resource.read_text())


def _format_json_pointer(path: tuple[Any, ...]) -> str:
    if not path:
        return ""
    return "/" + "/".join(str(p) for p in path)


def load_and_validate_config(path: Path) -> PMFConfiguration:
    """Load a YAML config from ``path`` and return a validated model.

    Raises:
        ConfigError: When the file is missing, unreadable YAML, fails JSON
            Schema validation, or fails Pydantic model validation. The message
            lists every failure with a JSON pointer prefix per FR-019.
    """
    if not path.exists():
        raise ConfigError(f"{path}: configuration file not found")

    try:
        raw_text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"{path}: cannot read configuration file: {exc}") from exc

    try:
        data = yaml.safe_load(raw_text)
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: invalid YAML: {exc}") from exc

    if not isinstance(data, dict):
        raise ConfigError(
            f"{path}: top-level YAML value must be a mapping (got {type(data).__name__})"
        )

    schema = _load_json_schema()
    validator = jsonschema.Draft202012Validator(schema)
    schema_errors = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
    if schema_errors:
        lines = [
            f"  {_format_json_pointer(tuple(err.absolute_path)) or '<root>'}: {err.message}"
            for err in schema_errors
        ]
        raise ConfigError(
            f"{path}: configuration document fails JSON Schema validation:\n" + "\n".join(lines)
        )

    try:
        return PMFConfiguration.model_validate(data)
    except Exception as exc:
        raise ConfigError(
            f"{path}: configuration document failed model validation:\n  {exc}"
        ) from exc

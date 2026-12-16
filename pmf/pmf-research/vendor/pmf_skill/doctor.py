"""Self-test for the pmf-skill installation.

``pmf-skill doctor`` runs these checks against the installed toolkit (no
project required):

1. Every shipped schema is parseable Draft 2020-12.
2. Every shipped sample template renders against a minimal context.
3. Each rendered sample validates against its collector schema.
4. The bootstrap sub-skill's SKILL.md and questions.md are present.
5. Python and toolkit versions are reported.

Exit code 9 if any check fails.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from importlib import resources

import jinja2
import jsonschema

from .version import METHODOLOGY_VERSION, TOOLKIT_VERSION

_BUILTIN_COLLECTORS = (
    "communities",
    "competitors",
    "market-behavior",
    "search-trends",
)


@dataclass
class DoctorCheck:
    name: str
    ok: bool
    detail: str


@dataclass
class DoctorResult:
    checks: list[DoctorCheck] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(c.ok for c in self.checks)

    def to_json_dict(self) -> dict[str, object]:
        return {
            "ok": self.ok,
            "toolkit_version": TOOLKIT_VERSION,
            "methodology_version": METHODOLOGY_VERSION,
            "python_version": sys.version,
            "checks": [
                {"name": c.name, "ok": c.ok, "detail": c.detail} for c in self.checks
            ],
        }


_MINIMAL_CTX = {
    "toolkit_version": TOOLKIT_VERSION,
    "methodology_version": METHODOLOGY_VERSION,
    "skill_dir_name": "pmf-doctor-test",
    "product": {
        "display_name": "Doctor Test",
        "short_id": "doctor-test",
        "value_prop": "Self-test product.",
        "is_ai_product": True,
    },
    "primary_segment": {
        "id": "test-segment",
        "display_name": "Test Segment",
        "description": "Self-test segment.",
        "locales": ["en"],
    },
    "segments": [
        {
            "id": "test-segment",
            "display_name": "Test Segment",
            "is_primary": True,
            "description": "Self-test segment.",
            "locales": ["en"],
        }
    ],
    "competitors": [{"id": "test-comp", "display_name": "Test Competitor"}],
    "regions": ["GLOBAL"],
    "source_seeds": [],
    "metadata": {"license": "MIT"},
}


class _C:
    def __init__(self, eid: str, kind: str) -> None:
        self.effective_id = eid
        self.task_kind = kind


def run_doctor() -> DoctorResult:
    result = DoctorResult()
    ctx = dict(_MINIMAL_CTX)
    ctx["collectors"] = [
        _C(name, "pmf_market_collector") for name in _BUILTIN_COLLECTORS
    ]

    schemas_pkg = resources.files("pmf_skill.data.schemas")

    # Check 1: all schemas parse.
    for schema_file in schemas_pkg.iterdir():
        if not schema_file.name.endswith(".json"):
            continue
        try:
            schema = json.loads(schema_file.read_text())
            jsonschema.Draft202012Validator.check_schema(schema)
            result.checks.append(
                DoctorCheck(f"schema_parses:{schema_file.name}", True, "Draft 2020-12 OK")
            )
        except Exception as exc:
            result.checks.append(
                DoctorCheck(f"schema_parses:{schema_file.name}", False, str(exc))
            )

    # Check 2 + 3: every sample renders and validates.
    samples_pkg = resources.files("pmf_skill.data.samples")
    env = jinja2.Environment(autoescape=False, keep_trailing_newline=True, undefined=jinja2.StrictUndefined)
    for collector in _BUILTIN_COLLECTORS:
        template_text = (samples_pkg / f"{collector}.sample.j2").read_text()
        try:
            rendered = env.from_string(template_text).render(**ctx)
            sample = json.loads(rendered)
            result.checks.append(DoctorCheck(f"sample_renders:{collector}", True, "rendered + JSON-parsed"))
        except Exception as exc:
            result.checks.append(DoctorCheck(f"sample_renders:{collector}", False, str(exc)))
            continue
        try:
            schema = json.loads((schemas_pkg / f"{collector}.schema.json").read_text())
            jsonschema.Draft202012Validator(schema).validate(sample)
            result.checks.append(DoctorCheck(f"sample_validates:{collector}", True, "matches schema"))
        except jsonschema.ValidationError as exc:
            result.checks.append(
                DoctorCheck(
                    f"sample_validates:{collector}",
                    False,
                    f"{exc.message} at {list(exc.absolute_path)}",
                )
            )

    # Check 4: bootstrap sub-skill present.
    bootstrap_pkg = resources.files("pmf_skill.data.agent_skills") / "bootstrap-pmf-skill"
    for name in ("SKILL.md", "questions.md"):
        try:
            text = (bootstrap_pkg / name).read_text()
            result.checks.append(
                DoctorCheck(f"bootstrap:{name}", True, f"present ({len(text)} bytes)")
            )
        except Exception as exc:
            result.checks.append(DoctorCheck(f"bootstrap:{name}", False, str(exc)))

    return result

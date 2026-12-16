"""`pmf-skill` CLI entry point.

Subcommands are wired here:

    pmf-skill init       — write starter pmf-skill.yaml + install bootstrap sub-skill
    pmf-skill bootstrap  — print the bootstrap question set as JSON
    pmf-skill generate   — render a skill package from the configuration
    pmf-skill validate   — validate a generated skill package
    pmf-skill doctor     — self-test the toolkit install
    pmf-skill version    — print toolkit + methodology versions

Exit codes follow ``contracts/cli-commands.md``. Refusal messages name the
offending value AND state the user action that resolves the refusal,
per FR-020.
"""

from __future__ import annotations

import os
import shutil
from importlib import resources
from pathlib import Path

import typer
from rich.console import Console

from .config import ConfigError, load_and_validate_config
from .presets import CollectorResolutionError
from .version import METHODOLOGY_VERSION, TOOLKIT_VERSION

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Generate a customized PMF (product-market-fit) research Agent Skill from a YAML configuration.",
)

_console = Console()
_err = Console(stderr=True)


# ---------------------------------------------------------------------------
# Common helpers
# ---------------------------------------------------------------------------


_PMF_SKILL_CONFIG_ENV = "PMF_SKILL_CONFIG"


def _resolve_config_path(config_arg: str | None) -> Path:
    """Apply the precedence rule from contracts/cli-commands.md."""
    if config_arg:
        return Path(config_arg)
    env_value = os.environ.get(_PMF_SKILL_CONFIG_ENV)
    if env_value:
        return Path(env_value)
    return Path.cwd() / "pmf-skill.yaml"


_AGENT_SKILL_DIR_CANDIDATES = (
    ".claude/skills",
    ".cursor/skills",
    ".windsurf/skills",
)


def _detect_agent_skill_dirs(cwd: Path) -> list[Path]:
    return [cwd / candidate for candidate in _AGENT_SKILL_DIR_CANDIDATES if (cwd / candidate).exists()]


# ---------------------------------------------------------------------------
# init
# ---------------------------------------------------------------------------


_STARTER_MINIMAL = """\
# PMF Skill Toolkit configuration
# Hand-edit this file, OR run the bootstrap sub-skill inside your agent runtime.
# Schema: https://github.com/schmittsfn/pmf-skill (see contracts/config.schema.json).

schema_version: "1.0"

product:
  display_name: "Acme Notes"
  short_id: "acme-notes"
  value_prop: "Note-taking app for product designers."
  is_ai_product: false

segments:
  - id: "product-designers"
    display_name: "Product designers"
    is_primary: true
    description: "Solo designers and small in-house teams at SaaS companies."
    locales: ["en"]

competitors:
  - id: "notion"
    display_name: "Notion"
  - id: "obsidian"
    display_name: "Obsidian"

regions: ["GLOBAL"]

collectors:
  - id: "communities"
  - id: "competitors"
  - id: "market-behavior"
  - id: "search-trends"
"""


@app.command("init")
def cmd_init(
    config_path: str = typer.Option(
        "pmf-skill.yaml",
        "--config",
        help="Path of the configuration file to write (default ./pmf-skill.yaml).",
    ),
    skills_dir: list[str] = typer.Option(
        [],
        "--skills-dir",
        help="One or more agent skills directories to install the bootstrap into. Repeatable.",
    ),
    no_skill: bool = typer.Option(False, "--no-skill", help="Skip installing the bootstrap sub-skill."),
    starter: str = typer.Option("minimal", "--starter", help="Starter template: minimal | full."),
    force: bool = typer.Option(False, "--force", help="Overwrite an existing configuration file."),
) -> None:
    """Write a starter `pmf-skill.yaml` and install the bootstrap sub-skill."""
    target = Path(config_path)
    if target.exists() and not force:
        _err.print(
            f"[red]refusing to overwrite[/red] {target}: file already exists. "
            "Pass --force to overwrite, or move the existing file aside."
        )
        raise typer.Exit(code=2)

    starter_text = _STARTER_MINIMAL if starter == "minimal" else _STARTER_FULL
    target.write_text(starter_text, encoding="utf-8")
    _console.print(f"wrote {target}")

    if no_skill:
        _console.print("[yellow]--no-skill[/yellow]: skipping bootstrap sub-skill install.")
        _console.print("OK")
        return

    targets = [Path(d) for d in skills_dir] if skills_dir else _detect_agent_skill_dirs(Path.cwd())
    if not targets:
        _err.print(
            "no agent skills directory found. Pass --skills-dir PATH (repeatable) "
            "or --no-skill. Auto-detected candidates: "
            ".claude/skills, .cursor/skills, .windsurf/skills."
        )
        raise typer.Exit(code=3)

    bootstrap_src = resources.files("pmf_skill.data.agent_skills") / "bootstrap-pmf-skill"
    for skills_target in targets:
        dest = skills_target / "bootstrap-pmf-skill"
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True, exist_ok=True)
        for entry in bootstrap_src.iterdir():
            entry_name = entry.name
            (dest / entry_name).write_bytes(entry.read_bytes())
        _console.print(f"installed bootstrap-pmf-skill into {dest}")

    _console.print("OK")


_STARTER_FULL = """\
# Full starter for pmf-skill.yaml. Every field is shown with an explanatory comment.
schema_version: "1.0"

product:
  display_name: "Acme Notes"          # user-facing name
  short_id: "acme-notes"              # kebab-case; generated skill is named pmf-{short_id}
  value_prop: "Note-taking app for product designers."  # one-line pitch
  is_ai_product: false                 # affects AI-specific framing in the methodology body

segments:
  - id: "product-designers"
    display_name: "Product designers"
    is_primary: true                   # exactly one segment must be primary
    description: "Solo designers and small in-house teams at SaaS companies."
    locales: ["en", "de"]              # BCP-47 tags for product-specific copy
  - id: "design-leads"
    display_name: "Design leads"
    is_primary: false
    description: "Heads of design managing 3-10 reports."
    locales: ["en"]

competitors:
  - id: "notion"
    display_name: "Notion"
    url: "https://www.notion.so"
    notes: "Dominant general-purpose workspace; weakest on design-specific flows."
  - id: "obsidian"
    display_name: "Obsidian"
    url: "https://obsidian.md"

regions: ["GLOBAL", "DE"]

source_seeds:
  - id: "designer-news"
    source_type: "community"
    url_or_locator: "https://news.layers.cc"
    notes: "Designer-leaning HN-style aggregator."

collectors:
  - id: "communities"
  - id: "competitors"
  - id: "market-behavior"
  - id: "search-trends"
  # - id: "custom-pricing-research"
  #   user_defined:
  #     reference_path: "skills/custom-refs/pricing-research.md.j2"
  #     schema_path: "skills/custom-schemas/pricing-research.schema.json"
  #     task_kind: "pmf_market_collector"

metadata:
  author_name: "Your Name"
  author_email: "you@example.com"
  license: "MIT"
"""


# ---------------------------------------------------------------------------
# bootstrap
# ---------------------------------------------------------------------------


@app.command("bootstrap")
def cmd_bootstrap() -> None:
    """Print the bootstrap question set as JSON (programmatic discovery)."""
    questions_resource = resources.files("pmf_skill.data.agent_skills") / "bootstrap-pmf-skill" / "questions.md"
    text = questions_resource.read_text()
    payload = {"format": "markdown", "content": text}
    _console.print_json(data=payload)


# ---------------------------------------------------------------------------
# generate
# ---------------------------------------------------------------------------


@app.command("generate")
def cmd_generate(
    config_path: str = typer.Option(None, "--config", help="Path to pmf-skill.yaml."),
    output: str = typer.Option(None, "--output", help="Directory under which pmf-{short_id}/ is written."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Render in memory and print the change set; write nothing."),
    force: bool = typer.Option(False, "--force", help="Overwrite toolkit-owned files even when the on-disk manifest is missing or version-mismatched."),
    as_json: bool = typer.Option(False, "--json", help="Emit a machine-readable JSON summary."),
) -> None:
    """Render a Skill Package from a configuration document."""
    from .generator import GenerateError, run_generate  # local import to keep CLI startup cheap

    cfg_path = _resolve_config_path(config_path)
    output_root = Path(output) if output else Path.cwd()

    try:
        config = load_and_validate_config(cfg_path)
    except ConfigError as exc:
        _err.print(f"[red]config error[/red]: {exc}")
        raise typer.Exit(code=4) from exc

    try:
        result = run_generate(
            config=config,
            output_root=output_root,
            project_root=cfg_path.resolve().parent,
            dry_run=dry_run,
            force=force,
        )
    except CollectorResolutionError as exc:
        _err.print(f"[red]collector resolution failed[/red]: {exc}")
        raise typer.Exit(code=5) from exc
    except GenerateError as exc:
        if exc.kind == "foreign-file":
            _err.print(f"[red]refusing to overwrite foreign file(s)[/red]: {exc}")
            raise typer.Exit(code=6) from exc
        _err.print(f"[red]generate error[/red]: {exc}")
        raise typer.Exit(code=1) from exc

    if as_json:
        _console.print_json(data=result.to_json_dict())
    else:
        for change in result.changes:
            _console.print(f"  [{change.operation}] {change.path}")
        summary = result.summary
        _console.print(
            f"created={summary['created']} updated={summary['updated']} "
            f"unchanged={summary['unchanged']} refused={summary['refused']}"
        )
        if dry_run:
            pending = summary["created"] + summary["updated"]
            _console.print(f"dry-run: {pending} change(s) pending" if pending else "dry-run: no changes")


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------


@app.command("validate")
def cmd_validate(
    package: str = typer.Option(None, "--package", help="Path to the pmf-{short_id}/ directory."),
    strict: bool = typer.Option(False, "--strict", help="Promote warnings to errors."),
    as_json: bool = typer.Option(False, "--json", help="Emit a machine-readable JSON summary."),
) -> None:
    """Validate a generated Skill Package against the shipped schemas and contracts."""
    from .validator import ValidationFailure, run_validate

    if package:
        package_dir = Path(package)
    else:
        candidates = sorted(p for p in Path.cwd().glob("pmf-*") if p.is_dir())
        if len(candidates) != 1:
            _err.print(
                "could not auto-detect a unique pmf-*/ directory. "
                "Pass --package PATH explicitly."
            )
            raise typer.Exit(code=8)
        package_dir = candidates[0]

    try:
        result = run_validate(package_dir=package_dir, strict=strict)
    except ValidationFailure as exc:
        _err.print(f"[red]validate error[/red]: {exc}")
        raise typer.Exit(code=8) from exc

    if as_json:
        _console.print_json(data=result.to_json_dict())
    else:
        for check in result.checks:
            tag = "OK" if check.ok else "FAIL"
            _console.print(f"  [{tag}] {check.name}: {check.detail}")
        if result.ok:
            _console.print("[green]all checks passed[/green]")
        else:
            _console.print(f"[red]{sum(1 for c in result.checks if not c.ok)} check(s) failed[/red]")
            raise typer.Exit(code=7)


# ---------------------------------------------------------------------------
# doctor
# ---------------------------------------------------------------------------


@app.command("doctor")
def cmd_doctor(
    as_json: bool = typer.Option(False, "--json", help="Emit a machine-readable JSON summary."),
) -> None:
    """Self-test the toolkit install: package data loadable, schemas parse, samples validate."""
    from .doctor import run_doctor

    result = run_doctor()
    if as_json:
        _console.print_json(data=result.to_json_dict())
    else:
        for check in result.checks:
            tag = "OK" if check.ok else "FAIL"
            _console.print(f"  [{tag}] {check.name}: {check.detail}")
        if not result.ok:
            raise typer.Exit(code=9)


# ---------------------------------------------------------------------------
# version
# ---------------------------------------------------------------------------


@app.command("version")
def cmd_version(
    as_json: bool = typer.Option(False, "--json", help="Emit a machine-readable JSON object."),
) -> None:
    """Print toolkit and methodology versions."""
    if as_json:
        _console.print_json(
            data={"toolkit_version": TOOLKIT_VERSION, "methodology_version": METHODOLOGY_VERSION}
        )
    else:
        _console.print(f"pmf-skill {TOOLKIT_VERSION} (methodology {METHODOLOGY_VERSION})")


if __name__ == "__main__":
    app()

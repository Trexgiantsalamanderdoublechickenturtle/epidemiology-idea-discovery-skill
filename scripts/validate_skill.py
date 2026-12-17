#!/usr/bin/env python3
"""Lightweight package validator for the Skill folder (no third-party deps)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED = [
    "SKILL.md",
    "README.md",
    "LICENSE",
    "CHANGELOG.md",
    "references/workflow.md",
    "references/search-protocol.md",
    "references/literature-schema.md",
    "references/idea-evaluation.md",
    "references/output-spec.md",
    "references/tool-capability-matrix.md",
    "references/runner-modes.md",
    "scripts/epi_engine.py",
    "scripts/generic_discovery.py",
    "scripts/semantic_report.py",
    "scripts/run_full_analysis.py",
    "scripts/validate_skill.py",
    "examples/run.json",
    "tests/test_epi_engine.py",
    "tests/test_semantic_report.py",
    "tests/test_generic_pipeline.py",
]


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    for relative in REQUIRED:
        path = root / relative
        if not path.is_file():
            errors.append(f"missing required file: {relative}")
        elif path.stat().st_size == 0:
            errors.append(f"empty required file: {relative}")

    skill_path = root / "SKILL.md"
    if skill_path.is_file():
        text = skill_path.read_text(encoding="utf-8")
        match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, flags=re.DOTALL)
        if not match:
            errors.append("SKILL.md is missing YAML frontmatter")
        else:
            frontmatter = match.group(1)
            name_match = re.search(r"^name:\s*(.+?)\s*$", frontmatter, flags=re.MULTILINE)
            description_match = re.search(r"^description:\s*(.+?)\s*$", frontmatter, flags=re.MULTILINE)
            if not name_match:
                errors.append("SKILL.md frontmatter is missing 'name'")
            elif not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", name_match.group(1).strip()):
                errors.append(f"SKILL.md name must be kebab-case: {name_match.group(1)!r}")
            if not description_match or not description_match.group(1).strip():
                errors.append("SKILL.md frontmatter is missing a non-empty 'description'")
            for referenced in set(re.findall(r"(?:references|scripts)/[A-Za-z0-9._/-]+", text)):
                if not (root / referenced).exists():
                    errors.append(f"SKILL.md references a missing path: {referenced}")

    examples = root / "examples"
    if examples.is_dir():
        for json_path in sorted(examples.glob("*.json")):
            try:
                json.loads(json_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"invalid JSON example {json_path.name}: {exc}")

    for script in ["scripts/epi_engine.py", "scripts/semantic_report.py", "scripts/run_full_analysis.py", "scripts/validate_skill.py"]:
        path = root / script
        if path.is_file() and "def main" not in path.read_text(encoding="utf-8"):
            errors.append(f"{script} has no main entrypoint")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the epidemiology Skill package")
    parser.add_argument("root", nargs="?", type=Path, default=Path("."))
    args = parser.parse_args(argv)
    root = args.root.resolve()
    errors = validate(root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(json.dumps({"valid": False, "errors": errors}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps({"valid": True, "root": str(root), "checked_files": len(REQUIRED)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

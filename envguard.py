#!/usr/bin/env python3
"""envguard — catch .env drift before it breaks your build.

Compares a committed template (e.g. ``.env.example``) against a real ``.env``
and reports keys that are missing, empty, or unexpected. Exits non-zero on
drift so it can gate a CI pipeline. Zero third-party dependencies.

Usage:
    envguard check                         # .env.example vs .env
    envguard check --example .env.sample --env .env.local
    envguard check --strict                # treat unexpected keys as failure too
    envguard check --json                  # machine-readable report

Exit codes:
    0  no drift (no missing, no empty; extras only fail under --strict)
    1  drift found
    2  a file could not be read
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def parse_env(text: str) -> dict[str, str]:
    """Parse the contents of a ``.env`` file into an ordered key -> value dict.

    Blank lines and ``#`` comment lines are ignored. A leading ``export`` is
    stripped. The key is everything before the first ``=``; the value is the
    rest, with one matching pair of surrounding quotes removed. Inline ``  #``
    comments are stripped from unquoted values only. Last occurrence wins.
    """
    result: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("export "):
            stripped = stripped[len("export "):]
        if "=" not in stripped:
            continue

        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip()

        quoted = len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"')
        if quoted:
            value = value[1:-1]
        else:
            idx = value.find(" #")
            if idx != -1:
                value = value[:idx].strip()

        if key:
            result[key] = value
    return result


def compare(example: dict[str, str], actual: dict[str, str]) -> dict[str, list[str]]:
    """Partition keys into missing / extra / empty / ok lists (each sorted)."""
    return {
        "missing": sorted(k for k in example if k not in actual),
        "extra": sorted(k for k in actual if k not in example),
        "empty": sorted(k for k in example if k in actual and actual[k] == ""),
        "ok": sorted(k for k in example if k in actual and actual[k] != ""),
    }


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _render(report: dict[str, list[str]], example: str, env: str) -> str:
    lines = [f"envguard: {example} -> {env}"]
    if report["missing"]:
        lines.append("  ✗ missing (in template, absent from env):")
        lines += [f"      - {k}" for k in report["missing"]]
    if report["empty"]:
        lines.append("  ✗ empty (present but no value):")
        lines += [f"      - {k}" for k in report["empty"]]
    if report["extra"]:
        lines.append("  ! extra (in env, not in template):")
        lines += [f"      - {k}" for k in report["extra"]]
    if not (report["missing"] or report["empty"] or report["extra"]):
        lines.append(f"  ✓ no drift ({len(report['ok'])} keys present)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="envguard", description="Catch .env drift before it breaks your build.")
    sub = parser.add_subparsers(dest="command", required=True)
    chk = sub.add_parser("check", help="compare a template against a real env file")
    chk.add_argument("--example", default=".env.example", help="template file (default: .env.example)")
    chk.add_argument("--env", default=".env", help="env file to check (default: .env)")
    chk.add_argument("--strict", action="store_true", help="fail on unexpected (extra) keys too")
    chk.add_argument("--json", action="store_true", help="emit the report as JSON")

    args = parser.parse_args(argv)

    if args.command == "check":
        try:
            example = parse_env(_read(Path(args.example)))
            actual = parse_env(_read(Path(args.env)))
        except OSError as exc:
            print(f"envguard: cannot read file: {exc}", file=sys.stderr)
            return 2

        report = compare(example, actual)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(_render(report, args.example, args.env))

        drift = bool(report["missing"] or report["empty"])
        if args.strict and report["extra"]:
            drift = True
        return 1 if drift else 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())

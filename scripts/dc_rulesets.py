#!/usr/bin/env python3
"""Enforce baseline GitHub rulesets, repo settings, and Dependabot alerts for dreamers-collective.

Usage:
  python3 scripts/dc_rulesets.py --check
  python3 scripts/dc_rulesets.py --apply
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1] / "catalog.json"
RULESET_NAME = "dc-main-protection"


def build_ruleset_payload(required_checks: list[str] | None = None) -> dict:
    rules: list[dict] = [
        {"type": "deletion"},
        {"type": "non_fast_forward"},
        {
            "type": "pull_request",
            "parameters": {
                "required_approving_review_count": 0,
                "dismiss_stale_reviews_on_push": False,
                "require_code_owner_review": False,
                "require_last_push_approval": False,
                "required_review_thread_resolution": False,
            },
        },
    ]
    if required_checks:
        rules.append(
            {
                "type": "required_status_checks",
                "parameters": {
                    "strict_required_status_checks_policy": False,
                    "required_status_checks": [{"context": c} for c in required_checks],
                },
            }
        )
    return {
        "name": RULESET_NAME,
        "target": "branch",
        "enforcement": "active",
        "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
        "rules": rules,
    }


def gh_json(args: list[str], stdin: str | None = None):
    proc = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True, check=True)
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def check_or_apply_repo(repo_entry: dict, apply: bool, api=gh_json) -> tuple[bool, str]:
    full = repo_entry["repository"]
    if repo_entry.get("keep_existing_ruleset"):
        rulesets = api(["api", f"repos/{full}/rulesets"]) or []
        active = [r for r in rulesets if r.get("enforcement") == "active"]
        ok = len(active) > 0
        return ok, f"{full}: keep_existing_ruleset active={len(active)}"

    rulesets = api(["api", f"repos/{full}/rulesets"]) or []
    active = [r for r in rulesets if r.get("enforcement") == "active"]
    existing = next((r for r in rulesets if r.get("name") == RULESET_NAME), None)
    desired = build_ruleset_payload(repo_entry.get("required_checks") or [])

    if not apply:
        ok = len(active) > 0
        return ok, f"{full}: active_rulesets={len(active)}"

    # Apply repo merge settings
    api(
        [
            "api",
            "-X", "PATCH",
            f"repos/{full}",
            "--input", "-",
        ],
        stdin=json.dumps(
            {
                "allow_squash_merge": True,
                "allow_auto_merge": True,
                "delete_branch_on_merge": True,
            }
        ),
    )
    # Enable Dependabot vulnerability alerts (best-effort)
    try:
        api(["api", "-X", "PUT", f"repos/{full}/vulnerability-alerts"])
    except subprocess.CalledProcessError:
        pass

    if existing:
        api(
            ["api", "-X", "PUT", f"repos/{full}/rulesets/{existing['id']}", "--input", "-"],
            stdin=json.dumps(desired),
        )
        return True, f"{full}: updated ruleset {existing['id']}"
    created = api(["api", "-X", "POST", f"repos/{full}/rulesets", "--input", "-"], stdin=json.dumps(desired))
    return True, f"{full}: created ruleset {created['id']}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)

    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    failed = 0
    for entry in catalog["repos"]:
        ok, msg = check_or_apply_repo(entry, apply=args.apply)
        print(("OK   " if ok else "FAIL ") + msg)
        if not ok:
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Contract tests for dreamers-collective/.github control plane."""
from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("dc_rulesets", ROOT / "scripts" / "dc_rulesets.py")
assert SPEC and SPEC.loader
dc_rulesets = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dc_rulesets)


class TestDcControlPlane(unittest.TestCase):
    def test_catalog_schema(self):
        cat = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(cat["org"], "dreamers-collective")
        self.assertEqual(cat["doppler_project"], "dc-team-agent")
        repos = cat["repos"]
        self.assertGreaterEqual(len(repos), 10)
        ids = [r["id"] for r in repos]
        self.assertEqual(len(ids), len(set(ids)))
        for r in repos:
            self.assertTrue(r["repository"].startswith("dreamers-collective/"))
            self.assertIn("has_ci", r)

    def test_ruleset_payload_without_and_with_checks(self):
        p0 = dc_rulesets.build_ruleset_payload([])
        self.assertEqual(p0["enforcement"], "active")
        types0 = {r["type"] for r in p0["rules"]}
        self.assertEqual(types0, {"deletion", "non_fast_forward", "pull_request"})

        p1 = dc_rulesets.build_ruleset_payload(["ci / gate"])
        types1 = {r["type"] for r in p1["rules"]}
        self.assertIn("required_status_checks", types1)
        chk = next(r for r in p1["rules"] if r["type"] == "required_status_checks")
        self.assertEqual(chk["parameters"]["required_status_checks"], [{"context": "ci / gate"}])


if __name__ == "__main__":
    unittest.main()

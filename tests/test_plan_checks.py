import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import plan_checks as planner


def inv(*changes):
    return {"base": "HEAD-for-demo", "changes": list(changes)}


class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = planner.load(planner.CATALOG)

    def build(self, layers, domains=(), contracts=None):
        return planner.plan(self.catalog, layers, domains, contracts or {})

    def test_overlapping_rules_and_layers(self):
        change = {"status": "?", "path": "pyproject.toml"}
        result = self.build({"first": inv(change), "second": inv(change)}, ["service"],
                            {"api.ready": "ready=true"})
        self.assertEqual(result["paths"][0]["inferred"]["path"], ["config", "dependency", "python"])
        self.assertEqual({r["layer"] for r in result["domain_sources"]["config"]}, {"first", "second"})
        ids = [c["id"] for c in result["suggested_checks"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("service.behavior", ids)
        self.assertIn("dependency.late", ids)
        self.assertEqual(result["contract_expectations"], {"api.ready": "ready=true"})
        self.assertFalse(result["needs_behavior_contract"])

    def test_unknown_file_and_rename_sides(self):
        result = self.build({"one": inv({"status": "R087", "path": "new.service", "previous_path": "old.bin"},
                                       {"status": "D", "path": "foo.mount"})})
        self.assertEqual(result["unclassified_paths"][0]["path"], "old.bin")
        self.assertIn("change.retired", [c["id"] for c in result["suggested_checks"]])
        self.assertIn("storage", result["paths"][1]["inferred"]["path"])
        self.assertTrue(result["needs_behavior_contract"])

    def test_runtime_minimal_components(self):
        layer = inv({"status": "M", "path": "import.sh"}, {"status": "M", "path": "loader.py"},
                    {"status": "M", "path": "messages.po"}, {"status": "M", "path": "ca.pem"})
        ids = {c["id"] for c in self.build({"a": layer})["suggested_checks"]}
        self.assertTrue({"cli.applet", "python.extension", "python.lazy", "python.resource",
                         "locale.data", "locale.roundtrip", "tls.trust", "tls.validity"} <= ids)

    def test_copy_preserves_source(self):
        result = self.build({"one": inv({"status": "C100", "path": "new.service", "previous_path": "old.service"})})
        self.assertNotIn("change.retired", [c["id"] for c in result["suggested_checks"]])

    def test_domains_cover_build_and_guest(self):
        result = self.build({"one": inv()}, ["library", "cli", "network", "storage", "update"])
        checks = result["suggested_checks"]
        self.assertEqual({c["kind"] for c in checks}, {"yocto_qa", "integration", "functional"})
        self.assertEqual([c["priority"] for c in checks], sorted(c["priority"] for c in checks))
        self.assertIn("update.transition", {c["id"] for c in checks})

    def test_empty_change_and_no_domain(self):
        result = self.build({"one": inv()})
        self.assertEqual(result["suggested_checks"], [])

    def test_cannot_silently_drop_unknown_domain_or_reuse_ids(self):
        with self.assertRaises(ValueError):
            self.build({"one": inv()}, ["not-a-domain"])
        with self.assertRaises(ValueError):
            self.build({"one": inv()}, contracts={"library.consumer": "ambiguous"})
        with self.assertRaises(ValueError):
            planner.assignments(["meta=1.json", "meta=2.json"])

    def test_invalid_rows(self):
        for bad in ({"status":"R38","path":"a"}, {"status":"M","path":"../escape"},
                    {"status":"R101","path":"new","previous_path":"old"}, {"status":"X","path":"new.sh"}, {"status":"?","path":"/root/a"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.build({"a": inv(bad)})

    def test_cli_plan_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, target = root / "diff.json", root / "plan.json"
            source.write_text(json.dumps(inv({"status":"M","path":"a.so.1"})), encoding="utf-8")
            command = [sys.executable, str(ROOT / "scripts/plan_checks.py"), "--inventory",
                       f"example={source}", "--contract", "sum.positive=1 + 1 = 2", "--output", str(target)]
            subprocess.run(command, check=True, capture_output=True)
            first = target.read_bytes()
            self.assertEqual(json.loads(first)["contract_expectations"]["sum.positive"], "1 + 1 = 2")
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(target.read_bytes(), first)


if __name__ == "__main__":
    unittest.main()

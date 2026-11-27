import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "report.py"
SPEC = importlib.util.spec_from_file_location("boot_witness_report", SCRIPT)
report = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(report)


class ReportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        artifact = self.make_file("disk.wic", b"disk")
        self.build = {"machine": "board", "image": "my-image", "artifacts": {"disk": artifact}}
        self.runs = {}
        for role in ("executor", "verifier"):
            self.runs[role] = {
                "agent_id": role, "run_id": "run-" + role, "boot_id": str(uuid4()),
                "machine": "board", "image": "my-image", "artifacts": {"disk": artifact["sha256"]},
                "launch": self.make_file(role + "-launch.log", role.encode()),
                "tests": {"answer": {"status": "PASS", "observed": "42",
                                     "evidence": self.make_file(role + ".log", b"42")}},
            }
        self.manifest = {"version": 1, "build": self.build, "required_tests": ["answer"],
                         "expectations": {"answer": "HTTP response 42"}, "runs": self.runs}

    def make_file(self, path, content):
        (self.root / path).write_bytes(content)
        return {"path": path, "sha256": hashlib.sha256(content).hexdigest()}

    def verdict(self):
        return report.evaluate(self.manifest, self.root)["verdict"]

    def test_matching_independent_runs(self):
        self.assertEqual(self.verdict(), "PASS")

    def test_each_identity_must_be_distinct(self):
        for key in ("agent_id", "run_id", "boot_id"):
            with self.subTest(key=key):
                original = self.runs["verifier"][key]
                self.runs["verifier"][key] = self.runs["executor"][key]
                self.assertEqual(self.verdict(), "BLOCKED")
                self.runs["verifier"][key] = original

    def test_tampered_artifact(self):
        (self.root / "disk.wic").write_bytes(b"different")
        self.assertEqual(self.verdict(), "BLOCKED")

    def test_tampered_observation(self):
        (self.root / "verifier.log").write_bytes(b"modified")
        self.assertEqual(self.verdict(), "BLOCKED")

    def test_wrong_machine_or_payload(self):
        for key, value in (("machine", "other"), ("image", "other"), ("artifacts", {})):
            with self.subTest(key=key):
                original = self.runs["verifier"][key]
                self.runs["verifier"][key] = value
                self.assertEqual(self.verdict(), "BLOCKED")
                self.runs["verifier"][key] = original

    def test_shared_or_hardlinked_log(self):
        verifier = self.runs["verifier"]["tests"]["answer"]
        executor = self.runs["executor"]["tests"]["answer"]["evidence"]
        verifier["evidence"] = executor.copy()
        self.assertEqual(self.verdict(), "BLOCKED")
        try:
            os.link(self.root / executor["path"], self.root / "alias.log")
        except OSError:
            return
        verifier["evidence"]["path"] = "alias.log"
        self.assertEqual(self.verdict(), "BLOCKED")

    def test_required_but_missing_or_skipped(self):
        self.runs["executor"]["tests"]["answer"]["reason"] = "dependency unavailable"
        self.runs["executor"]["tests"]["answer"]["status"] = "SKIP"
        self.assertEqual(self.verdict(), "BLOCKED")
        self.runs["executor"]["tests"] = {}
        self.assertEqual(self.verdict(), "BLOCKED")

    def test_negative_observation_takes_precedence_over_skip(self):
        self.runs["executor"]["tests"]["answer"]["status"] = "FAIL"
        self.runs["verifier"]["tests"]["answer"]["status"] = "SKIP"
        self.runs["verifier"]["tests"]["answer"]["reason"] = "network unavailable"
        self.assertEqual(self.verdict(), "FAIL")

    def test_absolute_evidence_rejected(self):
        self.runs["executor"]["launch"]["path"] = str(self.root / "executor-launch.log")
        self.assertEqual(self.verdict(), "BLOCKED")

    def test_empty_plan_or_kernel_only(self):
        self.manifest["required_tests"] = []
        self.assertEqual(self.verdict(), "BLOCKED")
        self.manifest["required_tests"] = ["answer"]
        self.build["artifacts"] = {"kernel": self.build["artifacts"]["disk"]}
        self.assertEqual(self.verdict(), "BLOCKED")

    def test_cli_creates_reports_and_preserves_evidence(self):
        manifest = self.root / "manifest.json"
        manifest.write_text(json.dumps(self.manifest), encoding="utf-8")
        command = [sys.executable, str(SCRIPT), str(manifest)]
        outcome = subprocess.run(command + ["--json", str(self.root / "report.json"),
                                           "--markdown", str(self.root / "report.md")], capture_output=True)
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        self.assertEqual(json.loads((self.root / "report.json").read_text("utf-8"))["verdict"], "PASS")
        self.assertIn("verifier.log", (self.root / "report.md").read_text("utf-8"))
        outcome = subprocess.run(command + ["--json", str(manifest)], capture_output=True)
        self.assertEqual(outcome.returncode, 2)
        self.assertEqual(json.loads(manifest.read_text("utf-8")), self.manifest)

    def test_duplicate_keys(self):
        manifest = self.root / "manifest.json"
        manifest.write_text('{"version":1,"version":2}', encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT), str(manifest)], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate JSON key", result.stdout.decode("utf-8"))

    def test_partial_executor_evidence_retained(self):
        del self.runs["verifier"]
        result = report.evaluate(self.manifest, self.root)
        self.assertEqual(result["verdict"], "BLOCKED")
        self.assertEqual(result["tests"]["answer"]["executor"]["observed"], "42")
        self.assertEqual(result["tests"]["answer"]["verifier"]["status"], "NOT_RUN")
        self.assertIn("HTTP response 42", report.markdown(result))

    def test_unstable_not_run_and_na_need_reason(self):
        for status in ("INSTABLE", "NOT_RUN", "NA"):
            with self.subTest(status=status):
                for run in self.runs.values():
                    run["tests"]["answer"]["status"] = status
                    run["tests"]["answer"]["reason"] = "documented reason"
                self.assertEqual(self.verdict(), status)
                del self.runs["verifier"]["tests"]["answer"]["reason"]
                self.assertEqual(self.verdict(), "BLOCKED")

    def test_extra_failure_is_reported(self):
        self.runs["executor"]["tests"]["other"] = {
            **self.runs["executor"]["tests"]["answer"], "status": "FAIL",
        }
        result = report.evaluate(self.manifest, self.root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertFalse(result["tests"]["other"]["planned"])
        self.assertIn("other", report.markdown(result))

    def test_contradictory_observations(self):
        self.runs["executor"]["tests"]["answer"]["status"] = "FAIL"
        self.assertEqual(self.verdict(), "INSTABLE")

    def test_preboot_failure_preserves_diagnostic(self):
        event = {"stage": "do_rootfs", "status": "FAIL", "expected": "image assembled",
                 "observed": "missing package", "evidence": self.make_file("build.log", b"missing pkg")}
        result = report.evaluate({"version": 1, "events": [event]}, self.root)
        self.assertEqual(result["verdict"], "BLOCKED")
        self.assertEqual(result["events"], [event])
        self.assertIn("build.log", report.markdown(result))

    def test_correction_cli_rechecks_both_archives(self):
        manifests = []
        for label, status in (("initial", "FAIL"), ("candidate", "PASS")):
            folder = self.root / label
            folder.mkdir()
            def reference(name, data):
                (folder / name).write_bytes(data)
                return {"path": name, "sha256": hashlib.sha256(data).hexdigest()}

            manifest = json.loads(json.dumps(self.manifest))
            disk = reference("disk.wic", label.encode())
            manifest["build"]["artifacts"]["disk"] = disk
            for role, run in manifest["runs"].items():
                run["artifacts"]["disk"] = disk["sha256"]
                run["boot_id"] = str(uuid4())
                run["launch"] = reference(role + "-launch.log", run["boot_id"].encode())
                run["tests"]["answer"] = {"status": status, "observed": status,
                                          "evidence": reference(role + ".log", status.encode())}
            path = folder / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            manifests.append(str(path))
        cmd = [sys.executable, str(SCRIPT.with_name("compare_runs.py")), *manifests]
        result = subprocess.run(cmd, capture_output=True)
        self.assertEqual(json.loads(result.stdout)["verdict"], "VERIFIED_CHANGE")
        self.assertEqual(result.returncode, 0)
        (self.root / "initial" / "executor.log").write_bytes(b"replaced")
        result = subprocess.run(cmd, capture_output=True)
        self.assertEqual(json.loads(result.stdout)["verdict"], "INCONCLUSIVE")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from scripts.repeatability import summarize


class RepeatabilityTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def trial(self, name, states=("PASS", "PASS"), *, disk="image", profile="2 CPUs",
              expected="emits value 42", boots=None, event=False):
        directory = self.root / name
        directory.mkdir()

        def save(filename, value):
            data = value.encode()
            (directory / filename).write_bytes(data)
            return {"path": filename, "sha256": hashlib.sha256(data).hexdigest()}

        refs = {"disk": save("root", disk)}
        if profile is not None:
            refs["test_profile"] = save("profile", profile)
        campaign = {"version": 1, "build": {"image": "demo", "machine": "board", "artifacts": refs},
                    "required_tests": ["check"], "expectations": {"check": expected}, "runs": {}}
        for index, role in enumerate(("executor", "verifier")):
            boot = boots[index] if boots else str(uuid4())
            row = {"status": states[index], "observed": "probe " + states[index],
                   "evidence": save(role + ".log", boot + states[index])}
            if states[index] not in ("PASS", "FAIL"):
                row["reason"] = "Probe could not finish"
            campaign["runs"][role] = {"agent_id": role, "run_id": name + role, "boot_id": boot,
                                      "image": "demo", "machine": "board",
                                      "artifacts": {k: v["sha256"] for k, v in refs.items()},
                                      "launch": save(role + "-boot.log", boot), "tests": {"check": row}}
        if event:
            campaign["events"] = [{"stage": "integrity", "status": "FAIL", "observed": "lost state",
                                   "expected": "durable state", "evidence": save("failed.log", "lost")}]
        path = directory / "manifest.json"
        path.write_text(json.dumps(campaign), encoding="utf-8")
        return path

    def test_positive_and_reproducible_failure(self):
        for state, verdict in (("PASS", "ALL_PASSED"), ("FAIL", "REPRODUCIBLE_FAILURE")):
            paths = [self.trial(state + i, (state, state)) for i in ("1", "2")]
            result = summarize(paths)
            self.assertEqual(result["verdict"], verdict)
            self.assertEqual(result["checks"]["check"]["counts"], {state: 4})

    def test_failure_reproduced_on_one_boot_only(self):
        result = summarize([self.trial("a"), self.trial("b", ("FAIL", "PASS"))])
        self.assertEqual(result["verdict"], "INTERMITTENT")
        row = result["checks"]["check"]
        self.assertEqual(row["counts"], {"PASS": 3, "FAIL": 1})
        self.assertEqual([o["campaign"] for o in row["occurrences"] if o["status"] == "FAIL"], [2])

    def test_blocked_and_stage_failure_remain_visible(self):
        for index, kwargs in enumerate(({"states": ("FAIL", "BLOCKED")}, {"event": True})):
            result = summarize([self.trial("a" + str(index)), self.trial("b" + str(index), **kwargs)])
            self.assertEqual(result["verdict"], "INCONCLUSIVE")
            if index == 0:
                self.assertEqual(result["checks"]["check"]["counts"]["BLOCKED"], 1)
            else:
                self.assertEqual(result["campaigns"][1]["events"][0]["status"], "FAIL")

    def test_incompatible_campaigns_never_pooled(self):
        baseline = self.trial("first")
        choices = ({"disk": "other"}, {"profile": "1 CPU"}, {"profile": None}, {"expected": "boots"})
        for index, kwargs in enumerate(choices):
            with self.subTest(kwargs=kwargs):
                result = summarize([baseline, self.trial("alternate" + str(index), **kwargs)])
                self.assertEqual(result["verdict"], "INCONCLUSIVE")
                self.assertFalse(result["checks"])

    def test_reused_boot_and_missing_manifest(self):
        shared = str(uuid4())
        one = self.trial("first", boots=(str(uuid4()), shared))
        two = self.trial("next", boots=(shared, str(uuid4())))
        for paths in ([one, two], [one], [one, self.root / "missing.json"]):
            result = summarize(paths)
            self.assertEqual(result["verdict"], "INCONCLUSIVE")
            self.assertFalse(result["checks"])

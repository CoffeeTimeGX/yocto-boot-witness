import copy
import unittest

from scripts.compare_runs import compare


def campaign(verdict, tag):
    row = {"planned": True, "expected": "decode returns 42", "verdict": verdict,
           "executor": {"status": verdict}, "verifier": {"status": verdict}}
    return {"issues": [], "verdict": verdict, "tests": {"decode": row},
            "build": {"machine": "same-board", "image": "demo", "artifacts": {"disk": tag}},
            "runs": {role: {"boot_id": role + tag} for role in ("executor", "verifier")}}


class CorrectionTests(unittest.TestCase):
    def setUp(self):
        self.before = campaign("FAIL", "before")
        self.after = campaign("PASS", "after")

    def test_fixed(self):
        result = compare(self.before, self.after)
        self.assertEqual(result["verdict"], "VERIFIED_CHANGE")
        self.assertEqual(result["reproduced"], ["decode"])

    def test_same_image_reboot_or_other_machine(self):
        for section, key, value in (("build", "artifacts", {"disk": "before"}),
                                    ("build", "machine", "other"),
                                    ("runs", "executor", {"boot_id": "verifierbefore"})):
            with self.subTest(key=key):
                after = copy.deepcopy(self.after)
                after[section][key] = value
                self.assertEqual(compare(self.before, after)["verdict"], "INCONCLUSIVE")

    def test_weakened_expectation_or_disappearing_check(self):
        self.after["tests"]["decode"]["expected"] = "process runs"
        self.assertEqual(compare(self.before, self.after)["verdict"], "INCONCLUSIVE")
        self.after["tests"].clear()
        self.assertEqual(compare(self.before, self.after)["verdict"], "INCONCLUSIVE")

    def test_preserve_other_regressions(self):
        self.after["tests"]["other"] = self.before["tests"]["decode"]
        self.after["verdict"] = "FAIL"
        self.assertEqual(compare(self.before, self.after)["verdict"], "STILL_FAILING")

    def test_change_of_test_profile_cannot_prove_a_fix(self):
        self.before["build"]["artifacts"]["test_profile"] = "old"
        self.after["build"]["artifacts"]["test_profile"] = "new"
        self.assertEqual(compare(self.before, self.after)["verdict"], "INCONCLUSIVE")

    def test_unreproduced_or_unverified_fault(self):
        self.before["tests"]["decode"]["verifier"]["status"] = "PASS"
        self.assertEqual(compare(self.before, self.after)["verdict"], "INCONCLUSIVE")
        self.before["issues"].append("wrong digest")
        self.assertTrue(compare(self.before, self.after)["evidence_issues"]["before"])

    def test_failed_integrity_event_cannot_disappear(self):
        event = {"stage": "upgrade", "expected": "all records survive", "status": "FAIL"}
        self.before["events"] = [event]
        self.assertEqual(compare(self.before, self.after)["verdict"], "INCONCLUSIVE")
        self.after["events"] = [dict(event, status="PASS")]
        self.assertEqual(compare(self.before, self.after)["verdict"], "VERIFIED_CHANGE")

"""Re-evaluate a faulty campaign and its candidate correction from original evidence."""
import argparse
import json
from pathlib import Path

if __package__:
    from . import report
else:
    import report


def compare(before, after):
    reasons = []
    if before["issues"] or after["issues"]:
        reasons.append("Campaign evidence or independent replay is incomplete")
    old_build = before.get("build", {})
    new_build = after.get("build", {})
    for key in ("machine", "image"):
        if not old_build.get(key) or old_build.get(key) != new_build.get(key):
            reasons.append(f"Different or missing build identity: {key}")
    old_artifacts = old_build.get("artifacts", {})
    new_artifacts = new_build.get("artifacts", {})
    if old_artifacts.keys() != new_artifacts.keys():
        reasons.append("Boot artifact roles changed; review the campaign design")
    if old_artifacts.get("test_profile") != new_artifacts.get("test_profile"):
        reasons.append("Test conditions changed between campaigns")
    if old_artifacts == new_artifacts:
        reasons.append("No change in boot artifact fingerprints")
    old_boots = {run["boot_id"] for run in before.get("runs", {}).values()}
    new_boots = {run["boot_id"] for run in after.get("runs", {}).values()}
    if old_boots & new_boots:
        reasons.append("A guest boot was reused across campaigns")
    passed_events = {(event["stage"], event["expected"]) for event in after.get("events", [])
                     if event["status"] == "PASS"}
    for event in before.get("events", []):
        if event["status"] in ("FAIL", "INSTABLE") and (event["stage"], event["expected"]) not in passed_events:
            reasons.append(f"Initial event needs an explicit passing retest: {event['stage']}")

    transitions = {}
    reproduced = []
    for name in sorted(before["tests"].keys() | after["tests"].keys()):
        old = before["tests"].get(name)
        new = after["tests"].get(name)
        old_status = old["verdict"] if old else None
        new_status = new["verdict"] if new else None
        transitions[name] = {"before": old_status, "after": new_status}
        if old and old["planned"]:
            if not new or not new["planned"] or old["expected"] != new["expected"]:
                reasons.append(f"Original assertion removed or changed: {name}")
            if all(old[role]["status"] == "FAIL" for role in ("executor", "verifier")):
                reproduced.append(name)
        if old and not old["planned"] and old_status == "FAIL":
            reasons.append(f"Unplanned initial failure needs a versioned contract: {name}")
    if not reproduced:
        reasons.append("No planned original fault reproduced by both agents")
    if reasons:
        verdict = "INCONCLUSIVE"
    elif after["verdict"] == "PASS":
        verdict = "VERIFIED_CHANGE"
    elif after["verdict"] == "FAIL":
        verdict = "STILL_FAILING"
    else:
        verdict = "INCONCLUSIVE"
        reasons.append("Candidate did not pass all required checks")
    return {"verdict": verdict, "before": before["verdict"], "after": after["verdict"],
            "reproduced": reproduced, "transitions": transitions, "reasons": reasons,
            "evidence_issues": {"before": before["issues"], "after": after["issues"]}}


def read_campaign(path):
    manifest = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=report.unique_object)
    return report.evaluate(manifest, path.resolve().parent)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        result = compare(read_campaign(args.before), read_campaign(args.after))
    except (OSError, ValueError, RuntimeError) as exc:
        result = {"verdict": "INCONCLUSIVE", "reasons": [str(exc)]}
    print(json.dumps(result, indent=2))
    return {"VERIFIED_CHANGE": 0, "STILL_FAILING": 1, "INCONCLUSIVE": 2}[result["verdict"]]


if __name__ == "__main__":
    raise SystemExit(main())

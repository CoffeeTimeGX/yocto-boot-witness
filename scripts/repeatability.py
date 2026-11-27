"""Compare repeated independent trials of one immutable build and test profile."""
import argparse
import json
from collections import Counter
from pathlib import Path

if __package__:
    from .compare_runs import read_campaign
else:
    from compare_runs import read_campaign


ROLES = ("executor", "verifier")


def classify(statuses):
    observed = set(statuses)
    if not observed or observed - {"PASS", "FAIL", "INSTABLE"}:
        return "INCONCLUSIVE"
    if "INSTABLE" in observed or observed == {"FAIL", "PASS"}:
        return "INTERMITTENT"
    if observed == {"FAIL"}:
        return "REPRODUCIBLE_FAILURE"
    return "ALL_PASSED"


def summarize(paths):
    results = []
    issues = []
    matrix = {}
    all_boots = set()
    first_contract = None
    first_build = None
    paths = list(paths)
    if len(paths) < 2:
        issues.append("at least two independent campaigns are required")
    for path in paths:
        entry = {"manifest": str(path), "issues": []}
        results.append(entry)
        try:
            run = read_campaign(path)
        except (ValueError, RuntimeError, OSError) as exc:
            entry["issues"].append(str(exc))
            continue
        build = run.get("build", {})
        tests = run["tests"]
        contract = {name: row["expected"] for name, row in tests.items() if row["planned"]}
        entry.update(verdict=run["verdict"], build=build, events=run.get("events", []),
                     boots={role: value["boot_id"] for role, value in run.get("runs", {}).items()},
                     tests={name: {role: row[role] for role in ROLES} for name, row in tests.items()})
        entry["issues"].extend(run["issues"])
        if "test_profile" not in build.get("artifacts", {}):
            entry["issues"].append("missing fingerprinted test_profile")
        if not contract or len(contract) != len(tests):
            entry["issues"].append("empty contract or unplanned checks")
        if first_contract is None:
            first_contract, first_build = contract, build
        elif contract != first_contract or build != first_build:
            entry["issues"].append("build, profile or expected assertions differ from first campaign")
        boots = set(entry["boots"].values())
        if len(boots) != 2 or all_boots.intersection(boots):
            entry["issues"].append("missing or reused guest boot")
        all_boots.update(boots)
    if any(r["issues"] for r in results):
        issues.append("campaign provenance, contract or independence check failed")
    if issues:
        return {"verdict": "INCONCLUSIVE", "issues": issues, "campaigns": results, "checks": matrix}

    for name, expected in first_contract.items():
        occurrences = [
            {"campaign": index, "role": role, "boot_id": result["boots"][role],
             "status": result["tests"][name][role]["status"]}
            for index, result in enumerate(results, start=1) for role in ROLES
        ]
        counts = Counter(obs["status"] for obs in occurrences)
        matrix[name] = {"expected": expected, "verdict": classify(counts),
                        "counts": dict(counts), "occurrences": occurrences}
    if any(event["status"] != "PASS" for r in results for event in r["events"]):
        issues.append("non-passing campaign events require review")
    statuses = {row["verdict"] for row in matrix.values()}
    if issues or "INCONCLUSIVE" in statuses:
        verdict = "INCONCLUSIVE"
    elif "INTERMITTENT" in statuses:
        verdict = "INTERMITTENT"
    elif "REPRODUCIBLE_FAILURE" in statuses:
        verdict = "REPRODUCIBLE_FAILURE"
    else:
        verdict = "ALL_PASSED"
    return {"verdict": verdict, "issues": issues, "campaigns": results, "checks": matrix}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, nargs="+")
    args = parser.parse_args()
    result = summarize(args.manifest)
    print(json.dumps(result, indent=2))
    return {"ALL_PASSED": 0, "REPRODUCIBLE_FAILURE": 1, "INTERMITTENT": 1,
            "INCONCLUSIVE": 2}[result["verdict"]]


if __name__ == "__main__":
    raise SystemExit(main())

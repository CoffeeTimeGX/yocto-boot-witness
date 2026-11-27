"""Validate a pair of Yocto/QEMU runs and render a portable evidence report."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from uuid import UUID


class InvalidEvidence(ValueError):
    pass


def object_at(value, label):
    if not isinstance(value, dict):
        raise InvalidEvidence(f"{label}: expected object")
    return value


def field(record, key):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise InvalidEvidence(f"missing or empty string: {key}")
    return value


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise InvalidEvidence(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def file_ref(root, ref, label, evidence=True):
    ref = object_at(ref, label)
    supplied = Path(field(ref, "path"))
    path = (root / supplied).resolve()
    if evidence and (supplied.is_absolute() or not path.is_relative_to(root)):
        raise InvalidEvidence(f"{label}: evidence path outside run directory")
    expected = field(ref, "sha256")
    if not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise InvalidEvidence(f"{label}: expected lowercase SHA-256")
    if not path.is_file() or path.stat().st_size == 0:
        raise InvalidEvidence(f"{label}: missing or empty file {supplied}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise InvalidEvidence(f"{label}: SHA-256 mismatch for {supplied}")
    return path


def inspect_run(root, role, run, expected):
    run = object_at(run, role)
    identity = {key: field(run, key) for key in ("agent_id", "run_id", "boot_id")}
    try:
        boot_id = UUID(identity["boot_id"])
        if not boot_id.int:
            raise ValueError()
        identity["boot_id"] = str(boot_id)
    except ValueError as exc:
        raise InvalidEvidence(f"{role}: invalid guest boot_id") from exc
    for key in ("machine", "image", "artifacts"):
        if run.get(key) != expected[key]:
            raise InvalidEvidence(f"{role}: observed {key} differs from build")
    launch = file_ref(root, run.get("launch"), f"{role}.launch")
    identity["launch"] = run["launch"]
    checked = {launch}
    values = object_at(run.get("tests"), f"{role}.tests")
    outcomes = {}
    for name, entry in values.items():
        row = object_at(entry, f"{role}.tests.{name}")
        status = field(row, "status")
        if status not in ("PASS", "FAIL", "SKIP", "BLOCKED", "INSTABLE", "NOT_RUN", "NA"):
            raise InvalidEvidence(f"{role}.{name}: unknown status {status}")
        observed = field(row, "observed")
        reason = field(row, "reason") if status not in ("PASS", "FAIL") else ""
        path = file_ref(root, row.get("evidence"), f"{role}.{name}.evidence")
        checked.add(path)
        outcomes[name] = {"status": status, "observed": observed, "reason": reason, "evidence": row["evidence"]}
    return identity, checked, outcomes


def file_identity(path):
    info = path.stat()
    if info.st_ino:
        return (info.st_dev, info.st_ino)
    return path


def combined_status(statuses):
    statuses = set(statuses)
    if "INSTABLE" in statuses:
        return "INSTABLE"
    if "FAIL" in statuses:
        return "FAIL"
    if statuses == {"PASS"}:
        return "PASS"
    if statuses == {"NA"}:
        return "NA"
    if statuses == {"NOT_RUN"}:
        return "NOT_RUN"
    return "BLOCKED"


def evaluate(manifest, root):
    result = {"verdict": "BLOCKED", "issues": [], "tests": {}}
    try:
        manifest = object_at(manifest, "manifest")
        if type(manifest.get("version")) is not int or manifest["version"] != 1:
            raise InvalidEvidence("unsupported manifest version")
        root = root.resolve()
        result["events"] = []
        events = manifest.get("events", [])
        if not isinstance(events, list):
            raise InvalidEvidence("events must be a list")
        for index, event in enumerate(events):
            event = object_at(event, f"events[{index}]")
            entry = {key: field(event, key) for key in ("stage", "status", "expected", "observed")}
            if entry["status"] not in ("PASS", "FAIL", "BLOCKED", "INSTABLE", "NOT_RUN", "NA"):
                raise InvalidEvidence(f"events[{index}]: unknown status")
            if entry["status"] not in ("PASS", "FAIL"):
                entry["reason"] = field(event, "reason")
            file_ref(root, event.get("evidence"), f"events[{index}].evidence")
            entry["evidence"] = event["evidence"]
            result["events"].append(entry)
        build = object_at(manifest.get("build"), "build")
        expected = {key: field(build, key) for key in ("machine", "image")}
        refs = object_at(build.get("artifacts"), "build.artifacts")
        if not {"disk", "rootfs", "initramfs", "bundle"}.intersection(refs):
            raise InvalidEvidence("declare the booted payload as disk, rootfs, initramfs or bundle")
        for name, ref in refs.items():
            if not name.strip():
                raise InvalidEvidence("empty artifact role")
            file_ref(root, ref, f"build.{name}", evidence=False)
        expected["artifacts"] = {name: ref["sha256"] for name, ref in refs.items()}
        result["build"] = expected
        tests = manifest.get("required_tests")
        if not isinstance(tests, list) or not tests or not all(isinstance(t, str) and t.strip() for t in tests):
            raise InvalidEvidence("required_tests must be a non-empty list of names")
        if len(tests) != len(set(tests)):
            raise InvalidEvidence("duplicate required test")
        expectations = object_at(manifest.get("expectations"), "expectations")
        if set(expectations) != set(tests):
            raise InvalidEvidence("expected one expectation per required test")
        for test in tests:
            field(expectations, test)
        runs = object_at(manifest.get("runs"), "runs")
        passes = {}
        for role in ("executor", "verifier"):
            try:
                passes[role] = inspect_run(root, role, runs.get(role), expected)
            except (OSError, ValueError, RuntimeError) as exc:
                result["issues"].append(f"{role}: {exc}")
        if len(passes) == 2:
            executor, verifier = passes["executor"], passes["verifier"]
            for key in ("agent_id", "run_id", "boot_id"):
                if executor[0][key] == verifier[0][key]:
                    result["issues"].append(f"executor and verifier share {key}")
            executor_files = {file_identity(path) for path in executor[1]}
            if any(file_identity(path) in executor_files for path in verifier[1]):
                result["issues"].append("executor and verifier share an evidence file")
        result["runs"] = {role: data[0] for role, data in passes.items()}
        for test in dict.fromkeys(tests + [name for data in passes.values() for name in data[2]]):
            pair = {}
            for role in ("executor", "verifier"):
                rows = passes[role][2] if role in passes else {}
                pair[role] = rows.get(test, {
                    "status": "NOT_RUN", "observed": "", "reason": "Aucun résultat vérifiable",
                    "evidence": None,
                })
            statuses = {row["status"] for row in pair.values()}
            verdict = "INSTABLE" if statuses == {"PASS", "FAIL"} else combined_status(statuses)
            if test not in expectations and "FAIL" in statuses:
                verdict = "FAIL"
            result["tests"][test] = {"verdict": verdict, "expected": expectations.get(test),
                                     "planned": test in expectations, **pair}
        if not result["issues"]:
            verdicts = [row["verdict"] for row in result["tests"].values()]
            if any(not row["planned"] for row in result["tests"].values()):
                verdicts.append("BLOCKED")
            verdicts.extend(event["status"] for event in result["events"])
            result["verdict"] = "FAIL" if "FAIL" in verdicts else combined_status(verdicts)
    except (OSError, ValueError, RuntimeError) as exc:
        result["issues"].append(str(exc))
        result["verdict"] = "BLOCKED"
    return result


def md(value):
    return " ".join(str(value).splitlines()).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", r"\|")


def markdown(result):
    lines = [f"# QEMU · {result['verdict']}", ""]
    if "build" in result:
        build = result["build"]
        lines += [f"Machine · {md(build['machine'])}", "", f"Image · {md(build['image'])}", ""]
    for issue in result["issues"]:
        lines.append("- " + md(issue))
    for event in result.get("events", []):
        details = [event["stage"], event["status"], event["expected"], event["observed"],
                   event.get("reason"), event["evidence"]["path"]]
        lines.append("- " + " · ".join(md(value) for value in details if value))
    if result["tests"]:
        lines += ["", "| Test | Attendu | Verdict | Exécuteur | Vérificateur |", "|---|---|---|---|---|"]
        for name, test in result["tests"].items():
            cells = [md(name), md(test["expected"] or "Hors plan"), test["verdict"]]
            for role in ("executor", "verifier"):
                row = test[role]
                details = [row["status"], row["observed"], row["reason"]]
                if row["evidence"]:
                    details.append(row["evidence"]["path"])
                cells.append(" · ".join(md(value) for value in details if value))
            lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--json", type=Path, help="save JSON report (default: stdout)")
    parser.add_argument("--markdown", type=Path, help="save Markdown summary")
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text("utf-8"), object_pairs_hook=unique_object)
        result = evaluate(manifest, args.manifest.resolve().parent)
    except (OSError, ValueError, RuntimeError) as exc:
        result = {"verdict": "BLOCKED", "issues": [str(exc)], "tests": {}}
    encoded = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    try:
        # Reports are new files so generating a summary cannot overwrite evidence.
        outputs = [path.resolve() for path in (args.json, args.markdown) if path]
        if len(set(outputs)) != len(outputs) or any(path.exists() for path in outputs):
            raise ValueError("choose unused, distinct output paths")
        if args.json:
            with args.json.open("x", encoding="utf-8") as stream:
                stream.write(encoded)
        else:
            print(encoded, end="")
        if args.markdown:
            with args.markdown.open("x", encoding="utf-8") as stream:
                stream.write(markdown(result))
    except (OSError, ValueError, RuntimeError) as exc:
        print(exc, file=sys.stderr)
        return 2
    return {"PASS": 0, "FAIL": 1, "INSTABLE": 1}.get(result["verdict"], 2)


if __name__ == "__main__":
    raise SystemExit(main())

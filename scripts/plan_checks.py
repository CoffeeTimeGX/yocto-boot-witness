"""Suggest Yocto checks from scoped Git inventories and explicit domains."""
import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1] / "references" / "catalog.json"
IDENTIFIER = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]*")
STATUS = re.compile(r"[AMDTU?]|[RC](?:100|0[0-9]{2}|[0-9]{1,2})")


def distinct(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = value
    return result


def load(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        return json.load(stream, object_pairs_hook=distinct)


def assignments(items):
    pairs = []
    for item in items:
        key, sep, value = item.partition("=")
        if not sep or not IDENTIFIER.fullmatch(key) or not value.strip():
            raise ValueError(f"expected NAME=value: {item!r}")
        pairs.append((key, value))
    return distinct(pairs)


def git_path(row, key):
    path = row.get(key)
    if not isinstance(path, str) or not path or path.startswith("/") or "\x00" in path:
        raise ValueError(f"invalid Git path in {key}: {path!r}")
    if any(part in (".", "..", "") for part in path.split("/")):
        raise ValueError(f"expected normalized Git path: {path!r}")
    return path


def path_domains(path, domains):
    name = path.rsplit("/", 1)[-1]
    return sorted(domain for domain, spec in domains.items()
                  if any(fnmatch.fnmatchcase(path if "/" in pattern else name, pattern)
                         for pattern in spec["patterns"]))


def plan(catalog, inventories, requested, contracts):
    domains = catalog["domains"]
    requested = set(requested)
    unknown = requested - domains.keys()
    if unknown:
        raise ValueError(f"unknown domains {sorted(unknown)}; choose from {', '.join(sorted(domains))}")
    checks = {}
    for domain, spec in domains.items():
        for entry in spec["checks"]:
            check_id = entry["id"]
            if check_id in checks or check_id in contracts:
                raise ValueError(f"check ID collision: {check_id}")
            checks[check_id] = (domain, entry)

    paths = []
    origins = {}
    unresolved = []
    changes_by_layer = {}
    for layer, inventory in sorted(inventories.items()):
        if not isinstance(inventory, dict) or not isinstance(inventory.get("changes"), list):
            raise ValueError(f"{layer}: inventory requires changes array")
        base = inventory.get("base")
        if not isinstance(base, str) or not base.strip():
            raise ValueError(f"{layer}: missing inventory base")
        changes_by_layer[layer] = base
        for row in inventory["changes"]:
            if not isinstance(row, dict) or not isinstance(row.get("status"), str) or not STATUS.fullmatch(row["status"]):
                raise ValueError(f"{layer}: unknown Git status in {row!r}")
            status = row["status"]
            current = git_path(row, "path")
            names = {"path": current}
            if status.startswith(("R", "C")):
                names["previous_path"] = git_path(row, "previous_path")
            coverage = {}
            for key, name in names.items():
                matched = path_domains(name, domains)
                coverage[key] = matched
                origin = {"layer": layer, "path": name, "side": key, "status": status}
                if not matched:
                    unresolved.append(origin)
                for domain in matched:
                    origins.setdefault(domain, []).append(origin)
            paths.append({"layer": layer, "status": status, **names, "inferred": coverage})

    active = requested | origins.keys()
    if paths or requested or contracts:
        active.add("baseline")
    selected = []
    for check_id, (domain, entry) in checks.items():
        if domain in active or (domain == "lifecycle" and any(p["status"][0] in "DR" for p in paths)):
            selected.append({"domain": domain, **entry})
    return {
        "version": 1, "bases": changes_by_layer, "paths": paths,
        "explicit_domains": sorted(requested), "domain_sources": origins,
        "suggested_checks": sorted(selected, key=lambda c: (c["priority"], c["id"])),
        "contract_expectations": contracts, "unclassified_paths": unresolved,
        "needs_behavior_contract": not bool(contracts),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", action="append", required=True, metavar="LAYER=FILE")
    parser.add_argument("--domain", action="append", default=[], metavar="DOMAIN")
    parser.add_argument("--contract", action="append", default=[], metavar="ID=EXPECTED")
    parser.add_argument("--output", type=Path, help="create a new plan file (default: stdout)")
    args = parser.parse_args()
    try:
        inventories = {label: load(path) for label, path in assignments(args.inventory).items()}
        result = plan(load(CATALOG), inventories, args.domain, assignments(args.contract))
        encoded = json.dumps(result, ensure_ascii=True, indent=2) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(encoded)
        else:
            sys.stdout.write(encoded)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()

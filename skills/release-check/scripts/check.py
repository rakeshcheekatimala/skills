#!/usr/bin/env python3
"""Validate recorded checks against a trusted plan. Never execute project code."""
import argparse
import json
from pathlib import Path
import re
import sys


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def read_text(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected a regular file")
    if path.stat().st_size > 2_000_000:
        raise ValueError("use summaries under 2 MB")
    return path.read_text(encoding="utf-8")


def load(path, field, scope):
    data = json.loads(read_text(path), object_pairs_hook=unique_keys)
    if not isinstance(data, dict) or set(data) != {"candidate", "run", "scope", field}:
        raise ValueError(f"expected candidate, run, scope and {field}")
    for key in ("candidate", "run"):
        if not isinstance(data[key], str) or not data[key].strip():
            raise ValueError(f"missing {key} identity")
    if data["scope"] != scope or not isinstance(data[field], dict):
        raise ValueError(f"expected scope {scope} and a {field} object")
    return data


def valid_id(key):
    # Prefix evidence filenames to avoid reserved Windows device names.
    return re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", key) is not None


def requirement(value):
    if value in ("suite", "command", "manual"):
        return value, 1
    if isinstance(value, dict) and set(value) == {"kind", "minimum_passed"}:
        minimum = value["minimum_passed"]
        if value["kind"] == "suite" and type(minimum) is int and minimum > 0:
            return "suite", minimum
    raise ValueError("invalid requirement")


def classify(row, kind, minimum=1):
    if not isinstance(row, dict):
        return "invalid result"
    if row.get("status") == "fail":
        return "fail"
    if row.get("status") not in ("pass", "blocked"):
        return "invalid status"
    fields = {"status", "fresh"}
    if kind in ("suite", "command"):
        fields.add("exit_code")
        if type(row.get("exit_code")) is int and row["exit_code"] != 0:
            return "fail"
    if kind == "suite":
        counts = {"passed", "failed", "skipped", "retried"}
        fields.update(counts)
        if type(row.get("failed")) is int and row["failed"] > 0:
            return "fail"
    if row["status"] == "blocked":
        return "blocked"
    if set(row) != fields or row["fresh"] is not True:
        return "unexpected fields or stale result"
    if "exit_code" in fields and type(row["exit_code"]) is not int:
        return "invalid exit code"
    if kind == "suite":
        if any(type(row[k]) is not int or row[k] < 0 for k in counts):
            return "invalid counts"
        if not row["passed"] or row["skipped"] or row["retried"]:
            return "empty, skipped or retried suite"
        if row["passed"] < minimum:
            return f"expected at least {minimum} passed, got {row['passed']}"
    return "pass"


def check(plan_path, report_path, scope):
    plan = load(plan_path, "required", scope)
    report = load(report_path, "results", scope)
    if any(plan[k] != report[k] for k in ("candidate", "run")):
        raise ValueError("candidate or run mismatch")
    required, results = plan["required"], report["results"]
    if not required or any(not valid_id(k) for k in required):
        raise ValueError("invalid or empty requirement map")
    required = {key: requirement(value) for key, value in required.items()}
    failed, gaps = [], []
    for key in sorted(set(required) | set(results)):
        if key not in required:
            target = failed if classify(results[key], None) == "fail" else gaps
            target.append("unplanned result")
            continue
        status = classify(results.get(key), *required[key])
        if status == "fail":
            failed.append(key)
        elif status != "pass":
            gaps.append(f"{key} ({status})")
        else:
            try:
                text = read_text(report_path.parent / f"evidence-{key}.txt")
                if not text.strip():
                    gaps.append(f"{key} (blank evidence)")
            except (OSError, ValueError):
                gaps.append(f"{key} (missing or unreadable evidence)")
    if failed or gaps:
        label = "FAIL" if failed else "BLOCKED"
        print(f"{label} | {scope} | failed {', '.join(failed) or 'none'} | gaps {', '.join(gaps) or 'none'}")
        return 1 if failed else 2
    label = "PASS" if scope == "release" else "FOCUSED"
    print(f"{label} | {scope} | {len(required)} recorded checks | report structure only")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--expected-scope", choices=("release", "quick", "pr"), default="release")
    args = parser.parse_args()
    try:
        return check(args.plan, args.report, args.expected_scope)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"BLOCKED | {args.expected_scope} | {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

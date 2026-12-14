"""Evaluate unfiltered Trivy JSON reports without suppressing findings."""

import argparse
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def load_json(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    require(isinstance(data, dict), f"{path}: expected a JSON object")
    return data


def load_policy(policy, today):
    require(policy.get("schema_version") == 1, "Invalid policy schema")
    entries = policy.get("exceptions")
    require(isinstance(entries, list), "Missing exceptions list")
    decisions = {}
    for entry in entries:
        require(isinstance(entry, dict), "Invalid exception")
        kind = entry.get("type")
        cve = entry.get("vulnerability_id")
        state = entry.get("review_status")
        require(kind == "debian" and nonempty(cve), "Invalid exception scope")
        require(state in ("pending", "approved"), f"{cve}: invalid review status")
        decision = "pending review"
        if state == "approved":
            require(nonempty(entry.get("approved_by")), f"{cve}: missing reviewer")
            require(
                nonempty(entry.get("justification")), f"{cve}: missing justification"
            )
            approved_on = date.fromisoformat(entry["approved_on"])
            expires_on = date.fromisoformat(entry["expires_on"])
            require(approved_on <= today, f"{cve}: future approval")
            require(
                0 < (expires_on - approved_on).days <= 30,
                f"{cve}: validity must be between 1 and 30 days",
            )
            decision = "approved" if today < expires_on else "expired"
        packages = entry.get("packages")
        require(isinstance(packages, list) and packages, f"{cve}: missing packages")
        for package in packages:
            require(isinstance(package, dict), f"{cve}: invalid package")
            name = package.get("package")
            version = package.get("installed_version")
            status = package.get("status")
            require(
                nonempty(name)
                and nonempty(version)
                and status in ("affected", "fix_deferred"),
                f"{cve}: invalid package scope",
            )
            key = (kind, cve, name, version, status)
            require(key not in decisions, f"{cve}: duplicate exception")
            decisions[key] = decision
    return decisions


def collection(result, name):
    values = result.get(name)
    if values is None:
        return []
    require(isinstance(values, list), f"Invalid {name} collection")
    return values


def evaluate(report, decisions, label):
    require(report.get("SchemaVersion") == 2, f"{label}: invalid report schema")
    results = report.get("Results")
    require(isinstance(results, list) and results, f"{label}: missing scan results")
    require(all(isinstance(result, dict) for result in results), "Invalid result")
    require(
        any(r.get("Class") == "os-pkgs" and r.get("Type") == "debian" for r in results),
        f"{label}: missing Debian OS scan result",
    )
    blocked = allowed = 0
    for result in results:
        kind = result.get("Type")
        secrets = collection(result, "Secrets")
        if secrets:
            blocked += len(secrets)
            # Never print potential secret material.
            print(f"BLOCK {label}: {len(secrets)} secret finding(s)")
        for vuln in collection(result, "Vulnerabilities"):
            require(isinstance(vuln, dict), "Invalid vulnerability record")
            severity = vuln.get("Severity")
            require(
                severity in ("UNKNOWN", "LOW", "MEDIUM", "HIGH", "CRITICAL"),
                "Missing or invalid severity",
            )
            if severity not in ("HIGH", "CRITICAL"):
                continue
            cve, name, version = (
                vuln.get(field)
                for field in ("VulnerabilityID", "PkgName", "InstalledVersion")
            )
            require(
                all(nonempty(v) for v in (cve, name, version)),
                "Incomplete vulnerability record",
            )
            fixed = vuln.get("FixedVersion") or ""
            require(isinstance(fixed, str), "Invalid FixedVersion")
            status = vuln.get("Status")
            key = (kind, cve, name, version, status)
            if severity == "CRITICAL":
                decision = "critical severity"
            elif fixed.strip() or status == "fixed":
                decision = "fix available"
            elif status not in ("affected", "fix_deferred"):
                decision = "unrecognized or missing unfixed status"
            else:
                decision = decisions.get(key, "no matching exception")
            finding = f"{label}: {severity} {cve} {kind}/{name}@{version}"
            if decision == "approved":
                allowed += 1
                print(f"ALLOW {finding} (temporary exception)")
            else:
                blocked += 1
                print(f"BLOCK {finding} ({decision})")
    print(f"{label}: {blocked} blocking findings; {allowed} accepted temporarily")
    return blocked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", required=True)
    parser.add_argument("reports", nargs="+")
    args = parser.parse_args()
    try:
        today = datetime.now(timezone.utc).date()
        decisions = load_policy(load_json(args.policy), today)
        blocked = sum(
            evaluate(load_json(path), decisions, path) for path in args.reports
        )
        return int(blocked > 0)
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"Security gate error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

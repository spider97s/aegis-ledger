import contextlib
import io
import unittest
from datetime import date

from trivy_gate import evaluate, load_policy


class GateTests(unittest.TestCase):
    today = date(2026, 12, 14)

    def setUp(self):
        self.finding = {
            "Severity": "HIGH",
            "Status": "affected",
            "VulnerabilityID": "CVE-test",
            "PkgName": "example",
            "InstalledVersion": "1.0",
            "FixedVersion": "",
        }
        self.entry = {
            "type": "debian",
            "vulnerability_id": "CVE-test",
            "packages": [
                {"package": "example", "installed_version": "1.0", "status": "affected"}
            ],
            "review_status": "approved",
            "approved_by": "reviewer",
            "justification": "Example used only in the unit test.",
            "approved_on": "2026-12-01",
            "expires_on": "2026-12-31",
        }

    def evaluate(self, vulnerabilities=None, secrets=None):
        decisions = load_policy(
            {"schema_version": 1, "exceptions": [self.entry]}, self.today
        )
        report = {
            "SchemaVersion": 2,
            "Results": [
                {
                    "Type": "debian",
                    "Class": "os-pkgs",
                    "Vulnerabilities": vulnerabilities or [],
                },
                {"Class": "secret", "Secrets": secrets or []},
            ],
        }
        with contextlib.redirect_stdout(io.StringIO()):
            return evaluate(report, decisions, "test")

    def test_approved(self):
        self.assertEqual(self.evaluate([self.finding]), 0)

    def test_pending(self):
        self.entry["review_status"] = "pending"
        self.assertEqual(self.evaluate([self.finding]), 1)

    def test_expired(self):
        self.entry["expires_on"] = "2026-12-14"
        self.assertEqual(self.evaluate([self.finding]), 1)

    def test_fix_available(self):
        self.finding["FixedVersion"] = "1.1"
        self.assertEqual(self.evaluate([self.finding]), 1)

    def test_fixed_status(self):
        self.finding["Status"] = "fixed"
        self.assertEqual(self.evaluate([self.finding]), 1)

    def test_critical(self):
        self.finding["Severity"] = "CRITICAL"
        self.assertEqual(self.evaluate([self.finding]), 1)

    def test_new_cve(self):
        self.finding["VulnerabilityID"] = "CVE-new"
        self.assertEqual(self.evaluate([self.finding]), 1)

    def test_new_package_version(self):
        self.finding["InstalledVersion"] = "2.0"
        self.assertEqual(self.evaluate([self.finding]), 1)

    def test_secret(self):
        self.assertEqual(self.evaluate(secrets=[{"RuleID": "test"}]), 1)

    def test_unknown_status(self):
        self.finding.pop("Status")
        self.assertEqual(self.evaluate([self.finding]), 1)

    def test_clean(self):
        self.assertEqual(self.evaluate(), 0)

    def test_medium(self):
        self.finding["Severity"] = "MEDIUM"
        self.assertEqual(self.evaluate([self.finding]), 0)

    def test_invalid_policy(self):
        self.entry["justification"] = ""
        with self.assertRaises(ValueError):
            self.evaluate([self.finding])

    def test_missing_results(self):
        with self.assertRaises(ValueError):
            evaluate({"SchemaVersion": 2, "Results": []}, {}, "test")


if __name__ == "__main__":
    unittest.main()

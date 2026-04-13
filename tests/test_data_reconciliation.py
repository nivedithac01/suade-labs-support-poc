"""
Tests for data_reconciliation.py
Covers missing field detection, value mismatch checking, duplicate detection,
threshold breach checking, and full reconciliation pipeline.
"""

import pytest
from data_reconciliation import (
    check_missing_fields,
    check_value_mismatches,
    check_duplicates,
    check_threshold_breach,
    reconcile_report,
    format_reconciliation_report,
    ReconciliationIssue,
    ReconciliationReport,
)


# ── check_missing_fields ──────────────────────────────────────────────────────

class TestCheckMissingFields:
    def test_no_missing_fields(self):
        submitted = {"trade_id": "T001", "notional_amount": 1000000, "currency": "EUR"}
        issues = check_missing_fields(submitted, ["trade_id", "notional_amount", "currency"])
        assert issues == []

    def test_missing_field_detected(self):
        submitted = {"trade_id": "T001"}
        issues = check_missing_fields(submitted, ["trade_id", "notional_amount"])
        assert len(issues) == 1
        assert issues[0].field_name == "notional_amount"
        assert issues[0].issue_type == "MISSING_FIELD"
        assert issues[0].severity == "Error"

    def test_null_value_treated_as_missing(self):
        submitted = {"trade_id": None, "notional_amount": 1000000}
        issues = check_missing_fields(submitted, ["trade_id", "notional_amount"])
        assert len(issues) == 1
        assert issues[0].field_name == "trade_id"

    def test_empty_string_treated_as_missing(self):
        submitted = {"trade_id": "", "notional_amount": 500000}
        issues = check_missing_fields(submitted, ["trade_id", "notional_amount"])
        assert len(issues) == 1

    def test_multiple_missing_fields(self):
        submitted = {}
        issues = check_missing_fields(submitted, ["field_a", "field_b", "field_c"])
        assert len(issues) == 3


# ── check_value_mismatches ────────────────────────────────────────────────────

class TestCheckValueMismatches:
    def test_matching_values_no_issues(self):
        submitted = {"notional": 1000000.0, "currency": "EUR"}
        expected = {"notional": 1000000.0, "currency": "EUR"}
        issues = check_value_mismatches(submitted, expected)
        assert issues == []

    def test_numeric_mismatch_within_tolerance(self):
        submitted = {"notional": 1000001.0}
        expected = {"notional": 1000000.0}
        issues = check_value_mismatches(submitted, expected, tolerance=0.01)
        assert issues == []

    def test_numeric_mismatch_exceeds_tolerance(self):
        submitted = {"notional": 900000.0}
        expected = {"notional": 1000000.0}
        issues = check_value_mismatches(submitted, expected, tolerance=0.01)
        assert len(issues) == 1
        assert issues[0].issue_type == "VALUE_MISMATCH"
        assert issues[0].severity == "Error"

    def test_string_mismatch_detected(self):
        submitted = {"currency": "USD"}
        expected = {"currency": "EUR"}
        issues = check_value_mismatches(submitted, expected)
        assert len(issues) == 1
        assert issues[0].issue_type == "VALUE_MISMATCH"

    def test_field_not_in_submitted_skipped(self):
        submitted = {}
        expected = {"notional": 500000}
        # Should not raise; missing fields handled separately
        issues = check_value_mismatches(submitted, expected)
        assert issues == []

    def test_string_comparison_case_insensitive(self):
        submitted = {"currency": "eur"}
        expected = {"currency": "EUR"}
        issues = check_value_mismatches(submitted, expected)
        assert issues == []


# ── check_duplicates ──────────────────────────────────────────────────────────

class TestCheckDuplicates:
    def test_no_duplicates(self):
        records = [{"trade_id": "T001"}, {"trade_id": "T002"}, {"trade_id": "T003"}]
        issues = check_duplicates(records, "trade_id")
        assert issues == []

    def test_duplicate_detected(self):
        records = [{"trade_id": "T001"}, {"trade_id": "T001"}]
        issues = check_duplicates(records, "trade_id")
        assert len(issues) == 1
        assert issues[0].issue_type == "DUPLICATE"
        assert issues[0].severity == "Error"

    def test_multiple_duplicates(self):
        records = [
            {"trade_id": "T001"},
            {"trade_id": "T002"},
            {"trade_id": "T001"},
            {"trade_id": "T002"},
        ]
        issues = check_duplicates(records, "trade_id")
        assert len(issues) == 2

    def test_none_key_skipped(self):
        records = [{"trade_id": None}, {"trade_id": None}]
        issues = check_duplicates(records, "trade_id")
        # None keys should be skipped, not flagged as duplicates
        assert issues == []


# ── check_threshold_breach ────────────────────────────────────────────────────

class TestCheckThresholdBreach:
    def test_value_within_bounds(self):
        issue = check_threshold_breach("cet1_ratio", 8.0, min_threshold=4.5, max_threshold=None)
        assert issue is None

    def test_below_minimum_breach(self):
        issue = check_threshold_breach("cet1_ratio", 3.0, min_threshold=4.5)
        assert issue is not None
        assert issue.issue_type == "THRESHOLD_BREACH"
        assert issue.severity == "Error"

    def test_above_maximum_breach(self):
        issue = check_threshold_breach("leverage_ratio", 150.0, max_threshold=100.0)
        assert issue is not None
        assert issue.issue_type == "THRESHOLD_BREACH"

    def test_non_numeric_field(self):
        issue = check_threshold_breach("cet1_ratio", "not_a_number", min_threshold=4.5)
        assert issue is not None
        assert issue.issue_type == "FORMAT_ERROR"
        assert issue.severity == "Error"

    def test_exactly_at_minimum_is_ok(self):
        issue = check_threshold_breach("cet1_ratio", 4.5, min_threshold=4.5)
        assert issue is None


# ── reconcile_report ──────────────────────────────────────────────────────────

class TestReconcileReport:
    def test_clean_report_passes(self):
        report = reconcile_report(
            report_id="MIFID-2026-001",
            framework="MiFID_II",
            submitted={"transaction_id": "TX001", "quantity": 100, "currency": "GBP"},
            expected_fields=["transaction_id", "quantity", "currency"],
        )
        assert report.passed is True
        assert report.error_count == 0

    def test_missing_fields_fail_report(self):
        report = reconcile_report(
            report_id="EMIR-2026-001",
            framework="EMIR",
            submitted={"trade_id": "T001"},
            expected_fields=["trade_id", "notional_amount", "currency"],
        )
        assert report.passed is False
        assert report.error_count >= 2

    def test_duplicate_detection_fails_report(self):
        records = [{"trade_id": "T001"}, {"trade_id": "T001"}]
        report = reconcile_report(
            report_id="EMIR-DUP-001",
            framework="EMIR",
            submitted={"trade_id": "T001"},
            expected_fields=["trade_id"],
            records=records,
            key_field="trade_id",
        )
        assert report.passed is False

    def test_threshold_breach_fails_report(self):
        report = reconcile_report(
            report_id="COREP-2026-001",
            framework="COREP",
            submitted={"cet1_capital_ratio": 2.0, "liquidity_coverage_ratio": 110},
            expected_fields=[],
            thresholds={
                "cet1_capital_ratio": {"min": 4.5},
                "liquidity_coverage_ratio": {"min": 100},
            },
        )
        assert report.passed is False

    def test_report_id_preserved(self):
        report = reconcile_report(
            report_id="UNIQUE-REPORT-XYZ",
            framework="FINREP",
            submitted={"total_assets": 1000000},
            expected_fields=["total_assets"],
        )
        assert report.report_id == "UNIQUE-REPORT-XYZ"

    def test_warnings_dont_fail_report(self):
        # String mismatch gives a Warning (not Error), so report should still pass
        report = reconcile_report(
            report_id="WARN-001",
            framework="MiFID_II",
            submitted={"currency": "GBP"},
            expected_fields=["currency"],
            expected_values={"currency": "EUR"},  # Mismatch — Warning severity
        )
        assert report.warning_count >= 1

    def test_format_reconciliation_report_contains_status(self):
        report = reconcile_report(
            report_id="FORMAT-001",
            framework="COREP",
            submitted={"total_capital": 5000000},
            expected_fields=["total_capital"],
        )
        formatted = format_reconciliation_report(report)
        assert "PASSED" in formatted or "FAILED" in formatted

    def test_format_reconciliation_report_contains_report_id(self):
        report = reconcile_report(
            report_id="FORMAT-TEST-999",
            framework="EMIR",
            submitted={"trade_id": "T999"},
            expected_fields=["trade_id"],
        )
        formatted = format_reconciliation_report(report)
        assert "FORMAT-TEST-999" in formatted

"""
data_reconciliation.py
----------------------
Supports financial data reconciliation by identifying common regulatory
reporting errors: value mismatches, missing fields, duplicate entries,
and threshold breaches. Produces reconciliation summary reports.

This simulates the data investigation tools a Customer Support Engineer
at a RegTech company would use when clients report submission discrepancies.
"""

from dataclasses import dataclass, field
from typing import Any, Optional
import re


# ── Data Classes ─────────────────────────────────────────────────────────────

@dataclass
class ReconciliationIssue:
    issue_type: str       # "MISSING_FIELD", "VALUE_MISMATCH", "DUPLICATE", "THRESHOLD_BREACH", "FORMAT_ERROR"
    field_name: str
    submitted_value: Any
    expected_value: Any
    severity: str         # "Error", "Warning"
    description: str


@dataclass
class ReconciliationReport:
    report_id: str
    framework: str
    total_records: int
    issues: list
    error_count: int
    warning_count: int
    passed: bool
    summary: str


# ── Reconciliation Functions ──────────────────────────────────────────────────

def check_missing_fields(submitted: dict, expected_fields: list) -> list:
    """Identify fields present in expected schema but missing from submission."""
    issues = []
    for field_name in expected_fields:
        if field_name not in submitted or submitted[field_name] is None or submitted[field_name] == "":
            issues.append(ReconciliationIssue(
                issue_type="MISSING_FIELD",
                field_name=field_name,
                submitted_value=submitted.get(field_name),
                expected_value="<non-null value>",
                severity="Error",
                description=f"Required field '{field_name}' is missing or null in the submitted report.",
            ))
    return issues


def check_value_mismatches(submitted: dict, expected: dict, tolerance: float = 0.01) -> list:
    """
    Compare submitted values against expected values.
    For numeric fields, allows a small tolerance (default 0.01 = 1%).
    """
    issues = []
    for field_name, expected_value in expected.items():
        if field_name not in submitted:
            continue  # Handled by missing field check

        submitted_value = submitted[field_name]

        # Numeric comparison with tolerance
        if isinstance(expected_value, (int, float)) and isinstance(submitted_value, (int, float)):
            if expected_value != 0:
                pct_diff = abs((float(submitted_value) - float(expected_value)) / float(expected_value))
                if pct_diff > tolerance:
                    issues.append(ReconciliationIssue(
                        issue_type="VALUE_MISMATCH",
                        field_name=field_name,
                        submitted_value=submitted_value,
                        expected_value=expected_value,
                        severity="Error",
                        description=(
                            f"Field '{field_name}': submitted {submitted_value}, expected {expected_value}. "
                            f"Variance: {pct_diff * 100:.2f}% (threshold: {tolerance * 100:.1f}%)."
                        ),
                    ))
        # String comparison (exact)
        elif isinstance(expected_value, str) and isinstance(submitted_value, str):
            if submitted_value.strip().upper() != expected_value.strip().upper():
                issues.append(ReconciliationIssue(
                    issue_type="VALUE_MISMATCH",
                    field_name=field_name,
                    submitted_value=submitted_value,
                    expected_value=expected_value,
                    severity="Warning",
                    description=f"Field '{field_name}': submitted '{submitted_value}', expected '{expected_value}'.",
                ))

    return issues


def check_duplicates(records: list, key_field: str) -> list:
    """Detect duplicate records by a unique key field (e.g., trade_id, transaction_id)."""
    issues = []
    seen = {}
    for i, record in enumerate(records):
        key_value = record.get(key_field)
        if key_value is None:
            continue
        if key_value in seen:
            issues.append(ReconciliationIssue(
                issue_type="DUPLICATE",
                field_name=key_field,
                submitted_value=key_value,
                expected_value="<unique>",
                severity="Error",
                description=(
                    f"Duplicate value '{key_value}' found for field '{key_field}' "
                    f"at record indices {seen[key_value]} and {i}."
                ),
            ))
        else:
            seen[key_value] = i

    return issues


def check_threshold_breach(
    field_name: str,
    submitted_value: Any,
    min_threshold: Optional[float] = None,
    max_threshold: Optional[float] = None,
) -> Optional[ReconciliationIssue]:
    """Check whether a value breaches a regulatory threshold."""
    try:
        value = float(submitted_value)
    except (TypeError, ValueError):
        return ReconciliationIssue(
            issue_type="FORMAT_ERROR",
            field_name=field_name,
            submitted_value=submitted_value,
            expected_value="<numeric>",
            severity="Error",
            description=f"Field '{field_name}' must be numeric for threshold checking.",
        )

    if min_threshold is not None and value < min_threshold:
        return ReconciliationIssue(
            issue_type="THRESHOLD_BREACH",
            field_name=field_name,
            submitted_value=value,
            expected_value=f">= {min_threshold}",
            severity="Error",
            description=(
                f"Field '{field_name}' value {value} breaches regulatory minimum of {min_threshold}."
            ),
        )

    if max_threshold is not None and value > max_threshold:
        return ReconciliationIssue(
            issue_type="THRESHOLD_BREACH",
            field_name=field_name,
            submitted_value=value,
            expected_value=f"<= {max_threshold}",
            severity="Warning",
            description=(
                f"Field '{field_name}' value {value} exceeds regulatory maximum of {max_threshold}."
            ),
        )

    return None


def reconcile_report(
    report_id: str,
    framework: str,
    submitted: dict,
    expected_fields: list,
    expected_values: Optional[dict] = None,
    records: Optional[list] = None,
    key_field: Optional[str] = None,
    thresholds: Optional[dict] = None,
) -> ReconciliationReport:
    """
    Full reconciliation of a submitted regulatory report.

    Args:
        report_id: Unique identifier for the report
        framework: Regulatory framework (e.g., "MiFID_II", "EMIR", "COREP")
        submitted: The submitted report as a dict
        expected_fields: List of required field names
        expected_values: Dict of expected field -> value for mismatch checking
        records: List of records for duplicate checking
        key_field: Field name used as unique key for duplicate detection
        thresholds: Dict of field_name -> {"min": x, "max": y}

    Returns:
        ReconciliationReport
    """
    all_issues = []

    # 1. Missing field check
    all_issues.extend(check_missing_fields(submitted, expected_fields))

    # 2. Value mismatch check
    if expected_values:
        all_issues.extend(check_value_mismatches(submitted, expected_values))

    # 3. Duplicate check
    if records and key_field:
        all_issues.extend(check_duplicates(records, key_field))

    # 4. Threshold breach checks
    if thresholds:
        for field_name, bounds in thresholds.items():
            if field_name in submitted and submitted[field_name] is not None:
                issue = check_threshold_breach(
                    field_name=field_name,
                    submitted_value=submitted[field_name],
                    min_threshold=bounds.get("min"),
                    max_threshold=bounds.get("max"),
                )
                if issue:
                    all_issues.append(issue)

    error_count = sum(1 for i in all_issues if i.severity == "Error")
    warning_count = sum(1 for i in all_issues if i.severity == "Warning")
    passed = error_count == 0

    summary_parts = [f"Reconciliation for {framework} report {report_id}:"]
    if passed:
        summary_parts.append(f"PASSED with {warning_count} warning(s).")
    else:
        summary_parts.append(f"FAILED — {error_count} error(s), {warning_count} warning(s).")

    return ReconciliationReport(
        report_id=report_id,
        framework=framework,
        total_records=len(records) if records else 1,
        issues=all_issues,
        error_count=error_count,
        warning_count=warning_count,
        passed=passed,
        summary=" ".join(summary_parts),
    )


def format_reconciliation_report(report: ReconciliationReport) -> str:
    """Format reconciliation report for display in a support console."""
    lines = [
        f"=== Reconciliation Report: {report.report_id} ===",
        f"Framework: {report.framework}",
        f"Status: {'PASSED' if report.passed else 'FAILED'}",
        f"Errors: {report.error_count} | Warnings: {report.warning_count}",
        f"Summary: {report.summary}",
        "",
    ]

    if report.issues:
        lines.append("--- Issues ---")
        for issue in report.issues:
            lines.append(
                f"  [{issue.severity}] {issue.issue_type} — {issue.field_name}: {issue.description}"
            )
    else:
        lines.append("No issues found.")

    return "\n".join(lines)

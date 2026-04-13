"""
regulatory_validator.py
-----------------------
Validates regulatory report fields against MiFID II, EMIR, COREP, and FINREP schemas.
Simulates the kind of validation tooling a Customer Support Engineer at a RegTech
company would build to diagnose client report submission errors.
"""

import re
from datetime import date, timedelta
from typing import Any

# ── Schema Definitions ──────────────────────────────────────────────────────

MIFID_II_REQUIRED_FIELDS = [
    "transaction_id",
    "reporting_entity_lei",
    "instrument_isin",
    "trade_date",
    "transaction_type",
    "quantity",
    "price",
    "currency",
    "counterparty_lei",
]

EMIR_REQUIRED_FIELDS = [
    "trade_id",
    "reporting_counterparty_lei",
    "other_counterparty_lei",
    "contract_type",
    "notional_amount",
    "notional_currency",
    "maturity_date",
    "trade_date",
    "asset_class",
]

COREP_REQUIRED_FIELDS = [
    "reporting_entity_lei",
    "reporting_period",
    "cet1_capital",
    "tier1_capital",
    "total_capital",
    "risk_weighted_assets",
    "leverage_ratio",
    "liquidity_coverage_ratio",
]

FINREP_REQUIRED_FIELDS = [
    "reporting_entity_lei",
    "reporting_period",
    "total_assets",
    "total_liabilities",
    "equity",
    "net_interest_income",
    "operating_profit",
]

FRAMEWORK_SCHEMAS = {
    "MiFID_II": MIFID_II_REQUIRED_FIELDS,
    "EMIR": EMIR_REQUIRED_FIELDS,
    "COREP": COREP_REQUIRED_FIELDS,
    "FINREP": FINREP_REQUIRED_FIELDS,
}

LEI_PATTERN = re.compile(r"^[A-Z0-9]{18}[0-9]{2}$")
ISIN_PATTERN = re.compile(r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$")
ISO_CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")


# ── Validation Functions ─────────────────────────────────────────────────────

def validate_lei(lei: str) -> bool:
    """Validate Legal Entity Identifier (LEI) format: 18 alphanumeric + 2 digits."""
    if not isinstance(lei, str):
        return False
    return bool(LEI_PATTERN.match(lei.strip().upper()))


def validate_isin(isin: str) -> bool:
    """Validate ISIN format: 2 uppercase letters + 9 alphanumeric + 1 check digit."""
    if not isinstance(isin, str):
        return False
    return bool(ISIN_PATTERN.match(isin.strip().upper()))


def validate_currency(currency: str) -> bool:
    """Validate ISO 4217 currency code format."""
    if not isinstance(currency, str):
        return False
    return bool(ISO_CURRENCY_PATTERN.match(currency.strip().upper()))


def validate_required_fields(report: dict, framework: str) -> dict:
    """
    Check that all required fields for the given regulatory framework are present.

    Returns:
        dict with keys: 'valid' (bool), 'missing_fields' (list), 'framework' (str)
    """
    if framework not in FRAMEWORK_SCHEMAS:
        return {
            "valid": False,
            "missing_fields": [],
            "error": f"Unknown framework: {framework}. Supported: {list(FRAMEWORK_SCHEMAS.keys())}",
            "framework": framework,
        }

    required = FRAMEWORK_SCHEMAS[framework]
    missing = [field for field in required if field not in report or report[field] is None]

    return {
        "valid": len(missing) == 0,
        "missing_fields": missing,
        "framework": framework,
    }


def validate_numeric_field(value: Any, field_name: str, min_val: float = None, max_val: float = None) -> dict:
    """Validate that a field is numeric and within optional bounds."""
    try:
        numeric_val = float(value)
    except (TypeError, ValueError):
        return {"valid": False, "field": field_name, "error": f"'{field_name}' must be numeric, got: {type(value).__name__}"}

    if min_val is not None and numeric_val < min_val:
        return {"valid": False, "field": field_name, "error": f"'{field_name}' = {numeric_val} is below minimum {min_val}"}

    if max_val is not None and numeric_val > max_val:
        return {"valid": False, "field": field_name, "error": f"'{field_name}' = {numeric_val} exceeds maximum {max_val}"}

    return {"valid": True, "field": field_name, "value": numeric_val}


def check_regulatory_deadline_proximity(reporting_period_end: date, framework: str, today: date = None) -> dict:
    """
    Check whether the report is near its regulatory submission deadline.

    Returns urgency level: 'OK', 'WARNING' (within 5 days), 'CRITICAL' (overdue or 1 day).
    """
    if today is None:
        today = date.today()

    # Regulatory submission deadlines (T+N business days after period end)
    deadlines = {
        "MiFID_II": 1,   # T+1 business day
        "EMIR": 1,        # T+1 business day
        "COREP": 15,      # 15 business days after quarter end
        "FINREP": 20,     # 20 business days after quarter end
    }

    deadline_days = deadlines.get(framework, 10)
    deadline_date = reporting_period_end + timedelta(days=deadline_days)
    days_remaining = (deadline_date - today).days

    if days_remaining < 0:
        urgency = "OVERDUE"
    elif days_remaining <= 1:
        urgency = "CRITICAL"
    elif days_remaining <= 5:
        urgency = "WARNING"
    else:
        urgency = "OK"

    return {
        "framework": framework,
        "deadline_date": deadline_date.isoformat(),
        "days_remaining": days_remaining,
        "urgency": urgency,
    }


def validate_mifid_ii_report(report: dict) -> dict:
    """Full MiFID II report validation: required fields + LEI + ISIN + currency checks."""
    errors = []
    warnings = []

    # Required fields
    field_check = validate_required_fields(report, "MiFID_II")
    if not field_check["valid"]:
        errors.append(f"Missing required fields: {field_check['missing_fields']}")

    # LEI validation
    for lei_field in ["reporting_entity_lei", "counterparty_lei"]:
        if lei_field in report and report[lei_field]:
            if not validate_lei(str(report[lei_field])):
                errors.append(f"Invalid LEI format for '{lei_field}': {report[lei_field]}")

    # ISIN validation
    if "instrument_isin" in report and report["instrument_isin"]:
        if not validate_isin(str(report["instrument_isin"])):
            errors.append(f"Invalid ISIN format: {report['instrument_isin']}")

    # Currency validation
    if "currency" in report and report["currency"]:
        if not validate_currency(str(report["currency"])):
            errors.append(f"Invalid currency code: {report['currency']}")

    # Quantity and price
    if "quantity" in report:
        qty_check = validate_numeric_field(report["quantity"], "quantity", min_val=0)
        if not qty_check["valid"]:
            errors.append(qty_check["error"])

    if "price" in report:
        price_check = validate_numeric_field(report["price"], "price", min_val=0)
        if not price_check["valid"]:
            errors.append(price_check["error"])

    return {
        "framework": "MiFID_II",
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def validate_corep_ratios(report: dict) -> dict:
    """Validate COREP capital ratios against Basel III minimum thresholds."""
    errors = []
    warnings = []

    # Basel III minimum capital requirements
    thresholds = {
        "cet1_capital_ratio": 4.5,       # CET1 >= 4.5%
        "tier1_capital_ratio": 6.0,      # Tier 1 >= 6%
        "total_capital_ratio": 8.0,      # Total capital >= 8%
        "leverage_ratio": 3.0,           # Leverage >= 3%
        "liquidity_coverage_ratio": 100, # LCR >= 100%
    }

    # Calculate ratios if base fields provided
    if all(k in report for k in ["cet1_capital", "risk_weighted_assets"]):
        try:
            cet1_ratio = (float(report["cet1_capital"]) / float(report["risk_weighted_assets"])) * 100
            if cet1_ratio < thresholds["cet1_capital_ratio"]:
                errors.append(f"CET1 ratio {cet1_ratio:.2f}% is below Basel III minimum of {thresholds['cet1_capital_ratio']}%")
            elif cet1_ratio < thresholds["cet1_capital_ratio"] + 2.5:
                warnings.append(f"CET1 ratio {cet1_ratio:.2f}% is within the capital conservation buffer range")
        except (TypeError, ValueError, ZeroDivisionError) as e:
            errors.append(f"Could not compute CET1 ratio: {e}")

    if "liquidity_coverage_ratio" in report:
        lcr_check = validate_numeric_field(report["liquidity_coverage_ratio"], "liquidity_coverage_ratio", min_val=0)
        if lcr_check["valid"] and float(report["liquidity_coverage_ratio"]) < thresholds["liquidity_coverage_ratio"]:
            errors.append(f"LCR {report['liquidity_coverage_ratio']}% is below minimum {thresholds['liquidity_coverage_ratio']}%")

    return {
        "framework": "COREP",
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }

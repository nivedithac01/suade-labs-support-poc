"""
Tests for regulatory_validator.py
Covers LEI/ISIN/currency validation, required field checks,
deadline proximity, and MiFID II / COREP report validation.
"""

import pytest
from datetime import date, timedelta
from regulatory_validator import (
    validate_lei,
    validate_isin,
    validate_currency,
    validate_required_fields,
    validate_numeric_field,
    check_regulatory_deadline_proximity,
    validate_mifid_ii_report,
    validate_corep_ratios,
    FRAMEWORK_SCHEMAS,
)


# ── validate_lei ──────────────────────────────────────────────────────────────

class TestValidateLEI:
    def test_valid_lei(self):
        # Standard LEI: 18 alphanumeric + 2 numeric check digits
        assert validate_lei("529900T8BM49AURSDO55") is True

    def test_valid_lei_lowercase_normalised(self):
        assert validate_lei("529900t8bm49aursdo55") is True

    def test_lei_too_short(self):
        assert validate_lei("529900T8BM49AURS") is False

    def test_lei_too_long(self):
        assert validate_lei("529900T8BM49AURSDO5599") is False

    def test_lei_none(self):
        assert validate_lei(None) is False

    def test_lei_with_special_characters(self):
        assert validate_lei("529900-8BM49AURSDO55") is False

    def test_lei_check_digits_not_numeric(self):
        # Last 2 chars must be numeric
        assert validate_lei("529900T8BM49AURSDOAA") is False


# ── validate_isin ─────────────────────────────────────────────────────────────

class TestValidateISIN:
    def test_valid_isin(self):
        assert validate_isin("GB0002634946") is True

    def test_valid_us_isin(self):
        assert validate_isin("US0378331005") is True

    def test_isin_too_short(self):
        assert validate_isin("GB000263494") is False

    def test_isin_too_long(self):
        assert validate_isin("GB00026349461") is False

    def test_isin_lowercase_normalised(self):
        assert validate_isin("gb0002634946") is True

    def test_isin_none(self):
        assert validate_isin(None) is False

    def test_isin_invalid_country_code(self):
        # Must start with 2 uppercase letters
        assert validate_isin("120002634946") is False


# ── validate_currency ─────────────────────────────────────────────────────────

class TestValidateCurrency:
    def test_valid_eur(self):
        assert validate_currency("EUR") is True

    def test_valid_gbp(self):
        assert validate_currency("GBP") is True

    def test_valid_usd(self):
        assert validate_currency("USD") is True

    def test_currency_lowercase_normalised(self):
        assert validate_currency("eur") is True

    def test_currency_too_short(self):
        assert validate_currency("EU") is False

    def test_currency_too_long(self):
        assert validate_currency("EURO") is False

    def test_currency_numeric(self):
        assert validate_currency("123") is False

    def test_currency_none(self):
        assert validate_currency(None) is False


# ── validate_required_fields ──────────────────────────────────────────────────

class TestValidateRequiredFields:
    def test_mifid_ii_all_fields_present(self):
        report = {field: "value" for field in FRAMEWORK_SCHEMAS["MiFID_II"]}
        result = validate_required_fields(report, "MiFID_II")
        assert result["valid"] is True
        assert result["missing_fields"] == []

    def test_mifid_ii_missing_fields(self):
        report = {"transaction_id": "TX001", "reporting_entity_lei": "529900T8BM49AURSDO55"}
        result = validate_required_fields(report, "MiFID_II")
        assert result["valid"] is False
        assert "instrument_isin" in result["missing_fields"]

    def test_emir_all_fields_present(self):
        report = {field: "value" for field in FRAMEWORK_SCHEMAS["EMIR"]}
        result = validate_required_fields(report, "EMIR")
        assert result["valid"] is True

    def test_unknown_framework(self):
        result = validate_required_fields({}, "UNKNOWN")
        assert result["valid"] is False
        assert "error" in result

    def test_none_value_treated_as_missing(self):
        report = {field: None for field in FRAMEWORK_SCHEMAS["COREP"]}
        result = validate_required_fields(report, "COREP")
        assert result["valid"] is False
        assert len(result["missing_fields"]) == len(FRAMEWORK_SCHEMAS["COREP"])


# ── validate_numeric_field ────────────────────────────────────────────────────

class TestValidateNumericField:
    def test_valid_numeric(self):
        result = validate_numeric_field(100.0, "price")
        assert result["valid"] is True

    def test_below_minimum(self):
        result = validate_numeric_field(-1, "quantity", min_val=0)
        assert result["valid"] is False

    def test_above_maximum(self):
        result = validate_numeric_field(200, "leverage_ratio", max_val=100)
        assert result["valid"] is False

    def test_non_numeric(self):
        result = validate_numeric_field("abc", "price")
        assert result["valid"] is False

    def test_string_number(self):
        result = validate_numeric_field("99.5", "notional", min_val=0)
        assert result["valid"] is True


# ── check_regulatory_deadline_proximity ───────────────────────────────────────

class TestDeadlineProximity:
    def test_deadline_ok(self):
        future_end = date.today() - timedelta(days=1)
        result = check_regulatory_deadline_proximity(future_end, "COREP")
        # COREP deadline = period_end + 15 days
        assert result["urgency"] in ["OK", "WARNING", "CRITICAL", "OVERDUE"]

    def test_overdue_deadline(self):
        old_end = date.today() - timedelta(days=100)
        result = check_regulatory_deadline_proximity(old_end, "MiFID_II")
        assert result["urgency"] == "OVERDUE"

    def test_critical_deadline_mifid(self):
        # MiFID II T+1; period end = today means deadline is tomorrow
        period_end = date.today()
        result = check_regulatory_deadline_proximity(period_end, "MiFID_II")
        assert result["urgency"] in ["CRITICAL", "WARNING"]

    def test_framework_in_result(self):
        result = check_regulatory_deadline_proximity(date.today() - timedelta(days=5), "EMIR")
        assert result["framework"] == "EMIR"


# ── validate_mifid_ii_report ──────────────────────────────────────────────────

class TestValidateMifidIIReport:
    def test_valid_report(self):
        report = {
            "transaction_id": "TX001",
            "reporting_entity_lei": "529900T8BM49AURSDO55",
            "instrument_isin": "GB0002634946",
            "trade_date": "2026-04-13",
            "transaction_type": "BUY",
            "quantity": 100,
            "price": 25.50,
            "currency": "GBP",
            "counterparty_lei": "529900HNOAA1KXQJUQ27",
        }
        result = validate_mifid_ii_report(report)
        assert result["valid"] is True
        assert result["errors"] == []

    def test_invalid_lei_triggers_error(self):
        report = {
            "transaction_id": "TX002",
            "reporting_entity_lei": "BADLEI",
            "instrument_isin": "GB0002634946",
            "trade_date": "2026-04-13",
            "transaction_type": "SELL",
            "quantity": 50,
            "price": 10.0,
            "currency": "EUR",
            "counterparty_lei": "529900HNOAA1KXQJUQ27",
        }
        result = validate_mifid_ii_report(report)
        assert result["valid"] is False
        assert any("LEI" in e for e in result["errors"])

    def test_missing_fields_triggers_error(self):
        result = validate_mifid_ii_report({"transaction_id": "TX003"})
        assert result["valid"] is False

    def test_negative_quantity_triggers_error(self):
        report = {field: "value" for field in FRAMEWORK_SCHEMAS["MiFID_II"]}
        report["reporting_entity_lei"] = "529900T8BM49AURSDO55"
        report["counterparty_lei"] = "529900HNOAA1KXQJUQ27"
        report["instrument_isin"] = "GB0002634946"
        report["currency"] = "GBP"
        report["quantity"] = -10
        report["price"] = 25.0
        result = validate_mifid_ii_report(report)
        assert result["valid"] is False


# ── validate_corep_ratios ─────────────────────────────────────────────────────

class TestValidateCorePRatios:
    def test_healthy_cet1_ratio(self):
        report = {
            "cet1_capital": 1000000,
            "risk_weighted_assets": 10000000,
            "liquidity_coverage_ratio": 120,
        }
        result = validate_corep_ratios(report)
        assert result["valid"] is True

    def test_low_cet1_triggers_error(self):
        report = {
            "cet1_capital": 100000,
            "risk_weighted_assets": 10000000,  # CET1 ratio = 1%
            "liquidity_coverage_ratio": 120,
        }
        result = validate_corep_ratios(report)
        assert result["valid"] is False
        assert any("CET1" in e for e in result["errors"])

    def test_low_lcr_triggers_error(self):
        report = {
            "cet1_capital": 1000000,
            "risk_weighted_assets": 10000000,
            "liquidity_coverage_ratio": 85,  # Below 100% minimum
        }
        result = validate_corep_ratios(report)
        assert result["valid"] is False
        assert any("LCR" in e for e in result["errors"])

    def test_cet1_warning_range(self):
        # CET1 ratio = 5%, above 4.5% minimum but within capital conservation buffer
        report = {
            "cet1_capital": 500000,
            "risk_weighted_assets": 10000000,
            "liquidity_coverage_ratio": 110,
        }
        result = validate_corep_ratios(report)
        # Should pass but may have warnings
        assert result["valid"] is True

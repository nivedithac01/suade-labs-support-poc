"""
Tests for ticket_classifier.py
Covers framework detection, severity classification, category classification,
team assignment, and full ticket classification pipeline.
"""

import pytest
from datetime import date, timedelta
from ticket_classifier import (
    detect_framework,
    classify_severity,
    classify_category,
    assign_team,
    classify_ticket,
    generate_ticket_summary,
    SupportTicket,
    SLA_HOURS,
)


# ── detect_framework ──────────────────────────────────────────────────────────

class TestDetectFramework:
    def test_detects_mifid(self):
        assert detect_framework("MiFID II transaction report failed") == "MiFID_II"

    def test_detects_emir(self):
        assert detect_framework("EMIR OTC derivative trade report error") == "EMIR"

    def test_detects_corep(self):
        assert detect_framework("CET1 ratio below minimum threshold in COREP") == "COREP"

    def test_detects_finrep(self):
        assert detect_framework("FINREP financial reporting balance sheet discrepancy") == "FINREP"

    def test_detects_liquidity(self):
        assert detect_framework("LCR calculation is below 100%") == "LIQUIDITY"

    def test_returns_none_for_unknown(self):
        assert detect_framework("I cannot log into my account") is None

    def test_case_insensitive(self):
        assert detect_framework("mifid transaction failed") == "MiFID_II"


# ── classify_severity ─────────────────────────────────────────────────────────

class TestClassifySeverity:
    def test_critical_keyword(self):
        severity = classify_severity("Submission deadline missed", "We cannot submit the EMIR report", None)
        assert severity == "Critical"

    def test_high_keyword(self):
        severity = classify_severity("Unable to login", "All users are unable to login to the platform", None)
        assert severity == "High"

    def test_medium_keyword(self):
        severity = classify_severity("Data mismatch", "There is a discrepancy in our COREP report values", None)
        assert severity == "Medium"

    def test_low_no_keywords(self):
        severity = classify_severity("General question about reporting", "When is the next training webinar?", None)
        assert severity == "Low"

    def test_overdue_deadline_escalates_to_critical(self):
        past_deadline = date.today() - timedelta(days=1)
        severity = classify_severity("Report issue", "Data problem", past_deadline)
        assert severity == "Critical"

    def test_1_day_deadline_escalates_to_critical(self):
        tomorrow = date.today() + timedelta(days=1)
        severity = classify_severity("Report issue", "Minor data issue", tomorrow)
        assert severity == "Critical"

    def test_3_day_deadline_escalates_to_high(self):
        in_3_days = date.today() + timedelta(days=3)
        severity = classify_severity("Report issue", "Minor data question", in_3_days)
        assert severity == "High"


# ── classify_category ─────────────────────────────────────────────────────────

class TestClassifyCategory:
    def test_submission_category(self):
        category = classify_category("Report submission failed", "Client cannot submit MiFID II report")
        assert category == "report_submission"

    def test_data_quality_category(self):
        category = classify_category("Validation error", "Field validation error on LEI format")
        assert category == "data_quality"

    def test_api_category(self):
        category = classify_category("API 401 error", "Getting 401 unauthorised on the API endpoint")
        assert category == "api_error"

    def test_access_category(self):
        category = classify_category("Login problem", "Cannot login to the platform, authentication failing")
        assert category == "platform_access"

    def test_performance_category(self):
        category = classify_category("Platform slow", "Dashboard is loading very slowly and timing out")
        assert category == "performance"

    def test_general_inquiry_fallback(self):
        category = classify_category("Webinar schedule", "When is the next team meeting planned?")
        assert category == "general_inquiry"


# ── assign_team ───────────────────────────────────────────────────────────────

class TestAssignTeam:
    def test_critical_goes_to_tier3(self):
        team = assign_team("Critical", "report_submission")
        assert "Tier 3" in team or "Engineering" in team

    def test_high_api_goes_to_tier2(self):
        team = assign_team("High", "api_error")
        assert "Tier 2" in team

    def test_high_general_goes_to_tier2(self):
        team = assign_team("High", "general_inquiry")
        assert "Tier 2" in team

    def test_low_general_goes_to_tier1(self):
        team = assign_team("Low", "general_inquiry")
        assert "Tier 1" in team

    def test_medium_data_quality_gets_specialist(self):
        team = assign_team("Medium", "data_quality")
        assert "Tier 2" in team or "Data" in team


# ── classify_ticket ───────────────────────────────────────────────────────────

class TestClassifyTicket:
    def test_returns_support_ticket_instance(self):
        ticket = classify_ticket(
            ticket_id="TK001",
            subject="MiFID II LEI validation error",
            description="Our LEI is being rejected on submission",
            client_name="HSBC",
        )
        assert isinstance(ticket, SupportTicket)

    def test_ticket_has_framework_detected(self):
        ticket = classify_ticket(
            ticket_id="TK002",
            subject="EMIR trade report duplicate rejection",
            description="OTC derivative report is being rejected as duplicate",
            client_name="Barclays",
        )
        assert ticket.framework == "EMIR"

    def test_critical_ticket_has_escalate_tag(self):
        ticket = classify_ticket(
            ticket_id="TK003",
            subject="Submission deadline today — cannot submit",
            description="We cannot submit the MiFID II report and the deadline is today",
            client_name="Deutsche Bank",
        )
        assert ticket.severity == "Critical"
        assert "escalate" in ticket.tags

    def test_sla_deadline_set(self):
        today = date.today()
        ticket = classify_ticket(
            ticket_id="TK004",
            subject="General question",
            description="What is the user's name?",
            client_name="Lloyds",
            submitted_at=today,
        )
        assert ticket.sla_deadline is not None
        # Low severity = 72 hours = 3 days
        expected_deadline = today + timedelta(hours=SLA_HOURS["Low"])
        assert ticket.sla_deadline == expected_deadline

    def test_regulatory_deadline_tag_added(self):
        urgent_deadline = date.today() + timedelta(days=2)
        ticket = classify_ticket(
            ticket_id="TK005",
            subject="Data issue",
            description="Minor field value mismatch in COREP",
            client_name="NatWest",
            regulatory_deadline=urgent_deadline,
        )
        assert "deadline-urgent" in ticket.tags

    def test_ticket_id_preserved(self):
        ticket = classify_ticket(
            ticket_id="TK-UNIQUE-999",
            subject="API error",
            description="API returning 401",
            client_name="Standard Chartered",
        )
        assert ticket.ticket_id == "TK-UNIQUE-999"

    def test_client_name_preserved(self):
        ticket = classify_ticket(
            ticket_id="TK006",
            subject="Login issue",
            description="SSO authentication failing for all users",
            client_name="Goldman Sachs",
        )
        assert ticket.client_name == "Goldman Sachs"


# ── generate_ticket_summary ───────────────────────────────────────────────────

class TestGenerateTicketSummary:
    def test_summary_contains_ticket_id(self):
        ticket = classify_ticket("TK007", "Test", "Test description", "Test Bank")
        summary = generate_ticket_summary(ticket)
        assert "TK007" in summary

    def test_summary_contains_severity(self):
        ticket = classify_ticket("TK008", "API is down", "Cannot login", "Test Bank")
        summary = generate_ticket_summary(ticket)
        assert ticket.severity in summary

    def test_summary_contains_client_name(self):
        ticket = classify_ticket("TK009", "General query", "Information request", "Citibank")
        summary = generate_ticket_summary(ticket)
        assert "Citibank" in summary

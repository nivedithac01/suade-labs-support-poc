"""
ticket_classifier.py
--------------------
Classifies incoming customer support tickets by severity, regulatory urgency,
category, and SLA assignment. Simulates the first-line triage logic a Customer
Support Engineer at a RegTech SaaS company would apply.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional


# ── Enumerations ─────────────────────────────────────────────────────────────

SEVERITY_LEVELS = ["Critical", "High", "Medium", "Low"]

CATEGORIES = {
    "data_quality": "Data Quality & Validation Error",
    "platform_access": "Platform Access & Authentication",
    "report_submission": "Regulatory Report Submission",
    "api_error": "API Integration Error",
    "general_inquiry": "General Inquiry",
    "performance": "Platform Performance Issue",
}

# SLA targets in hours by severity
SLA_HOURS = {
    "Critical": 2,
    "High": 8,
    "Medium": 24,
    "Low": 72,
}

# Keywords that escalate severity
CRITICAL_KEYWORDS = [
    "submission deadline", "regulatory breach", "EMIR breach", "MiFID breach",
    "overdue", "regulator notified", "FCA", "ESMA", "Basel breach",
    "cannot submit", "submission failed", "missed deadline",
]

HIGH_KEYWORDS = [
    "unable to login", "api down", "data not loading", "report rejected",
    "validation failing", "end of day", "close of business", "urgent",
    "production down", "platform unavailable", "authentication error",
]

MEDIUM_KEYWORDS = [
    "wrong value", "incorrect", "mismatch", "discrepancy", "reconciliation",
    "data gap", "missing field", "export error", "slow", "timeout",
]

# Framework detection keywords
FRAMEWORK_KEYWORDS = {
    "MiFID_II": ["mifid", "mifid ii", "transaction report", "best execution"],
    "EMIR": ["emir", "derivative", "otc", "trade repository", "notional"],
    "COREP": ["corep", "capital ratio", "cet1", "tier 1", "basel", "rwa"],
    "FINREP": ["finrep", "financial reporting", "balance sheet", "p&l"],
    "LIQUIDITY": ["lcr", "nsfr", "liquidity coverage", "net stable funding"],
}


# ── Data Classes ─────────────────────────────────────────────────────────────

@dataclass
class SupportTicket:
    ticket_id: str
    subject: str
    description: str
    client_name: str
    submitted_at: date
    regulatory_deadline: Optional[date] = None
    framework: Optional[str] = None
    severity: str = "Medium"
    category: str = "general_inquiry"
    sla_deadline: Optional[date] = None
    assigned_team: str = "Support Tier 1"
    tags: list = field(default_factory=list)


# ── Classification Functions ──────────────────────────────────────────────────

def detect_framework(text: str) -> Optional[str]:
    """Detect the regulatory framework mentioned in the ticket text."""
    text_lower = text.lower()
    for framework, keywords in FRAMEWORK_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            return framework
    return None


def classify_severity(subject: str, description: str, regulatory_deadline: Optional[date] = None) -> str:
    """
    Classify ticket severity based on keywords and regulatory deadline proximity.
    Regulatory deadline urgency can escalate severity.
    """
    full_text = f"{subject} {description}".lower()

    # Check regulatory deadline urgency first
    if regulatory_deadline is not None:
        days_remaining = (regulatory_deadline - date.today()).days
        if days_remaining < 0:
            return "Critical"  # Already overdue
        elif days_remaining <= 1:
            return "Critical"
        elif days_remaining <= 3:
            return "High"

    # Keyword-based classification
    if any(kw.lower() in full_text for kw in CRITICAL_KEYWORDS):
        return "Critical"
    elif any(kw.lower() in full_text for kw in HIGH_KEYWORDS):
        return "High"
    elif any(kw.lower() in full_text for kw in MEDIUM_KEYWORDS):
        return "Medium"
    else:
        return "Low"


def classify_category(subject: str, description: str) -> str:
    """Classify ticket into a support category based on content."""
    full_text = f"{subject} {description}".lower()

    category_keywords = {
        "report_submission": ["submit", "submission", "report", "filing", "deadline", "rejected report"],
        "data_quality": ["validation", "validation error", "wrong value", "incorrect data", "data quality", "mismatch", "field"],
        "api_error": ["api", "endpoint", "http", "401", "403", "500", "request failed", "integration", "webhook"],
        "platform_access": ["login", "password", "access", "permission", "authentication", "locked out", "sso", "mfa"],
        "performance": ["slow", "timeout", "not loading", "performance", "lag", "unresponsive", "freeze"],
    }

    for category, keywords in category_keywords.items():
        if any(kw in full_text for kw in keywords):
            return category

    return "general_inquiry"


def assign_team(severity: str, category: str) -> str:
    """Assign support team based on severity and category."""
    if severity == "Critical":
        return "Support Tier 3 (Engineering Escalation)"
    elif severity == "High" and category in ["api_error", "platform_access"]:
        return "Support Tier 2 (Technical)"
    elif severity == "High":
        return "Support Tier 2 (Technical)"
    elif category == "data_quality":
        return "Support Tier 2 (Data Specialist)"
    else:
        return "Support Tier 1"


def classify_ticket(
    ticket_id: str,
    subject: str,
    description: str,
    client_name: str,
    submitted_at: date = None,
    regulatory_deadline: Optional[date] = None,
) -> SupportTicket:
    """
    Full ticket classification pipeline.

    Args:
        ticket_id: Unique identifier for the ticket
        subject: Ticket subject line
        description: Full ticket description text
        client_name: Name of the client organisation
        submitted_at: Date the ticket was submitted (defaults to today)
        regulatory_deadline: Optional regulatory submission deadline date

    Returns:
        Populated SupportTicket dataclass
    """
    if submitted_at is None:
        submitted_at = date.today()

    framework = detect_framework(f"{subject} {description}")
    severity = classify_severity(subject, description, regulatory_deadline)
    category = classify_category(subject, description)
    assigned_team = assign_team(severity, category)

    sla_hours = SLA_HOURS.get(severity, 24)
    sla_deadline = submitted_at + timedelta(hours=sla_hours)

    tags = []
    if framework:
        tags.append(framework)
    if regulatory_deadline and (regulatory_deadline - date.today()).days <= 5:
        tags.append("deadline-urgent")
    if severity in ["Critical", "High"]:
        tags.append("escalate")

    return SupportTicket(
        ticket_id=ticket_id,
        subject=subject,
        description=description,
        client_name=client_name,
        submitted_at=submitted_at,
        regulatory_deadline=regulatory_deadline,
        framework=framework,
        severity=severity,
        category=category,
        sla_deadline=sla_deadline,
        assigned_team=assigned_team,
        tags=tags,
    )


def generate_ticket_summary(ticket: SupportTicket) -> str:
    """Generate a human-readable ticket summary for the support team."""
    lines = [
        f"TICKET: {ticket.ticket_id}",
        f"Client: {ticket.client_name}",
        f"Severity: {ticket.severity}",
        f"Category: {CATEGORIES.get(ticket.category, ticket.category)}",
        f"Framework: {ticket.framework or 'Not detected'}",
        f"SLA Deadline: {ticket.sla_deadline}",
        f"Assigned To: {ticket.assigned_team}",
        f"Tags: {', '.join(ticket.tags) if ticket.tags else 'None'}",
    ]
    if ticket.regulatory_deadline:
        days = (ticket.regulatory_deadline - date.today()).days
        lines.append(f"Regulatory Deadline: {ticket.regulatory_deadline} ({days} days remaining)")
    return "\n".join(lines)

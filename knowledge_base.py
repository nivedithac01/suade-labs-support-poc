"""
knowledge_base.py
-----------------
Regulatory compliance FAQ knowledge base for a RegTech SaaS support team.
Provides searchable articles by keyword or regulatory framework, tracks
common error patterns, and returns resolution steps.

Simulates the knowledge management system a Customer Support Engineer
at Suade Labs would build and maintain to reduce repeat escalations.
"""

from dataclasses import dataclass, field
from typing import Optional


# ── Data Classes ─────────────────────────────────────────────────────────────

@dataclass
class KBArticle:
    article_id: str
    title: str
    framework: str        # "MiFID_II", "EMIR", "COREP", "FINREP", "GENERAL"
    category: str         # "data_quality", "submission", "api", "access", "configuration"
    keywords: list
    problem_description: str
    resolution_steps: list
    related_articles: list = field(default_factory=list)
    common_client_error: bool = False


# ── Knowledge Base Articles ───────────────────────────────────────────────────

KNOWLEDGE_BASE: list = [
    KBArticle(
        article_id="KB001",
        title="MiFID II Transaction Report: LEI Validation Failure",
        framework="MiFID_II",
        category="data_quality",
        keywords=["lei", "legal entity identifier", "validation", "mifid", "transaction report", "format error"],
        problem_description=(
            "Client receives LEI validation error when submitting MiFID II transaction reports. "
            "The platform rejects the report with error: 'LEI format invalid'. "
            "LEI must be exactly 20 characters: 18 alphanumeric characters followed by 2 check digits."
        ),
        resolution_steps=[
            "Verify the LEI is exactly 20 characters long.",
            "Check that the first 18 characters are alphanumeric (A-Z, 0-9) — no special characters.",
            "Confirm the last 2 characters are numeric check digits.",
            "Validate the LEI at the GLEIF registry: https://www.gleif.org/en/lei-data/gleif-lei-look-up-api",
            "If the LEI has changed, update it in the client's entity settings within the platform.",
            "Resubmit the report after correction.",
        ],
        related_articles=["KB002", "KB005"],
        common_client_error=True,
    ),
    KBArticle(
        article_id="KB002",
        title="MiFID II: ISIN Not Recognised for Instrument",
        framework="MiFID_II",
        category="data_quality",
        keywords=["isin", "instrument", "mifid", "not found", "security", "identifier"],
        problem_description=(
            "Client reports that an ISIN is not being recognised by the platform, causing report rejection. "
            "ISIN must be 12 characters: 2 uppercase letters (country code) + 9 alphanumeric + 1 check digit."
        ),
        resolution_steps=[
            "Confirm ISIN format: 2 uppercase country code letters + 9 alphanumeric + 1 check digit.",
            "Verify the ISIN exists in the platform's reference data using the Instrument Search feature.",
            "If ISIN is new/unlisted, submit an instrument addition request via the support portal.",
            "Check if the instrument requires manual mapping to a trading venue MIC code.",
            "For OTC instruments, confirm whether an alternative identifier (AII) is applicable.",
        ],
        related_articles=["KB001"],
        common_client_error=True,
    ),
    KBArticle(
        article_id="KB003",
        title="EMIR: Duplicate Trade Report Rejection",
        framework="EMIR",
        category="submission",
        keywords=["emir", "duplicate", "trade id", "rejection", "already submitted", "otc"],
        problem_description=(
            "Client's EMIR trade report is rejected with a 'duplicate trade ID' error. "
            "Each OTC derivative trade must have a unique Trade ID (UTI — Unique Trade Identifier) per counterparty."
        ),
        resolution_steps=[
            "Search the platform's trade repository for the submitted Trade ID/UTI.",
            "If the trade was previously submitted successfully, the current submission is a duplicate — advise client not to resubmit.",
            "If the previous submission had an error and was corrected, use the MODIFY action type rather than NEW.",
            "If the trade genuinely needs cancellation, submit with action type CANCEL and the original UTI.",
            "Check whether the counterparty has already submitted the trade from their side (dual-sided reporting).",
            "Document the resolution in the client's case record with the UTI and resolution action taken.",
        ],
        related_articles=["KB004"],
        common_client_error=True,
    ),
    KBArticle(
        article_id="KB004",
        title="EMIR: Notional Amount Currency Mismatch",
        framework="EMIR",
        category="data_quality",
        keywords=["emir", "notional", "currency", "mismatch", "derivative", "amount"],
        problem_description=(
            "Client's EMIR report shows a notional amount currency mismatch — the currency field "
            "does not match the actual settlement currency of the derivative contract."
        ),
        resolution_steps=[
            "Confirm the notional currency (NC) matches the currency in which the notional amount is denominated.",
            "For cross-currency swaps, check whether both leg currencies are reported separately.",
            "Verify the ISO 4217 currency code is correct (3 uppercase letters, e.g., EUR, GBP, USD).",
            "Check if the client's trade system is auto-populating the wrong currency from a different field.",
            "Advise client to correct the currency field and resubmit with action type MODIFY.",
        ],
        related_articles=["KB003"],
        common_client_error=False,
    ),
    KBArticle(
        article_id="KB005",
        title="COREP: CET1 Capital Ratio Below Minimum — Reporting Error vs Actual Breach",
        framework="COREP",
        category="data_quality",
        keywords=["corep", "cet1", "capital ratio", "basel", "minimum", "breach", "threshold", "rwa"],
        problem_description=(
            "Client's COREP submission shows a CET1 capital ratio below the Basel III minimum of 4.5%. "
            "This may be a genuine capital deficiency or a data entry/calculation error."
        ),
        resolution_steps=[
            "First, verify the calculation: CET1 Ratio = (CET1 Capital / Risk-Weighted Assets) x 100.",
            "Check whether the CET1 capital figure includes all eligible components (paid-up capital, retained earnings, other comprehensive income).",
            "Verify that RWA has not been double-counted or incorrectly aggregated.",
            "If the ratio is below 4.5% due to a calculation error, correct the inputs and resubmit.",
            "If the ratio is genuinely below minimum, escalate immediately to the client's compliance team.",
            "A genuine CET1 breach requires regulatory notification — do NOT delay escalation.",
            "Document all actions taken with timestamps for audit trail purposes.",
        ],
        related_articles=["KB006"],
        common_client_error=True,
    ),
    KBArticle(
        article_id="KB006",
        title="COREP: Liquidity Coverage Ratio (LCR) Below 100% Threshold",
        framework="COREP",
        category="data_quality",
        keywords=["corep", "lcr", "liquidity coverage ratio", "threshold", "liquidity", "hqla"],
        problem_description=(
            "Client's COREP LCR submission shows a value below the regulatory minimum of 100%. "
            "The LCR measures whether a bank holds sufficient High Quality Liquid Assets (HQLA) "
            "to cover 30-day net cash outflows under stress."
        ),
        resolution_steps=[
            "Confirm LCR calculation: LCR = (HQLA / Total Net Cash Outflows over 30 days) x 100.",
            "Verify HQLA eligibility — Level 1 assets (government bonds, central bank reserves) vs Level 2 (with haircuts).",
            "Check for calculation errors in net cash outflow figures — inflows cap at 75% of outflows.",
            "If the LCR is genuinely below 100%, this is a regulatory breach — escalate to compliance immediately.",
            "Regulatory notification to the prudential regulator may be required within 24 hours.",
            "Advise client to review their contingency funding plan.",
        ],
        related_articles=["KB005"],
        common_client_error=False,
    ),
    KBArticle(
        article_id="KB007",
        title="Platform Login: SSO Authentication Failure",
        framework="GENERAL",
        category="access",
        keywords=["login", "sso", "authentication", "access", "password", "locked", "mfa", "okta", "saml"],
        problem_description=(
            "Client users cannot log into the platform via SSO. The login page either shows an error, "
            "redirects to an error page, or loops back to the login screen."
        ),
        resolution_steps=[
            "Ask the client to confirm whether the issue affects all users or specific users only.",
            "If all users are affected: check platform status page for SSO service degradation.",
            "If specific users only: verify the user account is active in the platform's user management console.",
            "Check whether the SSO provider (Okta, Azure AD, etc.) has pushed a configuration change.",
            "Verify SAML assertion attributes match the platform's expected user mapping (email, role, groups).",
            "If MFA is failing, check whether the client's MFA provider (e.g., Duo, Google Authenticator) is synced.",
            "As a temporary workaround, offer to enable username/password login while SSO is investigated.",
            "Escalate to Tier 2 if SSO configuration changes are required.",
        ],
        related_articles=["KB008"],
        common_client_error=True,
    ),
    KBArticle(
        article_id="KB008",
        title="API: 401 Unauthorised Error on Regulatory Submission Endpoint",
        framework="GENERAL",
        category="api",
        keywords=["api", "401", "unauthorised", "unauthorized", "token", "authentication", "api key", "bearer"],
        problem_description=(
            "Client's integration returns HTTP 401 Unauthorised when calling the regulatory submission API. "
            "This indicates an expired, invalid, or missing authentication token."
        ),
        resolution_steps=[
            "Ask the client to confirm whether this is a new integration or a previously working one.",
            "If previously working: check whether the API token/key has expired. Most tokens expire after 90 days.",
            "Guide client to regenerate the API token via Settings > API Access in the platform.",
            "Confirm the token is being passed correctly as a Bearer token in the Authorization header.",
            "Check that the token has the correct permission scopes for the endpoint being called.",
            "If using OAuth 2.0, verify the client_id and client_secret are correct and the token refresh flow is implemented.",
            "Test with a simple GET /health endpoint to confirm authentication works before retrying submission.",
            "If still failing after token rotation, escalate to Tier 2 for API gateway investigation.",
        ],
        related_articles=["KB007"],
        common_client_error=True,
    ),
]


# ── Search Functions ──────────────────────────────────────────────────────────

def search_by_keyword(query: str, kb: list = None) -> list:
    """
    Search the knowledge base by keyword.
    Returns a list of matching KBArticle objects, ranked by relevance (match count).
    """
    if kb is None:
        kb = KNOWLEDGE_BASE

    query_terms = query.lower().split()
    scored_articles = []

    for article in kb:
        searchable_text = (
            f"{article.title} {article.problem_description} "
            f"{' '.join(article.keywords)}"
        ).lower()

        score = sum(1 for term in query_terms if term in searchable_text)
        if score > 0:
            scored_articles.append((score, article))

    scored_articles.sort(key=lambda x: x[0], reverse=True)
    return [article for _, article in scored_articles]


def search_by_framework(framework: str, kb: list = None) -> list:
    """Return all KB articles for a specific regulatory framework."""
    if kb is None:
        kb = KNOWLEDGE_BASE
    framework_upper = framework.upper().replace(" ", "_")
    return [a for a in kb if a.framework.upper() == framework_upper]


def get_article_by_id(article_id: str, kb: list = None) -> Optional[KBArticle]:
    """Retrieve a specific KB article by ID."""
    if kb is None:
        kb = KNOWLEDGE_BASE
    for article in kb:
        if article.article_id == article_id:
            return article
    return None


def get_common_errors(kb: list = None) -> list:
    """Return all articles flagged as common client errors."""
    if kb is None:
        kb = KNOWLEDGE_BASE
    return [a for a in kb if a.common_client_error]


def format_article(article: KBArticle) -> str:
    """Format a KB article for display in a support console."""
    lines = [
        f"=== {article.article_id}: {article.title} ===",
        f"Framework: {article.framework} | Category: {article.category}",
        f"Common Error: {'Yes' if article.common_client_error else 'No'}",
        "",
        "Problem:",
        f"  {article.problem_description}",
        "",
        "Resolution Steps:",
    ]
    for i, step in enumerate(article.resolution_steps, 1):
        lines.append(f"  {i}. {step}")

    if article.related_articles:
        lines.append("")
        lines.append(f"Related Articles: {', '.join(article.related_articles)}")

    return "\n".join(lines)

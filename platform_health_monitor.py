"""
platform_health_monitor.py
--------------------------
Monitors RegTech platform health by checking API endpoints, response times,
authentication status, and generating health status reports.
Simulates the monitoring tooling a Customer Support Engineer would use to
proactively identify platform issues before clients raise tickets.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import time


# ── Data Classes ─────────────────────────────────────────────────────────────

@dataclass
class EndpointResult:
    endpoint: str
    status: str          # "OK", "SLOW", "ERROR", "TIMEOUT", "AUTH_FAILED"
    response_time_ms: Optional[float]
    http_status_code: Optional[int]
    error_message: Optional[str] = None
    checked_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class PlatformHealthReport:
    overall_status: str   # "HEALTHY", "DEGRADED", "DOWN"
    checked_at: str
    total_endpoints: int
    ok_count: int
    degraded_count: int
    down_count: int
    endpoint_results: list
    recommendations: list


# ── Thresholds ────────────────────────────────────────────────────────────────

RESPONSE_TIME_WARNING_MS = 1000   # Warn if > 1 second
RESPONSE_TIME_CRITICAL_MS = 3000  # Critical if > 3 seconds


# ── Health Check Functions ────────────────────────────────────────────────────

def evaluate_response_time(response_time_ms: float) -> str:
    """Return health status based on response time."""
    if response_time_ms <= RESPONSE_TIME_WARNING_MS:
        return "OK"
    elif response_time_ms <= RESPONSE_TIME_CRITICAL_MS:
        return "SLOW"
    else:
        return "ERROR"


def simulate_endpoint_check(
    endpoint: str,
    mock_response_time_ms: Optional[float] = None,
    mock_status_code: Optional[int] = None,
    mock_error: Optional[str] = None,
) -> EndpointResult:
    """
    Simulate checking a single API endpoint.
    In production this would use requests.get(); here we use mock values
    to allow full testing without network dependencies.
    """
    if mock_error:
        return EndpointResult(
            endpoint=endpoint,
            status="ERROR",
            response_time_ms=None,
            http_status_code=mock_status_code,
            error_message=mock_error,
        )

    if mock_status_code == 401:
        return EndpointResult(
            endpoint=endpoint,
            status="AUTH_FAILED",
            response_time_ms=mock_response_time_ms,
            http_status_code=401,
            error_message="Authentication token invalid or expired",
        )

    if mock_status_code and mock_status_code >= 500:
        return EndpointResult(
            endpoint=endpoint,
            status="ERROR",
            response_time_ms=mock_response_time_ms,
            http_status_code=mock_status_code,
            error_message=f"Server error: HTTP {mock_status_code}",
        )

    if mock_response_time_ms is not None:
        status = evaluate_response_time(mock_response_time_ms)
        return EndpointResult(
            endpoint=endpoint,
            status=status,
            response_time_ms=mock_response_time_ms,
            http_status_code=mock_status_code or 200,
        )

    # Default: healthy
    return EndpointResult(
        endpoint=endpoint,
        status="OK",
        response_time_ms=150.0,
        http_status_code=200,
    )


def determine_overall_status(results: list) -> str:
    """Determine overall platform health from individual endpoint results."""
    statuses = [r.status for r in results]

    if not results:
        return "UNKNOWN"

    down_count = sum(1 for s in statuses if s in ["ERROR", "AUTH_FAILED", "TIMEOUT"])
    degraded_count = sum(1 for s in statuses if s == "SLOW")

    total = len(results)
    down_pct = down_count / total

    if down_pct >= 0.5:
        return "DOWN"
    elif down_count > 0 or degraded_count > 0:
        return "DEGRADED"
    else:
        return "HEALTHY"


def generate_recommendations(results: list) -> list:
    """Generate actionable recommendations based on endpoint results."""
    recommendations = []
    slow_endpoints = [r.endpoint for r in results if r.status == "SLOW"]
    error_endpoints = [r.endpoint for r in results if r.status == "ERROR"]
    auth_endpoints = [r.endpoint for r in results if r.status == "AUTH_FAILED"]

    if auth_endpoints:
        recommendations.append(
            f"Authentication failures on {len(auth_endpoints)} endpoint(s). "
            "Verify API token validity and rotation schedule. "
            f"Affected: {', '.join(auth_endpoints)}"
        )

    if error_endpoints:
        recommendations.append(
            f"Server errors on {len(error_endpoints)} endpoint(s). "
            "Escalate to engineering team immediately. "
            f"Affected: {', '.join(error_endpoints)}"
        )

    if slow_endpoints:
        recommendations.append(
            f"Performance degradation on {len(slow_endpoints)} endpoint(s) "
            f"(>{RESPONSE_TIME_WARNING_MS}ms). "
            "Consider notifying affected clients proactively. "
            f"Affected: {', '.join(slow_endpoints)}"
        )

    if not recommendations:
        recommendations.append("All endpoints healthy. No action required.")

    return recommendations


def run_platform_health_check(endpoint_configs: list) -> PlatformHealthReport:
    """
    Run a full platform health check across all configured endpoints.

    Args:
        endpoint_configs: List of dicts with keys:
            - 'endpoint' (str): endpoint name/URL
            - 'mock_response_time_ms' (float, optional)
            - 'mock_status_code' (int, optional)
            - 'mock_error' (str, optional)

    Returns:
        PlatformHealthReport
    """
    results = []
    for config in endpoint_configs:
        result = simulate_endpoint_check(
            endpoint=config["endpoint"],
            mock_response_time_ms=config.get("mock_response_time_ms"),
            mock_status_code=config.get("mock_status_code"),
            mock_error=config.get("mock_error"),
        )
        results.append(result)

    overall = determine_overall_status(results)
    recommendations = generate_recommendations(results)

    ok_count = sum(1 for r in results if r.status == "OK")
    degraded_count = sum(1 for r in results if r.status == "SLOW")
    down_count = sum(1 for r in results if r.status in ["ERROR", "AUTH_FAILED", "TIMEOUT"])

    return PlatformHealthReport(
        overall_status=overall,
        checked_at=datetime.now().isoformat(),
        total_endpoints=len(results),
        ok_count=ok_count,
        degraded_count=degraded_count,
        down_count=down_count,
        endpoint_results=results,
        recommendations=recommendations,
    )


def format_health_report(report: PlatformHealthReport) -> str:
    """Format a health report for display in a support console."""
    lines = [
        f"=== Platform Health Report ===",
        f"Status: {report.overall_status}",
        f"Checked at: {report.checked_at}",
        f"Endpoints: {report.total_endpoints} total | {report.ok_count} OK | "
        f"{report.degraded_count} SLOW | {report.down_count} DOWN",
        "",
        "--- Endpoint Results ---",
    ]
    for r in report.endpoint_results:
        rt = f"{r.response_time_ms:.0f}ms" if r.response_time_ms else "N/A"
        lines.append(f"  [{r.status}] {r.endpoint} — {rt} — HTTP {r.http_status_code or 'N/A'}")
        if r.error_message:
            lines.append(f"         Error: {r.error_message}")

    lines.append("")
    lines.append("--- Recommendations ---")
    for rec in report.recommendations:
        lines.append(f"  • {rec}")

    return "\n".join(lines)

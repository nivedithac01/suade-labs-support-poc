"""
Tests for platform_health_monitor.py
Covers response time evaluation, endpoint status simulation,
overall health determination, recommendations, and report formatting.
"""

import pytest
from platform_health_monitor import (
    evaluate_response_time,
    simulate_endpoint_check,
    determine_overall_status,
    generate_recommendations,
    run_platform_health_check,
    format_health_report,
    EndpointResult,
    PlatformHealthReport,
    RESPONSE_TIME_WARNING_MS,
    RESPONSE_TIME_CRITICAL_MS,
)


# ── evaluate_response_time ────────────────────────────────────────────────────

class TestEvaluateResponseTime:
    def test_fast_response_is_ok(self):
        assert evaluate_response_time(200) == "OK"

    def test_at_warning_boundary_is_ok(self):
        assert evaluate_response_time(RESPONSE_TIME_WARNING_MS) == "OK"

    def test_just_above_warning_is_slow(self):
        assert evaluate_response_time(RESPONSE_TIME_WARNING_MS + 1) == "SLOW"

    def test_at_critical_boundary_is_slow(self):
        assert evaluate_response_time(RESPONSE_TIME_CRITICAL_MS) == "SLOW"

    def test_above_critical_is_error(self):
        assert evaluate_response_time(RESPONSE_TIME_CRITICAL_MS + 1) == "ERROR"

    def test_zero_response_is_ok(self):
        assert evaluate_response_time(0) == "OK"


# ── simulate_endpoint_check ───────────────────────────────────────────────────

class TestSimulateEndpointCheck:
    def test_healthy_endpoint(self):
        result = simulate_endpoint_check("/api/health", mock_response_time_ms=150, mock_status_code=200)
        assert result.status == "OK"
        assert result.http_status_code == 200

    def test_slow_endpoint(self):
        result = simulate_endpoint_check("/api/submit", mock_response_time_ms=2000, mock_status_code=200)
        assert result.status == "SLOW"

    def test_auth_failure(self):
        result = simulate_endpoint_check("/api/reports", mock_status_code=401)
        assert result.status == "AUTH_FAILED"
        assert result.http_status_code == 401

    def test_server_error(self):
        result = simulate_endpoint_check("/api/validate", mock_status_code=500)
        assert result.status == "ERROR"
        assert result.http_status_code == 500

    def test_mock_error_message(self):
        result = simulate_endpoint_check("/api/submit", mock_error="Connection timeout")
        assert result.status == "ERROR"
        assert result.error_message == "Connection timeout"

    def test_default_healthy_result(self):
        result = simulate_endpoint_check("/api/health")
        assert result.status == "OK"
        assert result.http_status_code == 200

    def test_endpoint_name_preserved(self):
        result = simulate_endpoint_check("/api/mifid/submit")
        assert result.endpoint == "/api/mifid/submit"


# ── determine_overall_status ──────────────────────────────────────────────────

class TestDetermineOverallStatus:
    def test_all_ok_is_healthy(self):
        results = [
            EndpointResult("/api/1", "OK", 100, 200),
            EndpointResult("/api/2", "OK", 150, 200),
        ]
        assert determine_overall_status(results) == "HEALTHY"

    def test_one_slow_is_degraded(self):
        results = [
            EndpointResult("/api/1", "OK", 100, 200),
            EndpointResult("/api/2", "SLOW", 1500, 200),
        ]
        assert determine_overall_status(results) == "DEGRADED"

    def test_one_error_out_of_three_is_degraded(self):
        results = [
            EndpointResult("/api/1", "OK", 100, 200),
            EndpointResult("/api/2", "OK", 120, 200),
            EndpointResult("/api/3", "ERROR", None, 500),
        ]
        assert determine_overall_status(results) == "DEGRADED"

    def test_majority_down_is_down(self):
        results = [
            EndpointResult("/api/1", "ERROR", None, 500),
            EndpointResult("/api/2", "ERROR", None, 500),
            EndpointResult("/api/3", "OK", 100, 200),
        ]
        assert determine_overall_status(results) == "DOWN"

    def test_empty_results_is_unknown(self):
        assert determine_overall_status([]) == "UNKNOWN"

    def test_all_auth_failures_is_down(self):
        results = [
            EndpointResult("/api/1", "AUTH_FAILED", 50, 401),
            EndpointResult("/api/2", "AUTH_FAILED", 50, 401),
        ]
        assert determine_overall_status(results) == "DOWN"


# ── generate_recommendations ──────────────────────────────────────────────────

class TestGenerateRecommendations:
    def test_healthy_has_no_action_recommendation(self):
        results = [EndpointResult("/api/1", "OK", 100, 200)]
        recs = generate_recommendations(results)
        assert any("No action" in r for r in recs)

    def test_auth_failure_recommendation(self):
        results = [EndpointResult("/api/1", "AUTH_FAILED", 50, 401, "Token expired")]
        recs = generate_recommendations(results)
        assert any("Authentication" in r or "token" in r.lower() for r in recs)

    def test_server_error_recommendation(self):
        results = [EndpointResult("/api/1", "ERROR", None, 500, "Internal error")]
        recs = generate_recommendations(results)
        assert any("engineering" in r.lower() or "escalate" in r.lower() for r in recs)

    def test_slow_endpoint_recommendation(self):
        results = [EndpointResult("/api/1", "SLOW", 2000, 200)]
        recs = generate_recommendations(results)
        assert any("degradation" in r.lower() or "performance" in r.lower() or "slow" in r.lower() for r in recs)


# ── run_platform_health_check ─────────────────────────────────────────────────

class TestRunPlatformHealthCheck:
    def test_all_healthy_endpoints(self):
        configs = [
            {"endpoint": "/api/health", "mock_response_time_ms": 100, "mock_status_code": 200},
            {"endpoint": "/api/submit", "mock_response_time_ms": 200, "mock_status_code": 200},
        ]
        report = run_platform_health_check(configs)
        assert report.overall_status == "HEALTHY"
        assert report.ok_count == 2
        assert report.down_count == 0

    def test_mixed_health_report(self):
        configs = [
            {"endpoint": "/api/health", "mock_response_time_ms": 100, "mock_status_code": 200},
            {"endpoint": "/api/status", "mock_response_time_ms": 120, "mock_status_code": 200},
            {"endpoint": "/api/submit", "mock_status_code": 401},
        ]
        report = run_platform_health_check(configs)
        assert report.overall_status == "DEGRADED"
        assert report.down_count >= 1

    def test_report_has_recommendations(self):
        configs = [
            {"endpoint": "/api/validate", "mock_error": "Connection refused"},
        ]
        report = run_platform_health_check(configs)
        assert len(report.recommendations) > 0

    def test_total_endpoints_count(self):
        configs = [
            {"endpoint": f"/api/endpoint{i}"} for i in range(5)
        ]
        report = run_platform_health_check(configs)
        assert report.total_endpoints == 5


# ── format_health_report ──────────────────────────────────────────────────────

class TestFormatHealthReport:
    def test_format_contains_status(self):
        configs = [{"endpoint": "/api/health", "mock_response_time_ms": 100, "mock_status_code": 200}]
        report = run_platform_health_check(configs)
        formatted = format_health_report(report)
        assert "HEALTHY" in formatted or "DEGRADED" in formatted or "DOWN" in formatted

    def test_format_contains_endpoint(self):
        configs = [{"endpoint": "/api/mifid/submit", "mock_response_time_ms": 100, "mock_status_code": 200}]
        report = run_platform_health_check(configs)
        formatted = format_health_report(report)
        assert "/api/mifid/submit" in formatted

    def test_format_contains_recommendations_section(self):
        configs = [{"endpoint": "/api/health"}]
        report = run_platform_health_check(configs)
        formatted = format_health_report(report)
        assert "Recommendation" in formatted

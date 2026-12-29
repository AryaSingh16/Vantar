from __future__ import annotations

import time
from typing import Dict, Any

try:
    from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

if PROMETHEUS_AVAILABLE:
    EVENTS_TOTAL = Counter(
        "vantar_events_total",
        "Total count of raw events ingested into Vantar pipeline",
        ["event_type", "status"]
    )
    SCORING_LATENCY_SECONDS = Histogram(
        "vantar_scoring_latency_seconds",
        "Latency distribution of ML & heuristic risk scoring in seconds",
        buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)
    )
    DLQ_TOTAL = Counter(
        "vantar_dlq_total",
        "Total count of poison pill / permanently failed events routed to Dead Letter Queue (DLQ)",
        ["reason"]
    )
    ALERTS_TOTAL = Counter(
        "vantar_alerts_total",
        "Total count of correlated security and fraud alerts generated",
        ["severity"]
    )
else:
    # Lightweight fallback in case library is missing
    EVENTS_TOTAL = None
    SCORING_LATENCY_SECONDS = None
    DLQ_TOTAL = None
    ALERTS_TOTAL = None

def record_event_ingested(event_type: str = "UNKNOWN", status: str = "success"):
    if EVENTS_TOTAL:
        EVENTS_TOTAL.labels(event_type=event_type, status=status).inc()

def record_scoring_latency(duration_seconds: float):
    if SCORING_LATENCY_SECONDS:
        SCORING_LATENCY_SECONDS.observe(duration_seconds)

def record_dlq_event(reason: str = "unknown"):
    if DLQ_TOTAL:
        DLQ_TOTAL.labels(reason=reason).inc()

def record_alert_generated(severity: str = "MEDIUM"):
    if ALERTS_TOTAL:
        ALERTS_TOTAL.labels(severity=severity.upper()).inc()

def get_metrics_output() -> tuple[bytes, str]:
    if PROMETHEUS_AVAILABLE:
        return generate_latest(), CONTENT_TYPE_LATEST
    # Plaintext fallback
    output = b"# HELP vantar_events_total Total events\n# TYPE vantar_events_total counter\nvantar_events_total 0\n"
    return output, "text/plain; version=0.0.4; charset=utf-8"

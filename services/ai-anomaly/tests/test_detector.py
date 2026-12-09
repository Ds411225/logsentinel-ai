import random

from app.detector import AnomalyDetector, Window
from app.summarizer import rule_based_summary


def normal_window(i: int, service: str = "checkout") -> Window:
    rnd = random.Random(i)
    return Window(service, str(i), count=1000 + rnd.uniform(-50, 50),
                  error_rate=0.02 + rnd.uniform(-0.005, 0.005),
                  p95_latency_ms=150 + rnd.uniform(-10, 10))


def test_normal_traffic_is_not_flagged():
    det = AnomalyDetector(min_samples=30)
    flagged = [det.evaluate(normal_window(i)) for i in range(80)]
    assert sum(a is not None for a in flagged[40:]) == 0


def test_incident_is_flagged_with_reason():
    det = AnomalyDetector(min_samples=30)
    for i in range(60):
        det.evaluate(normal_window(i))
    incident = Window("checkout", "incident", count=1000, error_rate=0.45, p95_latency_ms=950,
                      top_errors=["connection refused to postgres:5432"])
    anomaly = det.evaluate(incident)
    assert anomaly is not None
    assert any(r.startswith("error_rate") for r in anomaly.reasons)
    assert any(r.startswith("p95_latency_ms") for r in anomaly.reasons)


def test_fallback_zscore_before_min_samples():
    det = AnomalyDetector(min_samples=30)
    for i in range(10):
        det.evaluate(normal_window(i))
    anomaly = det.evaluate(Window("checkout", "x", 1000, 0.5, 900))
    assert anomaly is not None and anomaly.score == 1.0


def test_rule_based_summary_in_portuguese():
    det = AnomalyDetector(min_samples=30)
    for i in range(60):
        det.evaluate(normal_window(i, "payments"))
    anomaly = det.evaluate(Window("payments", "t", 1000, 0.4, 900, ["timeout calling upstream"]))
    text = rule_based_summary(anomaly)
    assert "payments" in text and "Próximo passo" in text

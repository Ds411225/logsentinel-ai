"""API do serviço de IA: avalia janelas de logs, expõe métricas e lista anomalias."""
from __future__ import annotations

import asyncio
import logging
import os
from collections import deque
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, generate_latest

from .detector import AnomalyDetector
from .es_client import fetch_windows
from .summarizer import summarize

ES_URL = os.getenv("ES_URL", "http://elasticsearch:9200")
ES_INDEX = os.getenv("ES_INDEX", "logs-*")
WINDOW_SECONDS = int(os.getenv("WINDOW_SECONDS", "60"))
INTERVAL_SECONDS = int(os.getenv("INTERVAL_SECONDS", "30"))
ES_AUTH = (os.getenv("ES_USER"), os.getenv("ES_PASSWORD")) if os.getenv("ES_USER") else None
ES_VERIFY = os.getenv("ES_CA_CERT", True)

log = logging.getLogger("ai-anomaly")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

ANOMALY_SCORE = Gauge("logsentinel_anomaly_score", "Score da última janela (0..1)", ["service"])
ANOMALIES = Counter("logsentinel_anomalies_total", "Anomalias detectadas", ["service"])
ERROR_RATE = Gauge("logsentinel_error_rate", "Taxa de erro da janela", ["service"])
P95 = Gauge("logsentinel_p95_latency_ms", "Latência p95 da janela", ["service"])
LOG_VOLUME = Gauge("logsentinel_log_volume", "Logs na janela", ["service"])

detector = AnomalyDetector()
recent: deque[dict] = deque(maxlen=50)


async def loop() -> None:
    while True:
        try:
            windows = await asyncio.to_thread(fetch_windows, ES_URL, ES_INDEX, WINDOW_SECONDS, ES_AUTH, ES_VERIFY)
            for w in windows:
                ERROR_RATE.labels(w.service).set(w.error_rate)
                P95.labels(w.service).set(w.p95_latency_ms)
                LOG_VOLUME.labels(w.service).set(w.count)
                anomaly = detector.evaluate(w)
                ANOMALY_SCORE.labels(w.service).set(anomaly.score if anomaly else 0.0)
                if anomaly:
                    ANOMALIES.labels(w.service).inc()
                    summary = await asyncio.to_thread(summarize, anomaly)
                    recent.appendleft({
                        "service": w.service, "window_end": w.end, "score": round(anomaly.score, 3),
                        "reasons": anomaly.reasons, "summary": summary,
                    })
                    log.warning("anomalia em %s: %s", w.service, summary)
        except Exception as exc:  # noqa: BLE001 - o loop deve sobreviver a falhas do ES
            log.error("falha ao avaliar janelas: %s", exc)
        await asyncio.sleep(INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(_: FastAPI):
    task = asyncio.create_task(loop())
    yield
    task.cancel()


app = FastAPI(title="LogSentinel AI - anomaly service", lifespan=lifespan)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/anomalies")
def anomalies() -> list[dict]:
    return list(recent)


@app.get("/metrics")
def metrics() -> PlainTextResponse:
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)

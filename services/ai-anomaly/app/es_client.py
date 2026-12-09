"""Busca no Elasticsearch as métricas agregadas por serviço na última janela."""
from __future__ import annotations

import requests

from .detector import Window


def fetch_windows(es_url: str, index: str, window_seconds: int, auth: tuple[str, str] | None = None,
                  verify: bool | str = True) -> list[Window]:
    query = {
        "size": 0,
        "query": {"range": {"@timestamp": {"gte": f"now-{window_seconds}s", "lte": "now"}}},
        "aggs": {
            "by_service": {
                "terms": {"field": "service.keyword", "size": 50},
                "aggs": {
                    "errors": {"filter": {"term": {"level.keyword": "ERROR"}}},
                    "p95": {"percentiles": {"field": "latency_ms", "percents": [95]}},
                    "top_errors": {
                        "filter": {"term": {"level.keyword": "ERROR"}},
                        "aggs": {"msgs": {"terms": {"field": "message.keyword", "size": 3}}},
                    },
                },
            }
        },
    }
    resp = requests.post(f"{es_url}/{index}/_search", json=query, auth=auth, verify=verify, timeout=15)
    resp.raise_for_status()
    end = resp.headers.get("Date", "agora")
    windows = []
    for b in resp.json()["aggregations"]["by_service"]["buckets"]:
        count = b["doc_count"]
        p95 = b["p95"]["values"].get("95.0") or 0.0
        windows.append(Window(
            service=b["key"],
            end=end,
            count=float(count),
            error_rate=(b["errors"]["doc_count"] / count) if count else 0.0,
            p95_latency_ms=float(p95),
            top_errors=[m["key"] for m in b["top_errors"]["msgs"]["buckets"]],
        ))
    return windows

"""Gerador de logs JSON que simula microsserviços e injeta falhas (chaos).

Variáveis de ambiente:
  SERVICES        lista de serviços separados por vírgula
  RATE_PER_SEC    logs por segundo (padrão 20)
  CHAOS_EVERY     a cada N segundos inicia um incidente (padrão 300, 0 desliga)
  CHAOS_DURATION  duração do incidente em segundos (padrão 60)
"""
import json
import os
import random
import sys
import time
from datetime import datetime, timezone

SERVICES = os.getenv("SERVICES", "checkout,payments,catalog,auth").split(",")
RATE = float(os.getenv("RATE_PER_SEC", "20"))
CHAOS_EVERY = int(os.getenv("CHAOS_EVERY", "300"))
CHAOS_DURATION = int(os.getenv("CHAOS_DURATION", "60"))

PATHS = ["/api/v1/orders", "/api/v1/items", "/api/v1/login", "/api/v1/pay", "/health"]
INCIDENT_MESSAGES = [
    "connection refused to postgres:5432",
    "timeout calling upstream payments-gateway after 5000ms",
    "OOMKilled: container exceeded memory limit",
    "circuit breaker OPEN for dependency inventory",
]


def build_event(service: str, incident_target: str | None) -> dict:
    in_incident = service == incident_target
    error_prob = 0.45 if in_incident else 0.02
    is_error = random.random() < error_prob
    latency = random.gauss(900 if in_incident else 120, 150 if in_incident else 30)
    status = random.choice([500, 502, 503, 504]) if is_error else random.choice([200, 200, 200, 201, 204])
    message = random.choice(INCIDENT_MESSAGES) if (in_incident and is_error) else "request completed"
    return {
        "@timestamp": datetime.now(timezone.utc).isoformat(),
        "service": service,
        "level": "ERROR" if is_error else "INFO",
        "method": random.choice(["GET", "POST"]),
        "path": random.choice(PATHS),
        "status": status,
        "latency_ms": max(1, round(latency, 1)),
        "message": message,
        "pod": f"{service}-{random.randint(1, 3)}",
    }


def main() -> None:
    start = time.time()
    interval = 1.0 / RATE if RATE > 0 else 1.0
    while True:
        elapsed = time.time() - start
        target = None
        if CHAOS_EVERY > 0 and (elapsed % CHAOS_EVERY) > (CHAOS_EVERY - CHAOS_DURATION):
            target = SERVICES[int(elapsed // CHAOS_EVERY) % len(SERVICES)]
        print(json.dumps(build_event(random.choice(SERVICES), target)), flush=True)
        time.sleep(interval)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)

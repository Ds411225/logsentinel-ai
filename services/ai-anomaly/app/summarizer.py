"""Gera um resumo do incidente em português.

Se LLM_API_URL e LLM_API_KEY estiverem definidos, usa qualquer API compatível com
OpenAI Chat Completions. Sem isso, gera um resumo por regras, para que a demo
funcione sem chave nenhuma.
"""
from __future__ import annotations

import os

import requests

from .detector import Anomaly

RUNBOOKS = {
    "error_rate": "Verificar os últimos deploys do serviço, dependências externas (banco, filas) e fazer rollback via ArgoCD se o erro começou após uma versão nova.",
    "p95_latency_ms": "Checar saturação de CPU/memória dos pods, HPA e latência das dependências; considerar escalar réplicas.",
    "count": "Investigar picos de tráfego ou loops de retry; validar rate limiting no Ingress/Route.",
}


def _prompt(anomaly: Anomaly) -> str:
    w = anomaly.window
    errors = "\n".join(f"- {e}" for e in w.top_errors) or "- (sem mensagens de erro)"
    return (
        "Você é um SRE. Explique em até 4 frases, em português, o que provavelmente está acontecendo "
        "e sugira o próximo passo.\n"
        f"Serviço: {w.service}\nJanela até: {w.end}\nLogs: {w.count:.0f}\n"
        f"Taxa de erro: {w.error_rate:.1%}\nLatência p95: {w.p95_latency_ms:.0f} ms\n"
        f"Desvios detectados:\n" + "\n".join(f"- {r}" for r in anomaly.reasons) +
        f"\nMensagens de erro mais frequentes:\n{errors}"
    )


def rule_based_summary(anomaly: Anomaly) -> str:
    w = anomaly.window
    parts = [f"Anomalia no serviço {w.service}: taxa de erro {w.error_rate:.1%}, latência p95 {w.p95_latency_ms:.0f} ms."]
    if w.top_errors:
        parts.append(f"Erro mais frequente: \"{w.top_errors[0]}\".")
    for name in ("error_rate", "p95_latency_ms", "count"):
        if any(r.startswith(name) for r in anomaly.reasons):
            parts.append(f"Próximo passo: {RUNBOOKS[name]}")
            break
    return " ".join(parts)


def summarize(anomaly: Anomaly) -> str:
    url, key = os.getenv("LLM_API_URL"), os.getenv("LLM_API_KEY")
    if not (url and key):
        return rule_based_summary(anomaly)
    try:
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": os.getenv("LLM_MODEL", "gpt-4o-mini"),
                "messages": [{"role": "user", "content": _prompt(anomaly)}],
                "temperature": 0.2,
            },
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:  # a demo nunca deve parar por falha da LLM
        return rule_based_summary(anomaly)

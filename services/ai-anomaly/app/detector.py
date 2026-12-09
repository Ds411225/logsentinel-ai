"""Detecção de anomalias em janelas de logs agregadas por serviço.

Cada janela vira um vetor de features (volume, taxa de erro, latência p95).
Um IsolationForest é treinado com o histórico recente de cada serviço. Enquanto
não há histórico suficiente, um z-score simples faz o papel de fallback.
"""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field

import numpy as np
from sklearn.ensemble import IsolationForest

FEATURES = ("count", "error_rate", "p95_latency_ms")


@dataclass
class Window:
    service: str
    end: str
    count: float
    error_rate: float
    p95_latency_ms: float
    top_errors: list[str] = field(default_factory=list)

    def vector(self) -> list[float]:
        return [self.count, self.error_rate, self.p95_latency_ms]


@dataclass
class Anomaly:
    window: Window
    score: float
    reasons: list[str]


class AnomalyDetector:
    def __init__(self, history: int = 240, min_samples: int = 30,
                 contamination: float = 0.02, z_threshold: float = 3.0, seed: int = 42):
        self.history = defaultdict(lambda: deque(maxlen=history))
        self.min_samples = min_samples
        self.contamination = contamination
        self.z_threshold = z_threshold
        self.seed = seed

    def _reasons(self, window: Window, past: np.ndarray) -> tuple[list[str], float]:
        """Explica quais features fugiram do normal e devolve o maior |z| encontrado."""
        reasons, max_z = [], 0.0
        mean, std = past.mean(axis=0), past.std(axis=0) + 1e-9
        for i, name in enumerate(FEATURES):
            z = (window.vector()[i] - mean[i]) / std[i]
            max_z = max(max_z, abs(z))
            if abs(z) >= self.z_threshold:
                direction = "acima" if z > 0 else "abaixo"
                reasons.append(f"{name} {direction} do normal (z={z:.1f}, valor={window.vector()[i]:.2f}, média={mean[i]:.2f})")
        return reasons, max_z

    def evaluate(self, window: Window) -> Anomaly | None:
        """Avalia a janela contra o histórico do serviço e depois a adiciona ao histórico."""
        past_list = list(self.history[window.service])
        self.history[window.service].append(window.vector())
        if len(past_list) < 5:
            return None
        past = np.array(past_list)
        reasons, max_z = self._reasons(window, past)

        if len(past_list) < self.min_samples:
            return Anomaly(window, score=1.0, reasons=reasons) if reasons else None

        model = IsolationForest(contamination=self.contamination, random_state=self.seed)
        model.fit(past)
        # score_samples: quanto menor, mais anômalo. Convertemos para 0..1 (maior = mais anômalo).
        raw = float(model.score_samples([window.vector()])[0])
        score = float(np.clip(-raw, 0.0, 1.0))
        is_outlier = model.predict([window.vector()])[0] == -1
        # O IsolationForest só divide dentro da faixa já vista; valores muito fora dela
        # podem cair numa folha "normal". Por isso um desvio extremo (2x o limiar de z)
        # também conta como anomalia, sempre com as razões explicadas.
        if reasons and (is_outlier or max_z >= 2 * self.z_threshold):
            return Anomaly(window, score=max(score, min(1.0, max_z / 10)), reasons=reasons)
        return None

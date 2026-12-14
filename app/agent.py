"""Agent « pré-entraîné » fourni pour le TP — ne pas modifier.

Q-network linéaire : Q(s) = W·s + b, action = argmax_a Q(s)[a].
Dans un vrai projet, ce serait ton DQN chargé avec torch.load(...).
"""

from __future__ import annotations

import json
from pathlib import Path


class LinearQAgent:
    def __init__(self, W: list[list[float]], b: list[float], name: str = "agent"):
        self.W = W
        self.b = b
        self.name = name

    @classmethod
    def load(cls, path: str | Path) -> LinearQAgent:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data["W"], data["b"], data.get("name", "agent"))

    def q_values(self, obs: list[float]) -> list[float]:
        if len(obs) != len(self.W[0]):
            raise ValueError(f"Observation de taille {len(obs)}, attendu {len(self.W[0])}")
        return [sum(w * x for w, x in zip(row, obs)) + bias for row, bias in zip(self.W, self.b)]

    def act(self, obs: list[float]) -> int:
        q = self.q_values(obs)
        return q.index(max(q))

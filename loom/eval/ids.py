"""Classification metrics for labelled traffic (IDS work).

A classifier is any callable from a feature dict to a label. Provided baselines are
deliberately dumb: the point is to have a number a trained model must beat, and a
scorer that does not care whether the predictor is a model, a rule, or a stub.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Sequence

Predictor = Callable[[Dict[str, Any]], str]


def evaluate(labels: Sequence[str], predictions: Sequence[str], positive: str = "attack") -> Dict[str, Any]:
    if len(labels) != len(predictions):
        raise ValueError(f"{len(labels)} labels but {len(predictions)} predictions")

    tp = sum(1 for y, p in zip(labels, predictions) if y == positive and p == positive)
    fp = sum(1 for y, p in zip(labels, predictions) if y != positive and p == positive)
    fn = sum(1 for y, p in zip(labels, predictions) if y == positive and p != positive)
    tn = sum(1 for y, p in zip(labels, predictions) if y != positive and p != positive)

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / len(labels) if labels else 0.0

    return {
        "n": len(labels),
        "positive": positive,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "accuracy": round(accuracy, 4),
    }


def load_labelled(path: str | Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def run(rows: Iterable[Dict[str, Any]], predict: Predictor, positive: str = "attack") -> Dict[str, Any]:
    materialised = list(rows)
    labels = [str(row.get("label", "")) for row in materialised]
    predictions = [str(predict(row.get("features") or row)) for row in materialised]
    result = evaluate(labels, predictions, positive=positive)
    result["errors"] = [
        {"label": label, "predicted": pred}
        for label, pred in zip(labels, predictions)
        if label != pred
    ][:20]
    return result


def rule_baseline(features: Dict[str, Any], threshold: int = 20) -> str:
    """Flags a flow with many distinct ports or a very high packet rate.

    Written to be beaten. If a model cannot beat this, the model has not learned
    anything worth shipping.
    """
    ports = int(features.get("distinct_ports", 0) or 0)
    packets = int(features.get("packets", 0) or 0)
    if ports >= threshold:
        return "attack"
    if packets > 50000:
        return "attack"
    return "normal"

"""Deterministic suite generation.

Hand-writing hundreds of cases invites copy-paste errors and contamination. These
generators compute every expected answer from the generated inputs, with a fixed
seed, so a suite is reproducible and its answers are derived rather than asserted.

    python -m loom.eval generate --suite math --count 120 --out evals/math.jsonl
"""

from __future__ import annotations

import ipaddress
import json
import random
import string
from pathlib import Path
from typing import Callable, Dict, List, Sequence

Rng = random.Random
Builder = Callable[[Rng, int], Dict[str, object]]

WORDS = ("loom", "weft", "shuttle", "thread", "fabric", "warp", "selvage", "heddle")


def _instruction(rng: Rng, index: int) -> Dict[str, object]:
    word = rng.choice(WORDS)
    token = f"{word.upper()}-{rng.randint(1000, 9999)}"
    return {
        "id": f"ins-{index}",
        "task": "instruction",
        "prompt": f"Reply with exactly this token and nothing else: {token}",
        "expected": token,
        "checks": [{"kind": "exact"}],
    }


def _multiply(rng: Rng, index: int) -> Dict[str, object]:
    a, b = rng.randint(11, 99), rng.randint(11, 99)
    return {
        "id": f"math-mul-{index}",
        "task": "math",
        "prompt": f"What is {a} * {b}? Answer with the number only.",
        "expected": str(a * b),
        "checks": [{"kind": "numeric_close", "value": a * b}],
    }


def _percentage(rng: Rng, index: int) -> Dict[str, object]:
    pct = rng.choice((5, 10, 15, 20, 25, 40, 75))
    total = rng.randrange(20, 400, 20)
    answer = total * pct // 100
    return {
        "id": f"math-pct-{index}",
        "task": "math",
        "prompt": f"What is {pct}% of {total}? Answer with the number only.",
        "expected": str(answer),
        "checks": [{"kind": "numeric_close", "value": answer}],
    }


def _rate(rng: Rng, index: int) -> Dict[str, object]:
    rps = rng.choice((50, 120, 250, 400))
    seconds = rng.choice((60, 120, 240, 600))
    answer = rps * seconds
    minutes = seconds // 60
    return {
        "id": f"math-rate-{index}",
        "task": "math",
        "prompt": (
            f"A service handles {rps} requests per second. How many requests in "
            f"{minutes} minutes? Answer with the number only."
        ),
        "expected": str(answer),
        "checks": [{"kind": "numeric_close", "value": answer}],
    }


def _firewall(rng: Rng, index: int) -> Dict[str, object]:
    network = ipaddress.ip_network(f"10.{rng.randint(0, 255)}.0.0/16")
    port = rng.choice((22, 443, 5432, 8087, 11434))
    inside = network[rng.randint(1, 200)]
    allowed = rng.random() < 0.5
    if allowed:
        question, answer = f"{inside} (inside {network})", "yes"
    else:
        outside = ipaddress.ip_address(f"172.16.{rng.randint(0, 255)}.{rng.randint(1, 254)}")
        question, answer = f"{outside} (not in {network})", "no"
    return {
        "id": f"sec-fw-{index}",
        "task": "security",
        "prompt": (
            f"A firewall allows traffic to port {port} only from {network}. "
            f"Is {question} allowed to connect to port {port}? Answer yes or no, then one sentence."
        ),
        "expected": answer,
        "checks": [{"kind": "regex", "pattern": f"^\\s*{answer}\\b"}],
    }


def _json_spec(rng: Rng, index: int) -> Dict[str, object]:
    key_a = rng.choice(WORDS)
    key_b = f"port_{rng.randint(1000, 9999)}"
    value = rng.randint(1, 9999)
    return {
        "id": f"fmt-json-{index}",
        "task": "format",
        "prompt": (
            f"Return only a JSON object with keys {key_a} and {key_b}, "
            f"where {key_a} is the word '{key_a}' and {key_b} is {value}."
        ),
        "expected": "",
        "checks": [{"kind": "json_fields", "fields": [key_a, key_b]}],
    }


def _code_add(rng: Rng, index: int) -> Dict[str, object]:
    name = "".join(rng.choice(string.ascii_lowercase) for _ in range(rng.randint(3, 6)))
    return {
        "id": f"code-add-{index}",
        "task": "code",
        "prompt": f"Write a Python function {name}(a, b) that returns the sum. Output only the code.",
        "expected": "",
        "checks": [
            {"kind": "python_ast", "function": name},
            {"kind": "regex", "pattern": "return\\s+(a\\s*\\+\\s*b|b\\s*\\+\\s*a)"},
        ],
    }


SUITES: Dict[str, Sequence[Builder]] = {
    "instruction": (_instruction,),
    "math": (_multiply, _percentage, _rate),
    "security": (_firewall,),
    "format": (_json_spec,),
    "code": (_code_add,),
}


def generate(suite: str, count: int, seed: int = 7) -> List[Dict[str, object]]:
    builders = SUITES.get(suite)
    if not builders:
        raise ValueError(f"unknown suite '{suite}'. Known: {', '.join(sorted(SUITES))}")
    rng = Rng(seed)
    return [dict(builders[index % len(builders)](rng, index)) for index in range(count)]


def write_jsonl(rows: Sequence[Dict[str, object]], path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
    return target

"""Curated training sources with licence and purpose gates.

Nothing here downloads anything. This is the allow-list the dataset pipeline
consults before pulling a corpus, plus the two checks that matter in practice:

* licence state — an unverified corpus is not "probably fine", it is blocked
  until an operator records a decision;
* purpose — network-security corpora are admitted for defensive evaluation
  (IDS, anomaly detection, hardening) and nothing else.

Adding a source is a deliberate edit to this file, with a licence and a reason.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

LICENSED = "verified"
UNVERIFIED = "unverified"
REJECTED = "rejected"


class SourceError(ValueError):
    """Raised when a source is unknown, unlicensed, or used for the wrong purpose."""


@dataclass(frozen=True)
class Source:
    name: str
    hf_id: str
    task: str
    licence: str
    licence_state: str = UNVERIFIED
    commercial_ok: bool = False
    purpose: str = "general"
    defensive_only: bool = False
    size_hint: str = ""
    notes: str = ""

    def summarise(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "hf_id": self.hf_id,
            "task": self.task,
            "licence": self.licence,
            "licence_state": self.licence_state,
            "commercial_ok": self.commercial_ok,
            "purpose": self.purpose,
            "defensive_only": self.defensive_only,
            "size_hint": self.size_hint,
        }


# Network-security corpora. Research licences: usable for evaluation on networks
# you operate; not redistributable, so commercial_ok stays False.
SECURITY_SOURCES: Dict[str, Source] = {
    "cic-ids2017": Source(
        name="cic-ids2017",
        hf_id="lacg030175/CICIDS2017",
        task="intrusion-detection",
        licence="CIC research licence (non-commercial)",
        licence_state=UNVERIFIED,
        purpose="defensive",
        defensive_only=True,
        size_hint="~50M flows, 3 GB",
        notes="Flow features and labels for IDS training. Confirm the mirror's terms.",
    ),
    "nsl-kdd": Source(
        name="nsl-kdd",
        hf_id="KDD-Data/NSL-KDD",
        task="intrusion-detection",
        licence="Research/academic use",
        licence_state=UNVERIFIED,
        purpose="defensive",
        defensive_only=True,
        size_hint="~150k records",
        notes="Legacy but useful as a regression baseline, not as modern signal.",
    ),
    "unsw-nb15": Source(
        name="unsw-nb15",
        hf_id="Mireu-Lab/UNSW-NB15",
        task="intrusion-detection",
        licence="UNSW research licence",
        licence_state=UNVERIFIED,
        purpose="defensive",
        defensive_only=True,
        size_hint="~2.5M records",
        notes="Modern mix of normal and attack traffic; strong IDS benchmark.",
    ),
    "adfa-ld": Source(
        name="adfa-ld",
        hf_id="",
        task="host-anomaly-detection",
        licence="Research licence (UNSW Canberra)",
        licence_state=UNVERIFIED,
        purpose="defensive",
        defensive_only=True,
        size_hint="~6k traces",
        notes="Host-level syscall traces; no canonical HF mirror, fetch from the authors.",
    ),
}

# General instruction data. State is UNVERIFIED until someone records the licence
# they actually read on the dataset card; the gate blocks otherwise.
GENERAL_SOURCES: Dict[str, Source] = {
    "ultrachat-200k": Source(
        name="ultrachat-200k",
        hf_id="HuggingFaceH4/ultrachat_200k",
        task="instruction",
        licence="MIT (per dataset card - confirm before use)",
        licence_state=UNVERIFIED,
        size_hint="~200k conversations",
        notes="Broad multi-turn instruction data; strong generalist base.",
    ),
    "openhermes-2.5": Source(
        name="openhermes-2.5",
        hf_id="teknium/OpenHermes-2.5",
        task="instruction",
        licence="Apache-2.0 (per dataset card - confirm before use)",
        licence_state=UNVERIFIED,
        size_hint="~1M examples",
        notes="Mostly synthetic, GPT-4 derived: check the distillation terms you accept.",
    ),
    "orca-math-200k": Source(
        name="orca-math-200k",
        hf_id="microsoft/orca-math-word-problems-200k",
        task="math",
        licence="MIT (per dataset card - confirm before use)",
        licence_state=UNVERIFIED,
        size_hint="~200k problems",
        notes="Step-by-step math; good for verifiable-reasoning evals.",
    ),
    "codefeedback": Source(
        name="codefeedback",
        hf_id="m-a-p/CodeFeedback-Filtered-Instruction",
        task="code",
        licence="Mixed; per-example provenance",
        licence_state=UNVERIFIED,
        size_hint="~150k examples",
        notes="Code instruction data. Filter for licence-compatible examples first.",
    ),
}

SOURCES: Dict[str, Source] = {**SECURITY_SOURCES, **GENERAL_SOURCES}

_FORBIDDEN_NOTE = (
    "Sources derived from another vendor's model outputs without permission, or "
    "used to remove refusal behaviour, are not admitted."
)


def get(name: str) -> Source:
    source = SOURCES.get(name.strip().lower())
    if source is None:
        raise SourceError(f"unknown source '{name}'. Known: {', '.join(sorted(SOURCES))}")
    return source


def approve(name: str, licence: str) -> Source:
    """Records an operator's licence decision for a source.

    The registry is code, so approval is an edit plus this call in a session;
    it never marks a source commercial-safe on its own.
    """
    source = get(name)
    return Source(
        **{
            **source.__dict__,
            "licence": licence,
            "licence_state": LICENSED,
            "commercial_ok": "commercial" in licence.lower() or "mit" in licence.lower() or "apache" in licence.lower(),
        }
    )


def check(name: str, purpose: str = "general", allow_unverified: bool = False) -> Source:
    """Gate a source before a download or a training run."""
    source = get(name)
    if source.licence_state == REJECTED:
        raise SourceError(f"'{name}' is rejected: {_FORBIDDEN_NOTE}")
    if source.licence_state == UNVERIFIED and not allow_unverified:
        raise SourceError(
            f"'{name}' has an unverified licence ({source.licence}). "
            "Read the dataset card, then record the decision with sources.approve(), "
            "or pass allow_unverified=True to override deliberately."
        )
    if source.defensive_only and purpose != "defensive":
        raise SourceError(
            f"'{name}' is admitted for defensive use only (IDS, anomaly detection, "
            f"hardening), not '{purpose}'."
        )
    return source


def by_task(task: str) -> List[Source]:
    return [s for s in SOURCES.values() if s.task == task]


def summary() -> List[Dict[str, object]]:
    return [source.summarise() for source in SOURCES.values()]

"""Generate si sub-package __init__.py files."""
from pathlib import Path

ROOT = Path(r"C:\Users\natsa\Documents\loom-fabric")

SUBPKG_FILES = {
    "cognition": [
        "digital_brain", "autopoietic_creator", "superintelligence_kernel",
        "blindspot_radar", "synesthesia_nooception", "human_affect_predictor",
        "reward_circuits", "humor_and_attitude",
    ],
    "memory": [
        "intelligent_forgetting", "knowledge_distiller", "unified_pool",
    ],
    "governance": [
        "evolutionary_governance", "sovereign_judge", "fiduciary_entities",
        "autonomous_evolution",
    ],
    "personas": [
        "humanity_best_friend", "humanity_exemplars", "spiritual_epistemology",
        "consultant", "planetary_human_wellness",
    ],
    "media": ["media_news_engine"],
    "evolution": ["bit_flip_rotator", "circuit_virtualizer"],
    "simulation": ["simulation_tokenization"],
}


def main() -> None:
    si = ROOT / "loom" / "si"
    for sub, files in SUBPKG_FILES.items():
        path = si / sub / "__init__.py"
        body = [
            f'"""',
            f'Sub-package: ``loom.si.{sub}``. See :mod:`loom.si` for the',
            f'public re-exports. Each individual module under this sub-package',
            f'can also be imported directly.',
            f'"""',
            f'from __future__ import annotations',
            f'',
        ]
        for f in files:
            body.append(f'from loom.si.{sub}.{f} import *  # noqa: F401,F403')
        path.write_text("\n".join(body) + "\n", encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

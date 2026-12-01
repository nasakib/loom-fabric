"""Training utilities for Loom.

Currently: teacher-to-student distillation dataset generation (see
`loom.training.distill`). Weight training itself is done with external
tooling (llama.cpp / axolotl); this package produces clean, deduplicated
datasets and manifests for it.
"""

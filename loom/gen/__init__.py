"""Local media generation for Loom.

Text uses the configured Ollama model. Images are procedural by default
(deterministic Pillow compositions) and can use an opt-in HuggingFace
diffusion backend (``loom.gen.diffusion``) when installed and enabled. Every
result reports its provenance so a model render and a procedural plate are
never confused. Videos remain procedural GIFs.
"""

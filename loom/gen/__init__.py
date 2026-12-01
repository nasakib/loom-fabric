"""Local media generation for Loom.

Text uses the configured Ollama model. Images and videos are rendered
procedurally with Pillow, deterministically from the prompt hash: same prompt,
same output. This is honest local generation, not a diffusion model.
"""

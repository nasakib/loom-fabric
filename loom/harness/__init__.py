"""Weft: the ClothOS coding harness (a small, testable agent for Loom).

Public surface:

- :class:`loom.harness.config.HarnessConfig` — settings and precedence.
- :class:`loom.harness.tools.WorkspaceTools` — workspace-scoped file/shell tools.
- :class:`loom.harness.provider.OllamaProvider` — local model access.
- :class:`loom.harness.provider.OpenRouterProvider` — OpenAI-compatible remote access.
- :class:`loom.harness.agent.HarnessAgent` — tool-calling loop.
- :class:`loom.harness.session.SessionStore` — append-only transcripts.

The CLI entry point is `weft` (alias `loomcode`), see `loom.harness.cli`.
Surface branding lives in `loom.brand`.
"""

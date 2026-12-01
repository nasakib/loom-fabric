"""ClothOS harness: a small, testable coding agent for Loom.

Public surface:

- :class:`loom.harness.config.HarnessConfig` — settings and precedence.
- :class:`loom.harness.tools.WorkspaceTools` — workspace-scoped file/shell tools.
- :class:`loom.harness.provider.OllamaProvider` — local model access.
- :class:`loom.harness.agent.HarnessAgent` — tool-calling loop.
- :class:`loom.harness.session.SessionStore` — append-only transcripts.

The CLI entry point is `loomcode` (see `loom.harness.cli`).
"""

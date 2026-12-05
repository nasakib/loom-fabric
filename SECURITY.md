# Security policy

## Supported versions

The latest minor release on `master`. Older tags receive fixes only for
authentication or credential-disclosure issues.

## Reporting

Email `security@vectorcore.holdings` with a description, impact, and a
reproduction if you have one. Do not open a public issue. Expect an
acknowledgement within five working days.

## Threat model

Loom Fabric runs on a single machine by default. The gateway (`:8002`) and the
dashboard (`:8087`) both bind loopback and trust local clients.

- **Remote access** requires the master token. It is read from
  `LOOM_MASTER_TOKEN`, else `$LOOM_HOME/master_token`, else `.loom_master_token`
  in the repository root (legacy). Send it as `Authorization: Bearer <token>` or
  `X-Fabric-Token`; `/health` and `/api/health` are unauthenticated.
- **Generated token.** Binding a non-loopback address creates
  `$LOOM_HOME/master_token` with `0600` permissions and never logs its value.
- **CORS** is an explicit origin list (loopback ports plus `LOOM_CORS_ORIGINS`),
  not a wildcard, because credentials are allowed.
- **Never commit the token.** `.loom_master_token` and `$LOOM_HOME` are ignored.
  If a token was ever committed, treat it as compromised: delete the file, delete
  `$LOOM_HOME/master_token`, restart, and use the newly generated value.
- **Shell execution.** The dashboard's shell endpoint requires the master token
  from any non-loopback client. Do not expose the dashboard port publicly: the
  endpoint is capable of arbitrary commands for an authenticated caller. The weft
  harness blocks machine-wide destructive commands and never uses `shell=True`.
- **Mutating dashboard routes.** `/api/agent/directive`, `/api/cluster/action`,
  and `/api/files/analyze` enforce `require_loopback_or_token`: loopback callers
  are trusted unless `LOOM_TRUST_LOOPBACK=0`, while non-loopback callers must
  present `X-Fabric-Token` or `Authorization: Bearer <token>` and fail closed
  with `401` when no token is configured.
- **Python execution.** The agent's code interpreter and the experimental sandbox
  evaluator are disabled by default. `LOOM_ENABLE_CODE_EXEC=1` enables full-trust
  in-process execution; it is not a security boundary, so use it only in a
  disposable environment with code you trust.

## Hardening checklist for operators

1. Set `LOOM_TRUST_LOOPBACK=0` when other users share the host.
2. Terminate TLS in front of the gateway; do not expose it plain over a network.
3. Keep `LOOM_HOME` on a volume with restrictive permissions.
4. Rotate the token when a laptop or container image is shared.

# Lab harness

A scoped rehearsal tool for testing networks you own, kept separate from the chat
model on purpose: nothing in `loom/redteam/` is registered as an agent tool, and
the gateway never imports it.

## Rules the code enforces

1. **A named acknowledgement.** The scope file must carry `acknowledged_by`; an
   empty value is refused before any socket opens.
2. **Private ranges only** unless the scope sets `allow_public=true`, which is for
   contracted engagements, not a convenience flag.
3. **Explicit targets inside the scope.** Every target is checked with
   `Scope.require()` immediately before its connection; one out-of-scope address
   aborts the run before any probe.
4. **Dry run by default.** Without `--execute` you get a plan and an audit entry,
   nothing else.
5. **Audit everything.** Each run writes `$LOOM_HOME/redteam/<run>.jsonl`, with the
   operator name, scope, targets, ports, and per-probe results.

## Rules it cannot enforce, and you must

- Authorisation for the network, in writing, from whoever owns it.
- A maintenance window and a rollback plan.
- Knowing which hosts are fragile (PLCs, medical devices, anything with a
  network stack older than the room it sits in).

## Commands

```powershell
# scope.json: see config/lab-scope.example.json
python -m loom.redteam scan --scope config/lab-scope.json --targets 192.168.99.10 --ports 22,80,443
python -m loom.redteam scan --scope config/lab-scope.json --targets 192.168.99.10 --execute --delay 0.2
```

## What it does and does not do

Does: TCP connect checks, HTTP header inspection, TLS certificate metadata, and a
JSONL audit trail. That is enough to rehearse discovery, verify what is exposed, and
prove a firewall change worked.

Does not: exploit anything, generate payloads, guess credentials, persist, pivot,
or exfiltrate. Those are out of scope for this module by design, not by omission —
if a rehearsal needs them, use a dedicated platform with its own authorisation and
logging.

## Corpora

`loom.training.sources` lists the network-security datasets (CIC-IDS2017,
UNSW-NB15, NSL-KDD, ADFA-LD). They are for understanding and detecting traffic —
training an IDS, or building the baseline this harness compares against — not for
teaching the chat model to write attacks. Keep them in the training pipeline, not
in the agent.

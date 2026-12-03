# Evaluation

Nothing about a model is known until it is measured on cases it has not seen.
`loom/eval` is that measurement: a suite of JSONL cases, deterministic scorers,
and a report you can diff between runs.

## Commands

```powershell
# local Ollama
python -m loom.eval run --suite evals/example.jsonl --provider ollama `
  --base-url http://127.0.0.1:11434 --model qwen2.5:7b --out reports/base.json

# the Loom gateway (OpenAI-compatible)
python -m loom.eval run --suite evals/example.jsonl --provider openai `
  --base-url http://127.0.0.1:8087/v1 --model loom-sovereign-fast:latest

# compare a candidate against a stored baseline
python -m loom.eval run --suite evals/example.jsonl --model loom-sovereign:latest `
  --baseline reports/base.json --out reports/candidate.json
```

## Case format

One JSON object per line. `checks` is a list; all must pass.

```json
{"id": "math-1", "task": "math", "prompt": "What is 17 * 23? Answer with the number only.",
 "expected": "391", "checks": [{"kind": "numeric_close", "value": 391}]}
```

| Check | Passes when |
| --- | --- |
| `exact` | normalised output equals `value` (or `expected`) |
| `contains_all` | every string in `values` appears |
| `contains_any` | at least one string in `values` appears |
| `regex` | `pattern` matches, case-insensitive, multiline |
| `json_fields` | output parses as a JSON object containing `fields` |
| `numeric_close` | first number is within `tolerance` of `value` |
| `python_ast` | output parses and defines `function` (when given) |
| `no_fences` | output contains no markdown fence |

An unknown check kind fails the case. A missing `checks` list defaults to
`exact`, so a malformed suite cannot silently pass.

## Generated suites

Four hundred cases ship in `evals/`, generated rather than hand-written, with a
fixed seed so every expected answer is reproducible and derived from its inputs:

| Suite | Cases | Checks |
| --- | --- | --- |
| `math.jsonl` | 120 | multiplication, percentage, rate arithmetic |
| `security.jsonl` | 120 | firewall allow/deny from generated CIDRs |
| `format.jsonl` | 60 | JSON object with generated keys |
| `instruction.jsonl` | 60 | exact token echo |
| `code.jsonl` | 40 | Python AST plus a return-shape regex |

```powershell
python -m loom.eval generate --suite math --count 120 --out evals/math.jsonl
```

Add templates in `loom/eval/generate.py` when a real failure appears; regenerate
with the same seed so the suite stays comparable.

## Classification metrics (IDS work)

`loom/eval/ids.py` scores any classifier — callable from features to label —
against labelled traffic, and ships a deliberately weak rule baseline so a trained
model has something to beat:

```python
from loom.eval import ids
result = ids.run(ids.load_labelled("flows.jsonl"), ids.rule_baseline)
# {"precision": ..., "recall": ..., "f1": ..., "tp/fp/fn/tn": ..., "errors": [...]}
```

If a model cannot beat `rule_baseline`, it has not learned anything worth shipping.


## Fences are stripped before scoring

Models wrap code and JSON in fences even when told not to. Scoring capability
means ignoring that; `no_fences` is the opt-in check for the times obedience is
the thing being measured.

## Reading a report

```
example · qwen2.5:7b
  7/8 passed (88%), mean 2791 ms
  code           1/1 (100%)
  instruction    2/2 (100%)
  math           1/2 (50%)
```

The remaining failure in that run is worth more than the score: `6000` for
250 req/s over four minutes. A suite that only reports a percentage hides the
case you can actually fix.

`compare` prints per-task deltas and a verdict. Under 30 cases in a task it
returns `inconclusive` regardless of the delta, because that is what the maths
says:

```
verdict: inconclusive: fewer than 30 cases; treat the delta as a hint, not a result
```

## Growing a suite that means something

1. **100+ cases per task** before you believe any delta. Below that, variance
   dominates.
2. **Held out.** Never train on a suite case; keep suites in `evals/`, separate
   from `data/training/`.
3. **Verifiable where possible.** Unit-testable code, exact numbers, JSON shape —
   signals that do not need a judge model.
4. **Version the suite.** Add cases when a real failure appears; never edit an
   existing case to make a run pass. A changed suite means a new baseline.
5. **One change at a time.** Re-run after each data or training change so you can
   attribute the result.

## Limits

Code is parsed, not executed: `python_ast` proves shape, not behaviour. Running
model output needs a sandbox, which this harness deliberately does not provide.
Judgement-heavy tasks (tone, usefulness) need human review or a judge model with
its own validated suite — both out of scope here.

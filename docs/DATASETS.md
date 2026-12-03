# Datasets

Training data is admitted through `loom/training/sources.py`, not by pointing at
Hugging Face and taking everything. The registry records, per source: what it is,
what task it serves, its licence, whether that licence is verified, and whether it
is restricted to defensive use.

`loom dataset sources` prints the current list.

## Why a gate, not a firehose

"Use all and any datasets" is how models get worse. Three concrete failure modes:

1. **Licences.** Per-example licences (code corpora), research-only terms (IDS
   datasets) and "unknown" cards are common. Training on them and shipping the
   weights creates a legal problem that no amount of quality makes up for.
2. **Poisoning and leakage.** Web-scale corpora carry benchmark contamination and
   prompt-injection examples. A model evaluated on data it trained on reports a
   number, not a capability.
3. **Volume over fit.** A 32B model trained on a small, well-deduped, task-matched
   set beats the same model trained on a broad noisy dump.

## Rules

- A source with an unverified licence is blocked. `sources.approve(name, licence)`
  records an operator's decision after reading the card; `allow_unverified=True`
  is the deliberate override and belongs in a review, not a script.
- Containment: `check(name, purpose=...)` refuses a defensive-only corpus when the
  purpose is anything other than `defensive`.
- Refused outright: data derived from another vendor's model outputs without
  permission, and any corpus whose purpose is removing a model's safety behaviour.
  Neither is a capability, and both are a liability.

## Network security corpora

Admitted for testing networks you operate, and for building detection:

| Source | Use | Licence state |
| --- | --- | --- |
| `cic-ids2017` | flow-level intrusion detection | unverified (research) |
| `unsw-nb15` | modern IDS benchmark | unverified (research) |
| `nsl-kdd` | baseline regression only | unverified (research) |
| `adfa-ld` | host syscall anomaly detection | unverified (research) |

They are labelled traffic, not attack tooling. They belong in a detector or in the
baseline the lab harness compares against — see `docs/LAB.md` — not in the chat
model's training mix. Teaching the assistant to write attacks is out of scope for
this project; teaching it to recognise and classify them is not.

## Workflow

```powershell
loom dataset sources                       # see what is admitted and its state
python -c "from loom.training import sources; sources.approve('unsw-nb15', 'UNSW research')"
loom dataset add data/raw/unsw_nb15.jsonl  # store, dedupe, hash
loom dataset build --out data/training/prepared
```

## Making the models stronger

Order of operations that actually moves the numbers:

1. **Eval first.** Build a held-out set per capability you care about (code edit,
   IDS classification, math, tool use). Without it every training run is a guess.
2. **Distil from a strong teacher on your own prompts**, under that teacher's
   terms, then filter by verifiable success (tests pass, classifier correct).
3. **QLoRA on the filtered set**, 1–3 epochs, small learning rate, then re-run the
   eval. Keep the run that wins; discard the rest.
4. **Only then widen the corpus**, one source at a time, re-running the eval after
   each addition so you can attribute any change.

Anything that cannot be measured against step 1 is not an improvement.

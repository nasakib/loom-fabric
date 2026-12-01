# Training Loom models

Two repositories are involved:

- `loom-fabric` — the versioned dataset store and CLI (`loom dataset`).
- `C:\Users\natsa\loom-train` — the QLoRA trainer, merge/quantize scripts, and base model.

Training never happens inside the agent loop; the harness only consumes the
resulting model. It requires an NVIDIA CUDA GPU: Node 1 (RTX 3060) trains;
Node 2 has no CUDA device and is inference/eval only.

## Current run

- Base: `Qwen3-4B-Instruct-2507` (local copy under `loom-train/base/`).
- Method: QLoRA 4-bit, LoRA r=16 / alpha=32, 33M trainable parameters.
- Data: `loom-train/data_mix` — 1,951 rows (787 UltraTerminals issue-to-edit
  traces in Weft tool format + 1,164 cyber-security Q/A pairs).
- Context: 1792 (2048 hit the 12 GB ceiling), batch 1, grad-accum 8, 1 epoch
  (244 steps), ~22 s/step on the RTX 3060; VRAM ~9.8 GB.
- Output: `loom-train/out/weft-4b-v2` (adapter checkpoints every 50 steps).

Monitor:

```powershell
Get-Content C:\Users\natsa\loom-train\weft-4b-v2.log -Tail 20 -Wait
```

## Continual data pipeline (loom-fabric)

The store keeps every accepted row once, labelled by source, with a content
hash. Builds are snapshotted under `data/training/store/versions/`.

```powershell
# add new data as it arrives
loom dataset add path\to\new.jsonl --source ultra-2026-12
loom dataset add path\to\more\ --source cyber-qa

# inspect provenance
loom dataset status

# build train/eval splits (chat JSONL + text JSONL + manifest)
loom dataset build --out data\training\build\weft-v3 --val-ratio 0.05
```

Accepted row shapes:

```json
{"messages": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]}
{"prompt": "...", "response": "..."}
{"text": "<|im_start|>user\n...<|im_end|>"}
```

Duplicates are dropped by SHA-256; invalid rows are counted as rejected. The
build writes `train.jsonl` / `eval.jsonl` (text field, for the trainer) plus
`train_chat.jsonl` / `eval_chat.jsonl` (messages, for Axolotl) and a manifest
with counts and hashes.

## Train on a new build

```powershell
cd C:\Users\natsa\loom-train
.\.venv\Scripts\python.exe train_lora.py `
  --precision 4bit `
  --data C:\Users\natsa\Documents\loom-fabric\data\training\build\weft-v3 `
  --out out\weft-4b-v3 `
  --max-length 2048 --epochs 1 --save-steps 50
```

If VRAM is tight, lower `--max-length` to 1536 (long trajectories truncate) or
keep `--precision 4bit`. At 2048 this host reached 12/12 GB and was restarted at
1792; the earlier bf16 run at 2048 hit the same ceiling with WDDM paging and
trained very slowly.

## Refinement strategy (avoid forgetting)

1. Add new rows to the store; keep the source label.
2. Build a mix that includes a replay sample of older sources (for example
   70% new, 30% sampled from `weft-mix-v1`) rather than training on only the
   newest data.
3. Train a new adapter version; never overwrite the previous one.
4. Evaluate on the held-out `eval.jsonl` plus a small hand-written regression
   set before promoting the model.
5. Promote by changing the harness default model, not by deleting the old one.

## Merge, quantize, serve

```powershell
cd C:\Users\natsa\loom-train
# merge LoRA into the base weights
.\.venv\Scripts\python.exe merge_lora.py --adapter out\weft-4b-v2 --out out\weft-4b-merged

# quantize and register with Ollama (uses export_model.py / Modelfile.weft-4b)
.\.venv\Scripts\python.exe export_model.py --adapter out\weft-4b-v2 --name weft-4b --quantize q4_K_M
```

Then point the harness at it:

```powershell
weft -m weft-4b -p "add a test for the allocator"
# or configure it as the default in ~/.loom/harness.json
```

## Evaluation gate (automated)

`loom-train/eval_weft.py` compares the base and the adapter on held-out loss
and tool-call validity, then writes `promotion.json`:

```powershell
cd C:\Users\natsa\loom-train
.\.venv\Scripts\python.exe eval_weft.py --adapter out\weft-4b-v2 --out promotion.json
```

Promotion rule: adapter loss <= base loss * 1.02 **and** adapter tool-call
validity >= base (with at least one valid adapter call).

`finish_weft4b.ps1` waits for the training PID, runs the gate, and then:

- gate passes -> merge + quantize + register `weft-4b`;
- gate fails -> register `weft-4b-candidate` instead and leave the default model
  alone. Results are written to `promotion-report.json` and
  `finish-weft4b.log`.

Dataset licences and provenance: see `docs/DATA_LICENSES.md`.

`bench.py` measures base-model load/forward/backward and VRAM. For quality,
run the same prompts through the base and the adapter and compare on:

- tool-call validity (does it emit a parseable call with the right schema?)
- file edits that apply cleanly
- tests passing after the edit
- refusal/hallucination rate on the regression set

Promote only when the adapter wins on held-out data; otherwise keep the base.

## Data notes

- `MoreThought/Fable-5.1-Max-Reasoning` is unusable: most trajectories have
  redacted `<file_path>` placeholders.
- `harness-hub/UltraTerminals` (1.1 GB) provides 2,597 task environments and
  620 gold diffs; 787 were converted into Weft tool-call traces.
- `Vyber07/cyber-security` (88.5 GB) provided 1,164 Q/A pairs after filtering.
- Keep the Hugging Face token out of chat and rotate it; `hf auth login` stores
  it under `~/.cache/huggingface/token` (ACL-restricted).
- Check each dataset license before redistributing a trained model.
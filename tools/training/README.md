# Training tooling

The heavy training workspace lives at `C:\Users\natsa\loom-train` (base model,
QLoRA venv, llama.cpp, adapters). These scripts are the versioned copies of the
promotion gate:

- `eval_weft.py` — base vs adapter loss and tool-call validity, writes
  `promotion.json`, exits non-zero when the gate fails.
- `finish_weft4b.ps1` — waits for the training PID, runs the gate, and exports
  `weft-4b` on pass or `weft-4b-candidate` on failure.

Run them with the training virtualenv:

```powershell
cd C:\Users\natsa\loom-train
.\.venv\Scripts\python.exe C:\Users\natsa\Documents\loom-fabric\tools\training\eval_weft.py `
  --adapter out\weft-4b-v2 --out promotion.json
```

See `docs/TRAINING.md` and `docs/DATA_LICENSES.md`.
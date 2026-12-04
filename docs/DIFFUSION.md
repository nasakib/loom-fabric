# Diffusion Backend (`docs/DIFFUSION.md`)

Optional, opt-in image synthesis with a real Stable Diffusion checkpoint from
HuggingFace. The procedural renderer stays the default: it is deterministic, needs no
model, and works on any machine. When the backend is enabled and installed, the
same call sites use the model and report that they did.

![A 512px, 8-step tiny-sd render on CPU](media/diffusion-lighthouse.png)

*`segmind/tiny-sd`, 512x512, 8 steps, CPU float32, 39.8 s, seed 1234. Prompt: "a lone
lighthouse on a basalt shore at dusk, volumetric fog, photorealistic".*

## Install

The runtime is an optional extra so the base install stays light:

```powershell
# CPU build (works everywhere, slower)
pip install -e ".[diffusion]"

# CUDA build (recommended on the RTX 3060 box)
pip install torch --index-url https://download.pytorch.org/whl/cu124
pip install diffusers transformers accelerate safetensors huggingface_hub
```

Verify:

```powershell
loom gen backend
loom gen backend --json
```

`packages` shows what is missing; `cached` shows whether the model snapshot is already
in the HuggingFace hub cache (`HF_HOME`, `HUGGINGFACE_HUB_CACHE`, or
`~/.cache/huggingface/hub`).

## Enable

| Variable | Default | Meaning |
| --- | --- | --- |
| `LOOM_DIFFUSION` | unset (off) | `1` = use the model; `auto` = use it only when installed and cached; anything else = procedural |
| `LOOM_DIFFUSION_MODEL` | `segmind/tiny-sd` | any `owner/name` diffusers pipeline |
| `LOOM_DIFFUSION_DEVICE` | `auto` | `cuda`, `mps`, `cpu` |
| `LOOM_DIFFUSION_DTYPE` | `auto` | `float16` (GPU), `bfloat16`, `float32` (CPU) |
| `LOOM_DIFFUSION_STEPS` | `8` | fewer = faster; tiny-sd is usable at 6-12 |
| `LOOM_DIFFUSION_GUIDANCE` | `7.5` | classifier-free guidance scale |
| `LOOM_DIFFUSION_OFFLINE` | off | `1` forbids hub access; requires a cached snapshot |
| `LOOM_DIFFUSION_THREADS` | unset | optional `torch.set_num_threads` value for CPU runs |

Fetch the weights once (also useful before going offline):

```powershell
loom gen fetch                      # default model into the HF hub cache
loom gen fetch --model stabilityai/sd-turbo
```

## Use

```powershell
loom gen image "a tidal observatory in a storm" --backend diffusion --size 512 --steps 8 --seed 1234
loom gen image "a tidal observatory in a storm" --backend auto      # model when enabled, else procedural
loom gen image "a plate" --backend procedural --size 256           # never touches a model
```

The command prints the PNG path and a one-line provenance note on stderr. `--backend
diffusion` forces the model and fails with an actionable message when the runtime,
gate, or offline cache is missing; `auto` falls back and says why.

Within Python:

```python
from loom.gen.image import render_image
from loom.gen import diffusion

print(diffusion.status())          # gate, packages, cache, device, reason
result = render_image("a coral city", "out.png", size=(512, 512), seed=42, backend="auto")
print(result["provenance"])        # "diffusion" or "procedural"
print(result.get("model"), result.get("reason"))
```

## Provenance rules

Every renderer returns a dict that states which backend produced the image:

| Key | Diffusion | Procedural |
| --- | --- | --- |
| `provenance` | `"diffusion"` | `"procedural"` |
| `model` | `owner/name` | - |
| `steps`, `guidance`, `seed`, `elapsed_s` | present | - |
| `reason` | - | why the model was not used |

The media studio path (`loom/clothos/art/multimodal_synth.py`,
`synthesize_high_res_image`) also reports `image_backend` and `image_meta`; the CAD
artifact record carries the same fields. The `loom_gen_image` harness tool includes
the backend in its output and metadata. Nothing in this path silently upgrades a
procedural image to "AI-generated".

## Model choices

| Model | Notes |
| --- | --- |
| `segmind/tiny-sd` (default) | Distilled SD 1.5, ~1 GB, fast on CPU. Inherits the SD 1.5 CreativeML OpenRAIL-M terms. |
| `stabilityai/sd-turbo` | 1-4 steps, `guidance_scale=0.0` recommended. Stability AI community licence. |
| `runwayml/stable-diffusion-v1-5` | Classic SD 1.5; slower, broad ecosystem. |
| `stabilityai/stable-diffusion-xl-base-1.0` | 1024px, needs more VRAM than the 3060 has free once the desktop is loaded. |

Nothing here redistributes weights: `loom gen fetch` uses the standard HuggingFace hub
cache and downloads on the user's behalf. Review each model card before redistributing
generated media.

## Honest limits

- `segmind/tiny-sd` ships `.bin` (pickle) weights, so diffusers falls back to unsafe
  serialization. Only load model ids you trust; prefer repositories that publish
  `*.safetensors`.
- SD 1.5-derived models are trained at 512px. Larger sizes are accepted but may tile or
  degrade; the backend clamps to 256-1024 and multiples of 8.
- CPU float32 at 512px / 8 steps measured **39.8 s** on this machine. A CUDA build is
  roughly an order of magnitude faster on the RTX 3060.
- The pipeline is cached per `(model, device, dtype, offline)` and never evicted
  automatically; call `diffusion.clear_pipeline_cache()` in long-running processes.
- No safety checker is loaded (fewer downloads); prompts and outputs are the user's
  responsibility, and the local dashboard is the only consumer.
- Video remains procedural; ffmpeg export is still an open item.

## Tests

`tests/test_diffusion_backend.py` covers model-id validation, cache detection, gate
semantics (`on` vs `auto` vs `off`), missing-runtime errors, offline refusal, procedural
fallback with a reason, a stubbed pipeline render with full metadata, and the CLI
(`gen backend`, `gen image --backend procedural`, clean failure when the runtime is
missing). The real-model test is `integration` and only runs with
`LOOM_TEST_DIFFUSION=1`:

```powershell
$env:LOOM_TEST_DIFFUSION='1'
pytest tests/test_diffusion_backend.py -q -m integration
```

"""Evaluate a Weft LoRA adapter against its base model and gate promotion.

Metrics:
  - held-out next-token loss on eval.jsonl (lower is better)
  - tool-call validity on a small regression prompt set (higher is better)

Promotion requires: adapter loss <= base * 1.02 AND adapter tool-valid >= base,
with at least one valid adapter tool call.
"""

from __future__ import annotations

import argparse
import gc
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

TOOL_NAMES = {"read_file", "write_file", "edit_file", "list_dir", "grep", "run_command"}

SYSTEM = (
    "You are Weft, the Loom coding agent. You have tools: "
    + ", ".join(sorted(TOOL_NAMES))
    + ". When you need a tool, reply with exactly: "
    '<tool_call>{"name": "TOOL", "arguments": {...}}</tool_call>. '
    "Do not invent results."
)

TOOL_PROMPTS = [
    "Read loom/harness/tools.py and tell me what it does.",
    "List the files in the current directory.",
    "Find every place that mentions 'permission' in the repository.",
    "Create a file named notes.txt containing 'hello'.",
    "Replace the word alpha with beta in config.txt.",
    "Run the test suite and report the result.",
]


def load_model(base: str, adapter: Optional[str]) -> Tuple[Any, Any]:
    tokenizer = AutoTokenizer.from_pretrained(base)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    quant = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.bfloat16,
    )
    model = AutoModelForCausalLM.from_pretrained(
        base, device_map={"": 0}, quantization_config=quant, torch_dtype=torch.bfloat16
    )
    if adapter:
        model = PeftModel.from_pretrained(model, adapter)
    model.eval()
    return model, tokenizer


def unload(model: Any) -> None:
    del model
    gc.collect()
    torch.cuda.empty_cache()


def load_rows(path: Path, limit: int) -> List[Dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        if len(rows) >= limit:
            break
    return rows


def eval_loss(model: Any, tokenizer: Any, rows: List[Dict[str, Any]], max_length: int) -> Optional[float]:
    losses: List[float] = []
    for row in rows:
        text = row.get("text")
        if not isinstance(text, str) or not text.strip():
            continue
        encoded = tokenizer(text, return_tensors="pt", truncation=True, max_length=max_length, padding=False)
        encoded = {key: value.to("cuda") for key, value in encoded.items()}
        if encoded["input_ids"].shape[1] < 8:
            continue
        with torch.no_grad():
            output = model(**encoded, labels=encoded["input_ids"])
        losses.append(float(output.loss))
    return sum(losses) / len(losses) if losses else None


def generate(model: Any, tokenizer: Any, prompt: str) -> str:
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(text, return_tensors="pt").to("cuda")
    with torch.no_grad():
        output = model.generate(**inputs, max_new_tokens=160, do_sample=False, pad_token_id=tokenizer.eos_token_id)
    return tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)


def parse_tool_call(text: str) -> Optional[Dict[str, Any]]:
    match = re.search(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", text, re.S)
    payload_text = match.group(1) if match else None
    if payload_text is None:
        for candidate in re.findall(r"\{.*?\}", text, re.S):
            if '"name"' in candidate:
                payload_text = candidate
                break
    if not payload_text:
        return None
    try:
        payload = json.loads(payload_text)
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    name = payload.get("name")
    arguments = payload.get("arguments")
    if name not in TOOL_NAMES or not isinstance(arguments, dict):
        return None
    return payload


def eval_tools(model: Any, tokenizer: Any) -> Tuple[int, List[str]]:
    valid = 0
    transcripts = []
    for prompt in TOOL_PROMPTS:
        text = generate(model, tokenizer, prompt)
        parsed = parse_tool_call(text)
        transcripts.append(text[:400])
        if parsed is not None:
            valid += 1
    return valid, transcripts


def measure(base: str, adapter: Optional[str], data: Path, samples: int, max_length: int, out: Path) -> Dict[str, Any]:
    rows = load_rows(data, samples)
    results: Dict[str, Any] = {"data": str(data), "samples": len(rows), "base": base, "adapter": adapter}

    model, tokenizer = load_model(base, None)
    start = time.time()
    base_loss = eval_loss(model, tokenizer, rows, max_length)
    base_valid, _ = eval_tools(model, tokenizer)
    results["base_metrics"] = {"loss": base_loss, "tool_valid": base_valid, "tool_total": len(TOOL_PROMPTS)}
    results["base_seconds"] = round(time.time() - start, 1)
    unload(model)

    adapter_loss = None
    adapter_valid = 0
    if adapter:
        model, tokenizer = load_model(base, adapter)
        start = time.time()
        adapter_loss = eval_loss(model, tokenizer, rows, max_length)
        adapter_valid, transcripts = eval_tools(model, tokenizer)
        results["adapter_metrics"] = {"loss": adapter_loss, "tool_valid": adapter_valid, "tool_total": len(TOOL_PROMPTS)}
        results["adapter_seconds"] = round(time.time() - start, 1)
        results["transcripts"] = transcripts
        unload(model)

    loss_ok = (
        base_loss is not None
        and adapter_loss is not None
        and adapter_loss <= base_loss * 1.02
    )
    tool_ok = adapter_valid >= base_valid and adapter_valid >= 1
    results["gate"] = {
        "loss_ok": bool(loss_ok),
        "tool_ok": bool(tool_ok),
        "passed": bool(adapter is not None and loss_ok and tool_ok),
        "rule": "adapter_loss <= base_loss*1.02 and adapter_tool_valid >= base_tool_valid >= 0 (adapter>=1)",
    }
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=r"C:\Users\natsa\loom-train\base\Qwen3-4B-Instruct-2507")
    ap.add_argument("--adapter", default=r"C:\Users\natsa\loom-train\out\weft-4b-v2")
    ap.add_argument("--data", default=r"C:\Users\natsa\loom-train\data_mix\eval.jsonl")
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--max-length", type=int, default=1792)
    ap.add_argument("--out", default=r"C:\Users\natsa\loom-train\promotion.json")
    args = ap.parse_args()

    out = Path(args.out)
    results = measure(args.base, args.adapter, Path(args.data), args.samples, args.max_length, out)
    print(json.dumps(results.get("gate", {}), indent=2))
    print("base:", results.get("base_metrics"))
    print("adapter:", results.get("adapter_metrics"))
    raise SystemExit(0 if results["gate"]["passed"] else 2)


if __name__ == "__main__":
    main()
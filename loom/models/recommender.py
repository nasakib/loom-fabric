"""
Loom Fabric Hardware Benchmark & Model Recommendation Engine.

Analyzes detected accelerator topologies (VRAM, compute backend, memory bandwidth)
and host memory, comparing them against benchmark capabilities to recommend local models.

Benchmark score profiles are a *static* table, not a fresh head-to-head evaluation.
Unknown models are reported as unknown instead of receiving placeholder scores.

Hardware fit uses physical total VRAM/RAM for capability. Current free memory is
reported separately by the hardware profiler; it does not silently change fit.
Speed is a static heuristic unless ``live=True`` runs Ollama and reports measured
generation speed. Quality/accuracy is still not re-measured by ``loom recommend``.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import time
import urllib.request
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from loom.stitch.profiler import ClusterHardwareState, HardwareProfiler
from loom.models.registry import ModelPreset, ModelRegistry

logger = logging.getLogger("loom.models.recommender")

DEFAULT_LIVE_PROMPT = "Return exactly OK and nothing else."
CPU_BOUND = "CPU Bound (Heavy Spill)"


class BenchmarkScores(BaseModel):
    """Benchmark scores for model evaluation.

    ``None`` means not measured / not present in loom-fabric's table. It must not
    be rendered as a fake numeric score.
    """

    mmlu_score: Optional[float] = Field(default=None, description="General Knowledge (MMLU %), if known")
    humaneval_coding: Optional[float] = Field(default=None, description="Python Coding Benchmark (HumanEval %), if known")
    math_reasoning: Optional[float] = Field(default=None, description="Mathematical Reasoning (MATH / GSM8K %), if known")
    quality_tier: str = Field(default="Unknown", description="Quality tier, or Unknown when no benchmark data exists")


class OllamaModelInfo(BaseModel):
    """Installed Ollama model identity."""

    name: str
    digest: Optional[str] = None
    size_bytes: Optional[int] = None
    modified_at: Optional[str] = None


class RecommendedModel(BaseModel):
    """Hardware fit analysis and model recommendation."""

    preset: ModelPreset
    benchmark: BenchmarkScores
    benchmark_known: bool = Field(default=False, description="Whether numeric benchmark scores are present")
    benchmark_source: str = Field(default="unknown", description="'loom-fabric static table' or 'unknown'")
    fit_status: str = Field(..., description="'100% GPU VRAM', 'Hybrid Sharded (GPU+RAM)', or 'CPU Bound (Heavy Spill)'")
    fit_source: str = Field(default="physical_total_memory", description="Memory basis used for hardware fit")
    estimated_speed_tps: float = Field(..., description="Static estimated tokens per second; not measured")
    speed_source: str = Field(default="static_heuristic_not_measured", description="Source of estimated_speed_tps")
    measured_speed_tps: Optional[float] = Field(default=None, description="Measured Ollama eval tokens/sec when live=True")
    measured_total_seconds: Optional[float] = Field(default=None, description="Wall-clock seconds for live probe")
    measured_output_tokens: Optional[int] = Field(default=None, description="Ollama eval_count for live probe")
    live_error: Optional[str] = Field(default=None, description="Live probe error, if any")
    vram_required_mb: float = Field(..., description="Estimated memory needed, including KV cache")
    kv_cache_required_mb: float = Field(default=0.0, description="Estimated KV cache memory needed")
    is_installed: bool = Field(default=False, description="Whether currently available locally in Ollama")
    ollama_names: List[str] = Field(default_factory=list, description="Installed Ollama names for this preset")
    ollama_digest: Optional[str] = Field(default=None, description="Installed Ollama digest, if found")
    shares_ollama_digest_with: List[str] = Field(default_factory=list, description="Other installed Ollama names sharing this digest")
    recommendation_reason: str = Field(..., description="Architectural rationale for this hardware")


# Static, curated scores. Unknown presets are intentionally NOT given placeholder 70s.
MODEL_BENCHMARKS: Dict[str, BenchmarkScores] = {
    "loom-sovereign:latest": BenchmarkScores(
        mmlu_score=84.5,
        humaneval_coding=85.2,
        math_reasoning=86.8,
        quality_tier="Sovereign Epistemic Frontier (Fiduciary & Bullshit Filter)",
    ),
    "loom-sovereign-fast:latest": BenchmarkScores(
        mmlu_score=75.8,
        humaneval_coding=77.0,
        math_reasoning=74.5,
        quality_tier="Sovereign Epistemic Fast (100% VRAM / Draft)",
    ),
    "qwen2.5:32b": BenchmarkScores(
        mmlu_score=83.3,
        humaneval_coding=84.1,
        math_reasoning=82.7,
        quality_tier="Frontier (Near GPT-4o)",
    ),
    "qwen2.5-coder:7b": BenchmarkScores(
        mmlu_score=None,
        humaneval_coding=None,
        math_reasoning=None,
        quality_tier="Coding-specialized 7B; no numeric scores in loom-fabric table",
    ),
    "deepseek-r1:14b": BenchmarkScores(
        mmlu_score=79.8,
        humaneval_coding=81.2,
        math_reasoning=86.4,
        quality_tier="High-Capability Reasoning (R1 Distill)",
    ),
    "qwen2.5:7b": BenchmarkScores(
        mmlu_score=74.2,
        humaneval_coding=75.6,
        math_reasoning=72.1,
        quality_tier="Efficient Workhorse",
    ),
    "qwen2.5:3b": BenchmarkScores(
        mmlu_score=68.4,
        humaneval_coding=67.8,
        math_reasoning=62.5,
        quality_tier="Ultra-Fast Speculative Drafter",
    ),
    "llama3.3:70b": BenchmarkScores(
        mmlu_score=86.2,
        humaneval_coding=87.5,
        math_reasoning=88.1,
        quality_tier="Frontier Flagship",
    ),
    # These aliases are installed in Ollama as the same weights as llama3.3:70b.
    # Numeric base-model scores are not invented for separate Loom names.
    "loom-sovereign-70b:latest": BenchmarkScores(
        mmlu_score=None,
        humaneval_coding=None,
        math_reasoning=None,
        quality_tier="Loom 70B alias; see llama3.3:70b base weights / no separate Loom score",
    ),
    "loom-70b:latest": BenchmarkScores(
        mmlu_score=None,
        humaneval_coding=None,
        math_reasoning=None,
        quality_tier="Loom 70B alias; see llama3.3:70b base weights / no separate Loom score",
    ),
    "loom-70b-sovereign:latest": BenchmarkScores(
        mmlu_score=None,
        humaneval_coding=None,
        math_reasoning=None,
        quality_tier="Loom 70B sovereign alias; no separate numeric score",
    ),
}

UNKNOWN_BENCHMARK = BenchmarkScores(
    mmlu_score=None,
    humaneval_coding=None,
    math_reasoning=None,
    quality_tier="Unknown",
)


def _num_or_none(value: Any) -> Optional[float]:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _int_or_none(value: Any) -> Optional[int]:
    try:
        if value is None or value == "":
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


class ModelHardwareRecommender:
    """Evaluates local hardware and recommends optimal model architectures."""

    def __init__(self, hardware_state: Optional[ClusterHardwareState] = None):
        if hardware_state is None:
            profiler = HardwareProfiler()
            self.hardware = profiler.probe_cluster_state()
        else:
            self.hardware = hardware_state

    @staticmethod
    def _ollama_base_url() -> str:
        host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").strip().rstrip("/")
        if not host:
            host = "http://127.0.0.1:11434"
        if not host.startswith(("http://", "https://")):
            host = "http://" + host
        return host

    def installed_ollama_models(self) -> List[OllamaModelInfo]:
        """Returns installed Ollama models with exact names and digests.

        Parsing `ollama list` output by exact first-column name avoids substring
        false positives and preserves duplicate-name/duplicate-digest aliases.
        """
        if not shutil.which("ollama"):
            return []
        try:
            res = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=5)
            if res.returncode != 0:
                return []
            models: List[OllamaModelInfo] = []
            for line in res.stdout.strip().splitlines():
                parts = line.split()
                if len(parts) < 2:
                    continue
                name = parts[0].strip()
                if name.lower() == "name":
                    continue
                models.append(
                    OllamaModelInfo(
                        name=name,
                        digest=parts[1].strip() or None,
                        # `ollama list` renders human sizes/times; don't mislabel them as bytes/timestamps.
                        size_bytes=None,
                        modified_at=None,
                    )
                )
            return models
        except Exception as e:
            logger.debug(f"Ollama list failed: {e}")
            return []

    @staticmethod
    def _matches_installed_tag(tag: Optional[str], installed_names: List[str]) -> bool:
        if not tag:
            return False
        tag = tag.lower()
        names = [n.lower() for n in installed_names]
        if tag in names:
            return True

        # `model` and `model:latest` are the same Ollama reference in practice.
        base = tag.split(":", 1)[0]
        if tag == base or tag.endswith(":latest"):
            return any(n == base or n == base + ":latest" or n.split(":", 1)[0] == base for n in names)
        return False

    def check_local_installation(self, preset: ModelPreset) -> bool:
        """Checks if the model is already pulled in Ollama with exact tag matching."""
        installed = self.installed_ollama_models()
        return len(self._installed_for_preset(preset, installed)) > 0

    def _installed_for_preset(self, preset: ModelPreset, installed: List[OllamaModelInfo]) -> List[OllamaModelInfo]:
        tag = (preset.ollama_tag or "").lower()
        if not tag:
            return []
        base = tag.split(":", 1)[0]
        matches: List[OllamaModelInfo] = []
        for model in installed:
            name = model.name.lower()
            if name == tag or name == base + ":latest" or name == base:
                matches.append(model)
            elif tag == base or tag.endswith(":latest"):
                if name.split(":", 1)[0] == base:
                    matches.append(model)
        # Return all matching aliases; callers need duplicate-name/duplicate-digest visibility.
        return matches

    @staticmethod
    def _kv_cache_mb(preset: ModelPreset) -> float:
        # KV cache ~= layers * KV heads * head_dim * context * 2 (K and V) * 2 bytes.
        return (
            preset.total_layers
            * preset.n_heads_kv
            * preset.d_head
            * preset.default_context_length
            * 2
            * 2
            / 1024
            / 1024
        )

    def _memory_requirement_mb(self, preset: ModelPreset) -> tuple[float, float]:
        kv_cache_mb = self._kv_cache_mb(preset)
        return preset.base_gguf_size_mb + kv_cache_mb, kv_cache_mb

    def measure_ollama_tps(
        self,
        preset: ModelPreset,
        *,
        prompt: str = DEFAULT_LIVE_PROMPT,
        max_tokens: int = 64,
        timeout: float = 120.0,
    ) -> Dict[str, Any]:
        """Runs a tiny Ollama inference probe and returns measured speed.

        This measures generation speed only; it does not score answer quality.
        """
        tag = preset.ollama_tag
        if not tag:
            return {"measured_speed_tps": None, "live_error": "No Ollama tag"}

        payload = json.dumps(
            {
                "model": tag,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "num_predict": max_tokens,
                    "temperature": 0.0,
                    "num_ctx": min(preset.default_context_length, 8192),
                },
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            self._ollama_base_url() + "/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        start = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
            total_seconds = time.perf_counter() - start
            eval_count = _int_or_none(body.get("eval_count"))
            eval_duration_ns = _num_or_none(body.get("eval_duration"))
            if eval_count and eval_duration_ns and eval_duration_ns > 0:
                tps = eval_count / (eval_duration_ns / 1_000_000_000)
            elif eval_count and total_seconds > 0:
                tps = eval_count / total_seconds
            else:
                tps = None
            return {
                "measured_speed_tps": round(tps, 3) if tps is not None else None,
                "measured_total_seconds": round(total_seconds, 3),
                "measured_output_tokens": eval_count,
                "live_error": None,
            }
        except Exception as e:
            return {
                "measured_speed_tps": None,
                "measured_total_seconds": round(time.perf_counter() - start, 3),
                "measured_output_tokens": None,
                "live_error": str(e),
            }

    def evaluate_hardware_fit(
        self,
        *,
        live: bool = False,
        live_prompt: str = DEFAULT_LIVE_PROMPT,
        live_max_tokens: int = 64,
        live_timeout: float = 120.0,
    ) -> List[RecommendedModel]:
        """Calculates memory fitness and expected throughput across all registered models.

        Hardware fit uses *physical total* GPU VRAM and RAM, not currently free
        memory. ``live=True`` runs a tiny speed probe on installed Ollama models.
        It does not re-measure benchmark quality.
        """
        total_gpu_vram = sum(max(0, g.total_vram_mb) for g in self.hardware.gpus)
        total_ram = max(0, self.hardware.host.total_ram_mb)
        combined_pool = total_gpu_vram + (total_ram * 0.7)

        installed = self.installed_ollama_models()
        installed_names = [m.name for m in installed]
        installed_by_digest: Dict[str, List[str]] = {}
        for model in installed:
            if model.digest:
                installed_by_digest.setdefault(model.digest.lower(), []).append(model.name)

        recommendations: List[RecommendedModel] = []

        for preset in ModelRegistry.list_models():
            bench = MODEL_BENCHMARKS.get(preset.id, UNKNOWN_BENCHMARK)
            benchmark_known = (
                bench.mmlu_score is not None
                or bench.humaneval_coding is not None
                or bench.math_reasoning is not None
            )
            req_mb, kv_cache_mb = self._memory_requirement_mb(preset)

            matches = self._installed_for_preset(preset, installed)
            is_installed = len(matches) > 0 or self._matches_installed_tag(preset.ollama_tag, installed_names)
            ollama_names = sorted({m.name for m in matches})
            digest = matches[0].digest if matches and matches[0].digest else None
            shares = []
            if digest:
                shares = sorted(n for n in installed_by_digest.get(digest.lower(), []) if n not in ollama_names)

            if req_mb <= total_gpu_vram:
                fit = "100% GPU VRAM"
                speed = 35.0 if any("3060" in g.name for g in self.hardware.gpus) else 25.0
                reason = "Fits completely in physical GPU VRAM with zero CPU offloading. Estimated peak generation speed."
            elif req_mb <= combined_pool:
                fit = "Hybrid Sharded (GPU+RAM)"
                speed = 14.5
                reason = "Estimated partition across physical GPU VRAM and host RAM. Static heuristic, not measured."
            else:
                fit = CPU_BOUND
                speed = 4.2
                reason = "Requires major spill to system RAM. Recommended for background batch processing only. Static heuristic."

            measured_speed_tps = None
            measured_total_seconds = None
            measured_output_tokens = None
            live_error = None
            speed_source = "static_heuristic_not_measured"

            if live and is_installed and preset.ollama_tag:
                live_result = self.measure_ollama_tps(
                    preset,
                    prompt=live_prompt,
                    max_tokens=live_max_tokens,
                    timeout=live_timeout,
                )
                measured_speed_tps = live_result.get("measured_speed_tps")
                measured_total_seconds = live_result.get("measured_total_seconds")
                measured_output_tokens = live_result.get("measured_output_tokens")
                live_error = live_result.get("live_error")
                if measured_speed_tps is not None:
                    speed_source = "ollama_eval_duration"

            recommendations.append(
                RecommendedModel(
                    preset=preset,
                    benchmark=bench,
                    benchmark_known=benchmark_known,
                    benchmark_source="loom-fabric static table" if benchmark_known else "unknown",
                    fit_status=fit,
                    fit_source="physical_total_memory",
                    estimated_speed_tps=speed,
                    speed_source=speed_source,
                    measured_speed_tps=measured_speed_tps,
                    measured_total_seconds=measured_total_seconds,
                    measured_output_tokens=measured_output_tokens,
                    live_error=live_error,
                    vram_required_mb=round(req_mb, 1),
                    kv_cache_required_mb=round(kv_cache_mb, 1),
                    is_installed=is_installed,
                    ollama_names=ollama_names,
                    ollama_digest=digest,
                    shares_ollama_digest_with=shares,
                    recommendation_reason=reason,
                )
            )

        # Sort: fitting models first, then known benchmarks, then score.
        def sort_key(r: RecommendedModel):
            score = r.benchmark.mmlu_score if r.benchmark_known and r.benchmark.mmlu_score is not None else -1.0
            return (r.fit_status != CPU_BOUND, r.benchmark_known, score)

        return sorted(recommendations, key=sort_key, reverse=True)

    def install_model_cli(self, model_tag: str) -> bool:
        """Pulls and initializes the model via Ollama CLI or native download.

        Args:
            model_tag: The identifier tag, e.g. 'qwen2.5:32b' or 'loom-70b'.

        Returns:
            True if pull succeeded, False otherwise.
        """
        preset = ModelRegistry.get_model(model_tag)
        tag = preset.ollama_tag if preset and preset.ollama_tag else model_tag

        if shutil.which("ollama"):
            logger.info(f"Triggering background pull: ollama pull {tag}")
            res = subprocess.run(["ollama", "pull", tag], capture_output=False)
            return res.returncode == 0
        return False

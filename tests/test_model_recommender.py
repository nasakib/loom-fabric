from loom.models.recommender import ModelHardwareRecommender, OllamaModelInfo
from loom.models.registry import ModelRegistry
from loom.stitch.profiler import ClusterHardwareState, GPUDeviceInfo, HostSystemInfo


def _hardware(free_vram_mb: int = 12288) -> ClusterHardwareState:
    gpu = GPUDeviceInfo(
        index=0,
        name="NVIDIA GeForce RTX 3060",
        vendor="NVIDIA",
        backend="CUDA",
        total_vram_mb=12288,
        free_vram_mb=free_vram_mb,
        used_vram_mb=12288 - free_vram_mb,
    )
    host = HostSystemInfo(
        hostname="test",
        os_name="Windows",
        total_ram_mb=65536,
        available_ram_mb=0,  # current free RAM must not change physical capability fit
        cpu_cores_physical=8,
        cpu_cores_logical=16,
        cpu_model="test",
    )
    return ClusterHardwareState(node_name="test", host=host, gpus=[gpu])


def test_unknown_models_are_not_given_placeholder_benchmark_scores(monkeypatch):
    rec = ModelHardwareRecommender(hardware_state=_hardware())
    monkeypatch.setattr(rec, "installed_ollama_models", lambda: [])

    recs = rec.evaluate_hardware_fit()
    coder = next(r for r in recs if r.preset.id == "qwen2.5-coder:7b")
    seventy_b = next(r for r in recs if r.preset.id == "loom-sovereign-70b:latest")

    assert coder.benchmark_known is False
    assert coder.benchmark_source == "unknown"
    assert coder.benchmark.mmlu_score is None
    assert coder.benchmark.humaneval_coding is None
    assert coder.benchmark.math_reasoning is None

    assert seventy_b.benchmark_known is False
    assert seventy_b.benchmark.mmlu_score is None
    assert seventy_b.benchmark.humaneval_coding is None


def test_hardware_fit_uses_physical_total_memory_not_free_memory(monkeypatch):
    rec_free = ModelHardwareRecommender(hardware_state=_hardware(free_vram_mb=12288))
    rec_used = ModelHardwareRecommender(hardware_state=_hardware(free_vram_mb=0))
    monkeypatch.setattr(rec_free, "installed_ollama_models", lambda: [])
    monkeypatch.setattr(rec_used, "installed_ollama_models", lambda: [])

    free_rec = next(r for r in rec_free.evaluate_hardware_fit() if r.preset.id == "loom-sovereign:latest")
    used_rec = next(r for r in rec_used.evaluate_hardware_fit() if r.preset.id == "loom-sovereign:latest")

    assert free_rec.fit_status == used_rec.fit_status
    assert free_rec.vram_required_mb == used_rec.vram_required_mb
    assert free_rec.fit_source == "physical_total_memory"


def test_local_installation_uses_exact_names_not_substrings(monkeypatch):
    rec = ModelHardwareRecommender(hardware_state=_hardware())
    preset = ModelRegistry.get_model("loom-sovereign:latest")
    assert preset is not None

    monkeypatch.setattr(
        rec,
        "installed_ollama_models",
        lambda: [OllamaModelInfo(name="loom-sovereign-70b:latest", digest="abc")],
    )
    assert rec.check_local_installation(preset) is False

    monkeypatch.setattr(
        rec,
        "installed_ollama_models",
        lambda: [OllamaModelInfo(name="loom-sovereign:latest", digest="abc")],
    )
    assert rec.check_local_installation(preset) is True


def test_ollama_latest_and_duplicate_digest_aliases_are_reported(monkeypatch):
    rec = ModelHardwareRecommender(hardware_state=_hardware())
    monkeypatch.setattr(
        rec,
        "installed_ollama_models",
        lambda: [
            OllamaModelInfo(name="qwen2.5-coder:latest", digest="same"),
            OllamaModelInfo(name="qwen2.5-coder:7b", digest="same"),
        ],
    )

    coder = next(r for r in rec.evaluate_hardware_fit() if r.preset.id == "qwen2.5-coder:7b")
    assert coder.is_installed is True
    assert sorted(coder.ollama_names) == ["qwen2.5-coder:7b", "qwen2.5-coder:latest"]
    assert coder.ollama_digest == "same"


def test_model_registry_aliases_and_latest_normalization():
    assert ModelRegistry.get_model("loom-70b").id == "loom-70b:latest"
    assert ModelRegistry.get_model("loom-70b:latest").id == "loom-70b:latest"
    assert ModelRegistry.get_model("loom-70b-sovereign").id == "loom-70b:latest"
    assert ModelRegistry.get_model("loom-70b-sovereign:latest").id == "loom-70b:latest"
    assert ModelRegistry.get_model("qwen2.5-coder").id == "qwen2.5-coder:7b"
    assert ModelRegistry.get_model("qwen2.5-coder:latest").id == "qwen2.5-coder:7b"
    assert ModelRegistry.get_model("ollama/qwen2.5-coder:7b").id == "qwen2.5-coder:7b"

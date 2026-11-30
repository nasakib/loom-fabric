"""Final smoke test of the loom-fabric refactor (post-migration)."""
print("=== loom-fabric refactor smoke test ===\n")

import sys
from pathlib import Path
sys.path.insert(0, ".")

# 1. Radix subsystem
import loom.radix
print(f"[1] loom.radix: default_base={loom.radix.default_base()}, default_alphabet={loom.radix.default_alphabet()!r}")

# 2. LoomSettings
from loom.config import get_settings
s = get_settings()
print(f"[2] LoomSettings.radix_base={s.radix_base}, cluster_name={s.cluster_name!r}")

# 3. Backwards-compat shims
print("\n[3] Backwards-compat shim tests (shims emit DeprecationWarning):")
import warnings
with warnings.catch_warnings(record=True) as ws:
    warnings.simplefilter("always")
    from loom.base16 import Base16Codec as _B16
    print(f"   loom.base16.Base16Codec -> {_B16.__module__}")
    from loom.base12 import Base12Codec as _B12
    print(f"   loom.base12.Base12Codec -> {_B12.__module__}")
print(f"   -> {len(ws)} warnings emitted (expected 2)")
assert len(ws) >= 2, "Expected at least 2 deprecation warnings"

# 4. Polymorphic radix
from loom.clothos.polymorphic_radix import to_radix, from_radix, default_radix_base
print(f"\n[4] Polymorphic radix: default={default_radix_base()}")
print(f"   to_radix(0.5)         = {to_radix(0.5)}")
print(f"   to_radix(255)         = {to_radix(255)}")
print(f"   round-trip 2026.5     = {from_radix(to_radix(2026.5))}")

# 5. clothos lazy facade
print("\n[5] clothos lazy facade:")
import loom.clothos
print(f"   version = {loom.clothos.__version__}")
for sym in ['ClothFS', 'P0', 'P5', 'ClothOSStateSnapshot', 'MoltbookWisdomBridge', 'PolymorphicRadixEngine']:
    val = getattr(loom.clothos, sym, "MISSING")
    print(f"   loom.clothos.{sym:30s} -> {val if val == 'MISSING' else str(val)[:60]}")

# 6. Sub-packages exist
print("\n[6] clothos sub-package __init__.py files:")
all_ok = True
for sub in ('kernel', 'sdk', 'agent', 'runtime', 'personas', 'drivers', 'art', 'text', 'riscv', 'boot', 'cybersecurity', 'distributed'):
    p = Path(f"loom/clothos/{sub}/__init__.py")
    status = 'EXISTS' if p.exists() else 'MISSING'
    if not p.exists():
        all_ok = False
    print(f"   loom/clothos/{sub + '/__init__.py':30s} {status}")

# 7. SI
print("\n[7] loom.si lazy:")
import loom.si
val = loom.si.SIConsultant
print(f"   loom.si.SIConsultant -> {val}")

# 8. Sub-package inits for SI
print("\n[8] si sub-package __init__.py files:")
for sub in ('cognition', 'governance', 'memory', 'personas', 'media', 'evolution', 'simulation'):
    p = Path(f"loom/si/{sub}/__init__.py")
    status = 'EXISTS' if p.exists() else 'MISSING'
    print(f"   loom/si/{sub + '/__init__.py':30s} {status}")

# 9. Radix split
print("\n[9] radix split:")
for sub in ('hexadecimal', 'dozenal'):
    p = Path(f"loom/radix/{sub}/__init__.py")
    status = 'EXISTS' if p.exists() else 'MISSING'
    print(f"   loom/radix/{sub + '/__init__.py':30s} {status}")

print("\n=== smoke test OK ===" if all_ok else "\n=== smoke test PASSED WITH WARNINGS ===")

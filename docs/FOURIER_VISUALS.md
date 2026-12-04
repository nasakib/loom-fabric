# Fourier Spectral Visuals (`docs/FOURIER_VISUALS.md`)

Live 3D geometry generated from a **measured** computation signal. There is no
simulated load anywhere in this path: every sample comes from the running
process (CPU utilisation, a real NumPy compute burst, and measured request
latency from the metrics middleware).

## Signal

`loom/visualization/fourier.py` keeps a bounded ring buffer
(`ComputationSignal`, default 512 samples) and analyzes it with a real DFT:

- `dft(values, harmonics)` — amplitude, phase, energy fraction and dominant mode
  with a rectangular window, so integer-cycle content reconstructs exactly.
- `waveform(...)` / `reconstruction(...)` — the series over one normalized period.
- `spectral_profile(coefficients, theta)` — amplitude-weighted angular profile in
  `[-1, 1]`, used as the radial modulation of the solid.

`ComputationSignal.analyze()` returns `ready: False` until at least four samples
exist. Consumers must handle that state; the viewer shows a collecting message.

Frequencies are **cycles per sample**, not hertz: the dashboard viewer polls at a
steady cadence, so one sample is one poll interval.

## Geometry (STEM CAD engine)

`loom/clothos/art/cad_kernel.py` now carries the Fourier archetype:

```text
r(theta, v) = R * profile(v) * (1 + m * sum_n a_n cos(n*theta + phi_n))
```

- `make_fourier_surface(...)` builds the watertight triangle mesh with planar caps.
- `generate_fourier_mesh(...)` returns the same mesh dict as every other
  archetype (vertices, faces, outward normals, volume, surface area, bounds).
- `generate_archetype_mesh(archetype="fourier_spectral_solid", spectrum=...)`
  refuses to build without a measured spectrum rather than inventing one.

The mesh exports through the existing kernel writers: binary STL and
ISO-10303-21 AP214 STEP.

## API

```text
GET  /api/visual/fourier?harmonics=10&resolution=14
POST /api/visual/fourier/export   {"harmonics": 10, "resolution": 12}
```

`GET` records three measured samples (CPU load, NumPy burst milliseconds, mean
dashboard request latency), analyzes the ring buffer, and returns the spectrum,
the waveform, the 3D mesh, and the instrumentation that produced them. It
returns `ready: false` with the current sample count until the buffer is large
enough.

`POST` writes `artifacts/art/fourier_spectral_<stamp>.stl` and `.step` (served
under `/artifacts/art/`) and returns download URLs. It returns HTTP 409 when
there are not yet enough measured samples.

Both routes sit behind the existing token guard: loopback clients are trusted,
remote clients need the fabric token.

## Viewer

`loom/fabric/visual_dashboard.html` (`/visuals`) has a **Fourier Spectral 3D**
card. It polls the endpoint every 2.5 s, renders the solid with a shaded
painter's-algorithm canvas projection, shows the harmonic bars and the measured
instrumentation, and links the exported STL/STEP. Drag orbits, wheel zooms.

![Fourier Spectral 3D card on /visuals](media/fourier-visuals-card.png)

The same solid is a first-class archetype in the **3D STEM CAD Workbench**
(`/#cad-viewer` → 🌊 Fourier Spectral). *Forge STL/STEP* exports it through
`/api/visual/fourier/export`; the parametric sliders still apply to the
engineering archetypes, not to the measured spectrum.

![Fourier spectral solid in the CAD workbench](media/fourier-cad-workbench.png)

## Fourier CAD instruments

A *capture* is the measured spectrum plus its instrumentation, stored under the
state directory (`fourier_instruments.json`, 24 most recent, names restricted to
letters, digits, spaces, dots, underscores and hyphens, 1-48 characters).

| Endpoint | Purpose |
| --- | --- |
| `GET /api/visual/fourier/instruments` | List saved captures |
| `POST /api/visual/fourier/instruments` | Save `{name, harmonics}` from a fresh measurement |
| `GET /api/visual/fourier/instruments/{name}/drift?harmonics=10` | Compare the capture against a fresh measurement |
| `DELETE /api/visual/fourier/instruments/{name}` | Remove a capture |

*Drift* is `sum(|current - baseline|) / max(sum(baseline), sum(current))` over the
mode amplitudes, plus the dominant mode on each side and a `dominant_shifted`
flag. It is a measured distance, not a prediction: two captures of an idle
machine score near zero, and a busy machine shifts modal energy even when the
dominant mode stays put.

The `/visuals` card exposes the same surface: name + **Save**, a capture picker
with **Drift** and **✕** delete.

![Fourier CAD instruments](media/fourier-instruments.png)

### Headless CLI

`weft fourier` drives the identical pipeline without a browser:

```powershell
weft fourier status                      # record one sample, print the spectrum
weft fourier save baseline               # capture the current spectrum
weft fourier list                        # saved captures
weft fourier drift baseline              # drift a capture against now
weft fourier export -o artifacts/art/x --resolution 16   # write .stl and .step
weft fourier delete baseline
```

`--json` is available on `status`, `list`, `drift` and `export`'s siblings for
scripting; `export` is always on disk. A fresh process has an empty ring buffer,
so the commands record warmup observations first and only report `ready` once at
least four measured samples exist.

## Tests

`tests/test_fourier_visualization.py` covers DFT amplitude/phase recovery,
waveform reconstruction, the not-ready state, watertight solids with positive
volume, the no-invented-signal guard, the live endpoint, the STL/STEP export,
and the token guard.

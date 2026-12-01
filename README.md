# golden-blueprint-v29

**Golden Blueprint V29** — Open-source concurrent Python 3 runner, multi-fuel & thermal simulation (syngas, hemp diesel, methanol, biochar/nano-carbon), hydronics, Air Genie ductwork, winter TEG array, microgrid verification, and Multi-Regime Adjustable Valve engineering suite (ZIP 45661; CERN-OHL-S-2.0 / CC BY-SA 4.0 / Apache-2.0 & MIT; 2026-12-01T11:18:00Z).

---

## Repository Contents

* **`v29_open_source_runner.py`** — Concurrent Python 3 simulation runner for multi-fuel synthesis, hydronics, Air Genie ductwork, winter TEG arrays, and off-grid microgrid verification.
* **`golden_blueprint_v29_master_valve.py`** — Zero-dependency compiled Python 3 suite for the Multi-Regime Adjustable Valve:
  1. **IEEE 754 Precision Matrix Generator:** Automatically compiles and exports the 48-state, 4-decimal `valve_sweep_matrix.csv` across scale factors (`0.50`–`1.50`), offset ratios (`0.00`–`0.45`), and cryogenic/room temperatures (`20 K` / `300 K`).
  2. **Multi-Regime Optimal Selector:** Solves peak efficiency configurations across **Liquid**, **Gas**, **Optical/Light** (symmetric splitter and asymmetric isolator), and **2DEG** (GaAs/graphene) carrier regimes.
  3. **Mechanical Dual-Check Calibrator:** Computes exact `1"-14 UNS` fine-thread dial turns and spring compression (`18.5 N/mm` 12 AWG hex-honeycomb spring, `0.500 in` nano-silica coated ball) for any target PSI cracking threshold.
* **`LICENSE`** — Open-source hardware and software licensing terms.

---

## Quick Start (Python 3 / Pydroid 3 / Codespaces)

No third-party libraries are required (`csv`, `math`, and `os` standard library only):

```bash
python3 golden_blueprint_v29_master_valve.py
```

Running the master valve script automatically builds `valve_sweep_matrix.csv` in the local working directory and outputs verified regime targets and mechanical dial settings.

---

## Verified Solid-State & Mechanical Calibration Summary

| Carrier Regime | Mode | Temp | Optimal Scale | Offset Ratio | Key Verified Performance |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Liquid** | Asymmetric | 20 K | `1.5000` | `0.4000` | Diodicity: `18.6000` (low forward drag) |
| **Gas** | Asymmetric | 20 K | `1.5000` | `0.4000` | Diodicity: `18.6000` (compressible subsonic) |
| **Light (Optical)** | Symmetric | 20 K | `1.0000` | `0.0000` | Lossless forward transmission: `100.0000%` |
| **Light (Optical)** | Asymmetric | 20 K | `1.0000` | `0.4000` | Optical isolation diode: `85.0000%` fwd |
| **2DEG (GaAs)** | Asymmetric | 20 K | `0.7500` | `0.4000` | Electron hydrodynamic diodicity: `41.3474` |
| **2DEG (Graphene)** | Asymmetric | 300 K | `0.8500` | `0.4000` | Joule heat reduction: `37.6219%` |

### `1"-14 UNS` Mechanical Dual-Check Dial Thresholds
* **50.00 PSI** → `1.3011` dial turns (`2.3606 mm` compression)
* **96.07 PSI** → `2.4999` dial turns (`4.5355 mm` compression)
* **150.00 PSI** → `3.9033` dial turns (`7.0818 mm` compression)


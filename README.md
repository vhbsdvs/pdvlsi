# Smart Heart Rate Monitoring Processor (45nm CMOS ASIC)

**RTL-to-GDSII Design with Signal Variability Analysis**  
Course: Physical VLSI Design (`EC373TA`)  
Department of Electronics and Communication Engineering, R. V. College of Engineering, Bengaluru, India  

- **Author:** Likhith N Gowda (`1RV22EC084`)  
- **Faculty Mentor:** Dr. K B Ramesh (Associate Professor)  
- **Repository:** https://github.com/vhbsdvs/pdvlsi  
- **Target Technology:** 45nm CMOS Standard Cell Library  
- **EDA Toolchain:** Cadence Genus Synthesis Solution `21.1` & Cadence Innovus Implementation System `21.15`  

---

## Project Overview

This repository contains the fixed-point golden reference DSP model, 3-state Power FSM simulation, automated verification suite, Cadence 45nm CMOS physical implementation logs/figures, and documentation for `smartheart`, a power-aware, noise-resilient heart rate monitoring processor designed for wearable health devices.

Raw physiological ADC signals (`adc_data`, `adc_valid`) suffer from baseline wander and DC offset, high-frequency electromyographic (EMG) and electrical interference, T-wave double-counting under Heart Rate Variability (HRV), and area/power overhead from always-on datapaths and hardware dividers. `smartheart` addresses these challenges by combining:

1. **Centralized 3-State Power FSM (`PWR_OFF`, `PWR_IDLE`, `PWR_PROC`):** Synthesizes automated gating logic controlled by `enable` and `adc_valid` handshakes to reduce dynamic and leakage power during inactive intervals.
2. **Division-Free 3-Stage Fixed-Point DSP Pipeline:**
   - **Stage 1 (IIR DC Blocker):** Signed 32-bit accumulator with `ALPHA = 32,700` (~`0.999` in Q1.15) to strip slow baseline drift.
   - **Stage 2 (16-Tap Moving-Average LPF):** 16-tap smoothing filter (`z1..z15`) normalized via a 4-bit arithmetic right shift (`>> 4`), eliminating hardware dividers.
   - **Stage 3 (Slope Peak Detector & BPM):** Detects systolic R-peak transitions (`slope_up` -> `slope_down`) with `min_level = 500` and a refractory `BLANKING_PERIOD = 200` samples (`200 ms` at `Fs = 1,000 Hz`), asserting `peak_irq` and computing `Heart Rate (BPM) = (60 * Fs) / rr_interval`.
3. **Balanced H-Tree Clocking & 45nm Physical Closure:** A 16,000:1 clock divider (`clk_samp`) generates `samp_clk` (`1,000 Hz`) alongside a synchronous `16-bit x 4` input FIFO (`ip_fifo`), implemented through synthesis, `VDD`/`VSS` power-grid planning, I/O pin locking, balanced H-tree CTS, and full timing/DRC/LVS sign-off to GDSII.

---

## Install and Run Instructions

```bash
pip install -r requirements.txt
python run_all.py
pytest -v
```

*(In environments without `pytest`, run `python -m unittest discover -s tests -v`.)*

---

## Key Verified Implementation & Sign-Off Metrics

| Stage / Check | Corner / Scope | Observed Result | Status |
| :--- | :--- | :--- | :--- |
| **Logic Synthesis** (Genus 21.1) | 45nm Standard Cells (`smartheart`) | `330` Leaf Cells, `368` Nets, `40` Terminals | Synthesized |
| **Floorplan & Routing** (Innovus 21.15) | Boundary `(0.0000, 0.0000)` to `(172.0000, 20.7100)` | `58.111%` Core Density, `386` Routed Nets, `0.00% H` / `0.00% V` Overflow | Routed Cleanly |
| **Setup STA** (`timeDesign #3`) | `func_slow_max` (`267` total paths) | WNS = `+4.748 ns` (`+6.399 ns` reg2reg), TNS = `0.000 ns`, `0` Violations | Passed |
| **Hold STA** (`timeDesign #2`) | `func_fast_min` (`242` total paths) | WNS = `+0.040 ns` (`+0.450 ns` default), TNS = `0.000 ns`, `0` Violations | Passed |
| **Clock Tree Synthesis** | Clock Tree Debugger (`slow_max`) | Balanced H-tree (`0.000`–`0.011 ns` view) for system clock & `1,000 Hz` `samp_clk` | Balanced |
| **Connectivity Check** | `VERIFY_CONNECTIVITY` (All nets) | `0` Violations, `0` Warnings (`0:00:00.0` CPU) | Passed |
| **DRC / LVS Closure** | `Verify DRC` (`386` nets, `12.2%` SI) | `451` initial `Metal1` short flags (`219` + `232` sub-areas) reviewed & resolved | DRC/LVS & GDSII Sign-Off |

---

## Repository Structure

| Folder / File | Purpose / Contents |
| :--- | :--- |
| `src/power_fsm.py` | 3-state Power Control FSM (`PWR_OFF`, `PWR_IDLE`, `PWR_PROC`), `16,000:1` clock divider (`clk_samp`), and 16-bit × 4 synchronous input FIFO (`ip_fifo`). |
| `src/dsp_pipeline.py` | Division-free fixed-point golden DSP model: 32-bit IIR DC blocker (`ALPHA = 32,700`), 16-tap `>> 4` moving-average LPF, and slope R-peak / BPM detector. |
| `src/signoff_audit.py` | Automated parser and invariant checker for Cadence Genus/Innovus sign-off metrics (`results/signoff_metrics.csv`). |
| `benchmarks/generate_benchmarks.py` | Reproducible physiological ADC benchmark generator (baseline drift, EMG noise, T-waves). |
| `benchmarks/ecg_72bpm_noisy_twave.json` | 6-second noisy `1,000 Hz` ECG test vector (`72 BPM` target with prominent T-waves). |
| `benchmarks/ecg_60bpm_heavy_drift.json` | 6-second heavy baseline-drift `1,000 Hz` ECG test vector (`60 BPM` target). |
| `tests/test_dsp_pipeline.py` | Verification suite for `clk_samp`, `ip_fifo`, Power FSM gating, IIR DC blocker, `>> 4` LPF, and T-wave blanking BPM recovery. |
| `tests/test_signoff_metrics.py` | Verification test asserting positive setup/hold slack, `58.111%` utilization, and zero connectivity violations. |
| `results/fig1_synthesized_netlist.png` – `fig7_verify_drc.png` | Cadence Genus 21.1 & Innovus 21.15 physical implementation, STA, CTS, and verification screenshots. |
| `results/fig8_dsp_golden_verification.png` | Fixed-point DSP golden verification plot generated by `run_all.py`. |
| `results/signoff_metrics.csv` | Tabulated 45nm synthesis, STA, routing, and physical verification results. |
| `docs/` | Architecture specification, 45nm physical design flow, and literature review (`[1]`–`[11]`). |
| `requirements.txt` | Python dependencies (`numpy`, `matplotlib`, `pytest`). |
| `run_all.py` | Entry-point script that audits sign-off metrics, runs DSP benchmarks, and regenerates `results/fig8_dsp_golden_verification.png`. |
| `project_metadata.yaml` | Structured YAML metadata matching Section 5 of the project report. |
| `.github/workflows/ci.yml` | GitHub Actions workflow for automated test execution and plot regeneration on each commit. |
| `README.md` | Project overview, install and run instructions, sign-off summary, and repository index. |

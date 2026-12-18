# Processor Architecture and DSP Pipeline

## 1. Problem Statement & Motivation
Raw physiological ADC signals (`adc_data`, `adc_valid`) present four core challenges for wearable heart-rate monitors:
1. **Baseline Wander & DC Offset:** Respiration and electrode displacement introduce slow-moving drift that shifts signal thresholds.
2. **High-Frequency Noise:** Muscle activity (EMG) and external electrical interference introduce spurious spikes.
3. **T-Wave & Amplitude Variability:** Natural Heart Rate Variability (HRV) fluctuations and prominent T-waves trigger false double-counting.
4. **Hardware & Power Overhead:** Always-on datapaths and division units waste silicon area and battery power, while clock skew on derived sampling clocks degrades `rr_interval` and HRV timing precision.

## 2. Centralized Control & Data Ingestion
- **Power Control FSM (`power_fsm`):** Operates across three encoded states:
  - `PWR_OFF` (`2'b00`)
  - `PWR_IDLE` (`2'b01`)
  - `PWR_PROC` (`2'b10`)
  Transitions are driven by `enable` and `adc_valid`, synthesizing into automated power-gating control to cut dynamic switching and leakage in inactive blocks.
- **Clock Divider (`clk_samp`):** Divides the master system clock by `16,000:1` to produce a stable `1,000 Hz` sampling clock (`samp_clk`).
- **Input FIFO (`ip_fifo`):** Synchronous 16-bit wide, 4-entry deep buffer with overflow/underflow checks; clears cleanly when entering `PWR_OFF`.

## 3. Multi-Stage Division-Free Fixed-Point DSP Pipeline
| Stage | Block | Key Parameters & Arithmetic |
| :---: | :--- | :--- |
| **Stage 1** | IIR DC Blocker | 1st-order IIR filter, signed 32-bit accumulator, `ALPHA = 32,700` (~`0.999` in Q1.15) |
| **Stage 2** | 16-Tap Low-Pass Filter | 16-tap moving average (`z1..z15`) using 4-bit arithmetic right shift (`>> 4`) |
| **Stage 3** | Slope Peak Detector & BPM | `slope_up` -> `slope_down` transitions, `min_level = 500`, `BLANKING_PERIOD = 200` samples (`200 ms`) |

**BPM Calculation (`Fs = 1,000 Hz`):**
```text
Heart Rate (BPM) = (60 * Fs) / rr_interval
```

## 4. Key Innovations
1. **FSM-Driven Power-Aware Synthesis:** Maps `PWR_OFF`, `PWR_IDLE`, and `PWR_PROC` into automated gating logic.
2. **Division-Free Fixed-Point DSP:** Replaces area-heavy dividers with Q1.15 feedback and `>> 4` bit-shift averaging.
3. **Artifact-Resilient Peak & HRV Detection:** Enforces `min_level = 500` and `200`-sample blanking to eliminate T-wave double-counting.
4. **Jitter-Minimized H-Tree Clocking:** Balanced H-tree CTS preserves `1,000 Hz` `samp_clk` stability for `rr_interval` accuracy.

"""Entry-point verification script for SmartHeart fixed-point DSP and sign-off metrics."""

import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

from src.power_fsm import PowerFSM, PWR_PROC
from src.dsp_pipeline import SmartHeartDSPPipeline
from src.signoff_audit import load_signoff_metrics, verify_signoff_closure


ROOT = Path(__file__).resolve().parent


def run_benchmark_verification(benchmark_file: Path) -> tuple[dict, np.ndarray, np.ndarray, list[int], list[int]]:
    data = json.loads(benchmark_file.read_text(encoding="utf-8"))
    fsm = PowerFSM()
    dsp = SmartHeartDSPPipeline(fs_hz=data["fs_hz"], alpha_q1_15=32700, min_level=500, blanking_period=200)

    raw_vals = []
    lpf_vals = []
    peak_indices = []
    bpm_trace = []

    for idx, sample in enumerate(data["samples"]):
        state, gated_sample = fsm.step(enable=True, adc_valid=True, adc_data=sample)
        assert state == PWR_PROC and gated_sample is not None
        out = dsp.step(gated_sample)
        raw_vals.append(out["raw"])
        lpf_vals.append(out["lpf"])
        if out["peak_irq"]:
            peak_indices.append(idx)
        bpm_trace.append(out["bpm"])

    return data, np.array(raw_vals), np.array(lpf_vals), peak_indices, bpm_trace


def main() -> None:
    rows = load_signoff_metrics(ROOT / "results" / "signoff_metrics.csv")
    signoff = verify_signoff_closure(rows)
    print(
        f"[Sign-Off Audit] Setup WNS=+{signoff['setup_wns_ns']:.3f} ns | "
        f"Hold WNS=+{signoff['hold_wns_ns']:.3f} ns | "
        f"Density={signoff['core_density_pct']:.3f}% | "
        f"Connectivity Violations={signoff['connectivity_violations']}"
    )

    b1_path = ROOT / "benchmarks" / "ecg_72bpm_noisy_twave.json"
    b2_path = ROOT / "benchmarks" / "ecg_60bpm_heavy_drift.json"

    for bpath in (b1_path, b2_path):
        data, raw_arr, lpf_arr, peaks, bpm_trace = run_benchmark_verification(bpath)
        valid_bpms = [b for b in bpm_trace if b > 0]
        median_bpm = int(np.median(valid_bpms)) if valid_bpms else 0
        print(
            f"[DSP Golden Model] {data['name']}: expected={data['expected_bpm']} BPM, "
            f"detected_peaks={len(peaks)}, median_computed={median_bpm} BPM"
        )
        if bpath == b1_path:
            t = np.arange(len(raw_arr)) / data["fs_hz"]
            fig, axes = plt.subplots(3, 1, figsize=(9.5, 6.8), sharex=True)
            axes[0].plot(t, raw_arr, color="#1f4e78", linewidth=0.9)
            axes[0].set_title("Raw Physiological ADC Input (DC Offset + Baseline Drift + EMG + T-Waves)")
            axes[0].set_ylabel("ADC Code")
            axes[0].grid(True, alpha=0.3)

            axes[1].plot(t, lpf_arr, color="#2e75b6", linewidth=1.0, label="After IIR DC Blocker + 16-Tap LPF (>>4)")
            axes[1].axhline(500, color="#c00000", linestyle="--", linewidth=0.9, label="min_level = 500")
            axes[1].scatter(t[peaks], lpf_arr[peaks], color="#c00000", zorder=5, s=36, label="Detected R-Peaks (200 ms blanking)")
            axes[1].set_title("Filtered DSP Waveform & Artifact-Resilient R-Peak Detection")
            axes[1].set_ylabel("Filtered Level")
            axes[1].legend(loc="upper right", fontsize=8)
            axes[1].grid(True, alpha=0.3)

            axes[2].step(t, bpm_trace, where="post", color="#38761d", linewidth=1.3, label="Computed BPM")
            axes[2].axhline(data["expected_bpm"], color="#444444", linestyle=":", linewidth=1.0, label=f"Target = {data['expected_bpm']} BPM")
            axes[2].set_title("Real-Time Heart Rate Output: BPM = (60 * Fs) / rr_interval")
            axes[2].set_xlabel("Time (s)")
            axes[2].set_ylabel("BPM")
            axes[2].set_ylim(0, 110)
            axes[2].legend(loc="lower right", fontsize=8)
            axes[2].grid(True, alpha=0.3)

            fig.tight_layout()
            out_png = ROOT / "results" / "fig8_dsp_golden_verification.png"
            fig.savefig(out_png, dpi=200)
            plt.close(fig)
            print(f"[Saved Plot] {out_png}")


if __name__ == "__main__":
    main()

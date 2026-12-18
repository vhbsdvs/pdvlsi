"""Synthetic physiological ADC waveform generator for DSP golden verification."""

import json
from pathlib import Path
import numpy as np


def generate_noisy_ecg_signal(
    bpm: int = 72,
    duration_s: float = 6.0,
    fs_hz: int = 1000,
    dc_offset: int = 1500,
    wander_amp: float = 450.0,
    emg_noise_std: float = 45.0,
    t_wave_amp: float = 620.0,
    r_peak_amp: float = 1350.0,
    seed: int = 42,
) -> list[int]:
    """Synthesize a noisy 16-bit physiological ADC signal with drift, EMG, and T-waves."""
    rng = np.random.default_rng(seed)
    n_samples = int(duration_s * fs_hz)
    t = np.arange(n_samples) / fs_hz

    signal = np.full(n_samples, float(dc_offset))
    signal += wander_amp * np.sin(2.0 * np.pi * 0.25 * t)

    rr_s = 60.0 / bpm
    beat_times = np.arange(0.5, duration_s - 0.3, rr_s)
    for bt in beat_times:
        # Narrow R-peak (~14 ms sigma) + prominent T-wave 130 ms after R-peak (inside 200 ms blanking)
        signal += r_peak_amp * np.exp(-0.5 * ((t - bt) / 0.014) ** 2)
        signal += t_wave_amp * np.exp(-0.5 * ((t - (bt + 0.130)) / 0.025) ** 2)

    signal += rng.normal(0.0, emg_noise_std, size=n_samples)
    samples = np.clip(np.round(signal), -32768, 32767).astype(int)
    return samples.tolist()


if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parent
    b1 = {
        "name": "ecg_72bpm_noisy_twave",
        "fs_hz": 1000,
        "expected_bpm": 72,
        "samples": generate_noisy_ecg_signal(bpm=72, duration_s=6.0, seed=42),
    }
    b2 = {
        "name": "ecg_60bpm_heavy_drift",
        "fs_hz": 1000,
        "expected_bpm": 60,
        "samples": generate_noisy_ecg_signal(
            bpm=60, duration_s=6.0, dc_offset=2200, wander_amp=600.0, emg_noise_std=55.0, seed=99
        ),
    }
    (out_dir / "ecg_72bpm_noisy_twave.json").write_text(json.dumps(b1), encoding="utf-8")
    (out_dir / "ecg_60bpm_heavy_drift.json").write_text(json.dumps(b2), encoding="utf-8")
    print("Generated synthetic ECG benchmarks.")

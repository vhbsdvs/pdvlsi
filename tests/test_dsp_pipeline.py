"""Unit tests for Power FSM, 16,000:1 clock divider, ip_fifo, and 3-stage DSP."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.power_fsm import ClockDivider, InputFIFO, PowerFSM, PWR_OFF, PWR_IDLE, PWR_PROC
from src.dsp_pipeline import IIRDCBlocker, MovingAverageLPF16, SmartHeartDSPPipeline


class TestPowerFSMAndClocking(unittest.TestCase):
    def test_clock_divider_1000hz(self):
        div = ClockDivider(ratio=16000, master_freq_hz=16_000_000)
        self.assertEqual(div.samp_freq_hz, 1000)
        pulses = div.step_master_cycles(32000)
        self.assertEqual(pulses, 2)

    def test_fifo_depth_and_pwr_off_clear(self):
        fifo = InputFIFO(width_bits=16, depth=4)
        for v in (10, 20, 30, 40):
            self.assertTrue(fifo.push(v))
        self.assertTrue(fifo.is_full)
        self.assertFalse(fifo.push(50))
        self.assertTrue(fifo.overflow)

        fsm = PowerFSM(fifo=fifo)
        state, sample = fsm.step(enable=False, adc_valid=True, adc_data=99)
        self.assertEqual(state, PWR_OFF)
        self.assertIsNone(sample)
        self.assertTrue(fsm.fifo.is_empty)
        self.assertFalse(fsm.dsp_clock_enabled)

    def test_fsm_idle_and_proc_states(self):
        fsm = PowerFSM()
        st, out = fsm.step(enable=True, adc_valid=False)
        self.assertEqual(st, PWR_IDLE)
        self.assertIsNone(out)

        st, out = fsm.step(enable=True, adc_valid=True, adc_data=512)
        self.assertEqual(st, PWR_PROC)
        self.assertEqual(out, 512)
        self.assertTrue(fsm.dsp_clock_enabled)


class TestDSPPipeline(unittest.TestCase):
    def test_dc_blocker_rejects_constant_offset(self):
        dc = IIRDCBlocker(alpha_q1_15=32700)
        out = [dc.process(2000) for _ in range(1500)]
        self.assertLess(abs(out[-1]), 150)

    def test_16tap_lpf_arithmetic_shift(self):
        lpf = MovingAverageLPF16(taps=16)
        for _ in range(16):
            val = lpf.process(160)
        self.assertEqual(val, 160)
        neg = None
        lpf.reset()
        for _ in range(16):
            neg = lpf.process(-160)
        self.assertEqual(neg, -160)

    def test_bpm_recovery_with_twave_blanking(self):
        for fname in ("ecg_72bpm_noisy_twave.json", "ecg_60bpm_heavy_drift.json"):
            data = json.loads((ROOT / "benchmarks" / fname).read_text(encoding="utf-8"))
            dsp = SmartHeartDSPPipeline(fs_hz=data["fs_hz"], alpha_q1_15=32700, min_level=500, blanking_period=200)
            bpms = []
            peaks = 0
            for s in data["samples"]:
                res = dsp.step(s)
                if res["peak_irq"]:
                    peaks += 1
                    if res["bpm"] > 0:
                        bpms.append(res["bpm"])
            self.assertGreaterEqual(peaks, 4)
            median_bpm = sorted(bpms)[len(bpms) // 2]
            self.assertLessEqual(abs(median_bpm - data["expected_bpm"]), 2)


if __name__ == "__main__":
    unittest.main()

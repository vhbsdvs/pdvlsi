"""Division-free fixed-point 3-stage DSP pipeline and BPM detector."""

from collections import deque
from dataclasses import dataclass, field


def _arith_rshift(value: int, shift: int) -> int:
    """Explicit arithmetic right shift matching Verilog >>> semantics."""
    return value >> shift


def _clamp_int32(value: int) -> int:
    """Wrap/clamp accumulator to signed 32-bit range."""
    min_i32 = -(1 << 31)
    max_i32 = (1 << 31) - 1
    if value < min_i32:
        return min_i32
    if value > max_i32:
        return max_i32
    return value


@dataclass
class IIRDCBlocker:
    """Stage 1: 1st-order IIR DC blocker with signed 32-bit accumulator."""

    alpha_q1_15: int = 32700  # ~0.999 in Q1.15
    _x_prev: int = 0
    _acc_y: int = 0
    _initialized: bool = False

    def reset(self) -> None:
        self._x_prev = 0
        self._acc_y = 0
        self._initialized = False

    def process(self, x_in: int) -> int:
        if not self._initialized:
            self._x_prev = int(x_in)
            self._initialized = True
            return 0
        diff = int(x_in) - self._x_prev
        fb = _arith_rshift(self.alpha_q1_15 * self._acc_y, 15)
        y_out = _clamp_int32(diff + fb)
        self._x_prev = int(x_in)
        self._acc_y = y_out
        return y_out


@dataclass
class MovingAverageLPF16:
    """Stage 2: Division-free 16-tap moving-average LPF via 4-bit shift (>> 4)."""

    taps: int = 16
    _delay_line: deque = field(default_factory=lambda: deque([0] * 16, maxlen=16))

    def reset(self) -> None:
        self._delay_line = deque([0] * self.taps, maxlen=self.taps)

    def process(self, x_in: int) -> int:
        self._delay_line.appendleft(int(x_in))
        acc_sum = sum(self._delay_line)
        return _arith_rshift(acc_sum, 4)


@dataclass
class SlopePeakDetector:
    """Stage 3: Slope-transition systolic R-peak detector and BPM calculator."""

    fs_hz: int = 1000
    min_level: int = 500
    blanking_period: int = 200
    _prev1: int = 0
    _prev2: int = 0
    _blank_cnt: int = 0
    _rr_counter: int = 0
    _seen_first_peak: bool = False
    last_rr_interval: int = 0
    last_bpm: int = 0

    def reset(self) -> None:
        self._prev1 = 0
        self._prev2 = 0
        self._blank_cnt = 0
        self._rr_counter = 0
        self._seen_first_peak = False
        self.last_rr_interval = 0
        self.last_bpm = 0

    def process(self, sample: int) -> tuple[bool, int, int]:
        """Return (peak_irq, rr_interval, bpm) for one filtered sample."""
        if self._seen_first_peak:
            self._rr_counter += 1
        if self._blank_cnt > 0:
            self._blank_cnt -= 1

        slope_up = self._prev1 > self._prev2
        slope_down = sample <= self._prev1
        peak_irq = False

        if (
            slope_up
            and slope_down
            and self._prev1 >= self.min_level
            and self._blank_cnt == 0
        ):
            peak_irq = True
            if self._seen_first_peak and self._rr_counter > 0:
                self.last_rr_interval = self._rr_counter
                self.last_bpm = (60 * self.fs_hz) // self.last_rr_interval
            self._seen_first_peak = True
            self._rr_counter = 0
            self._blank_cnt = self.blanking_period

        self._prev2 = self._prev1
        self._prev1 = int(sample)
        return peak_irq, self.last_rr_interval, self.last_bpm


@dataclass
class SmartHeartDSPPipeline:
    """Complete 3-stage fixed-point DSP chain matching RTL parameters."""

    fs_hz: int = 1000
    alpha_q1_15: int = 32700
    min_level: int = 500
    blanking_period: int = 200
    dc_blocker: IIRDCBlocker = field(init=False)
    lpf: MovingAverageLPF16 = field(init=False)
    peak_det: SlopePeakDetector = field(init=False)

    def __post_init__(self) -> None:
        self.dc_blocker = IIRDCBlocker(alpha_q1_15=self.alpha_q1_15)
        self.lpf = MovingAverageLPF16(taps=16)
        self.peak_det = SlopePeakDetector(
            fs_hz=self.fs_hz,
            min_level=self.min_level,
            blanking_period=self.blanking_period,
        )

    def reset(self) -> None:
        self.dc_blocker.reset()
        self.lpf.reset()
        self.peak_det.reset()

    def step(self, raw_adc: int) -> dict[str, int | bool]:
        dc_clean = self.dc_blocker.process(raw_adc)
        lpf_out = self.lpf.process(dc_clean)
        peak_irq, rr_interval, bpm = self.peak_det.process(lpf_out)
        return {
            "raw": int(raw_adc),
            "dc_blocked": dc_clean,
            "lpf": lpf_out,
            "peak_irq": peak_irq,
            "rr_interval": rr_interval,
            "bpm": bpm,
        }

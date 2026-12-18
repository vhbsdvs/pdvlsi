"""Centralized Power FSM, 16,000:1 clock divider, and 16-bit x 4 synchronous FIFO model."""

from collections import deque
from dataclasses import dataclass, field


PWR_OFF = 0b00
PWR_IDLE = 0b01
PWR_PROC = 0b10

STATE_NAMES = {
    PWR_OFF: "PWR_OFF",
    PWR_IDLE: "PWR_IDLE",
    PWR_PROC: "PWR_PROC",
}


@dataclass
class ClockDivider:
    """16,000:1 clock divider deriving 1,000 Hz samp_clk from master clock."""

    ratio: int = 16000
    master_freq_hz: int = 16_000_000
    _counter: int = 0
    samp_clk_ticks: int = 0

    @property
    def samp_freq_hz(self) -> int:
        return self.master_freq_hz // self.ratio

    def step_master_cycles(self, cycles: int) -> int:
        """Advance master clock cycles and return generated samp_clk pulses."""
        pulses = 0
        for _ in range(cycles):
            self._counter += 1
            if self._counter >= self.ratio:
                self._counter = 0
                self.samp_clk_ticks += 1
                pulses += 1
        return pulses


@dataclass
class InputFIFO:
    """Synchronous 16-bit wide, 4-entry deep input FIFO (ip_fifo)."""

    width_bits: int = 16
    depth: int = 4
    _buf: deque = field(default_factory=deque)
    overflow: bool = False
    underflow: bool = False

    def clear(self) -> None:
        self._buf.clear()
        self.overflow = False
        self.underflow = False

    def __len__(self) -> int:
        return len(self._buf)

    @property
    def is_full(self) -> bool:
        return len(self._buf) >= self.depth

    @property
    def is_empty(self) -> bool:
        return len(self._buf) == 0

    def push(self, value: int) -> bool:
        """Push one signed 16-bit ADC sample; sets overflow if full."""
        min_v = -(1 << (self.width_bits - 1))
        max_v = (1 << (self.width_bits - 1)) - 1
        if not (min_v <= value <= max_v):
            raise ValueError(f"Sample {value} outside signed {self.width_bits}-bit range")
        if self.is_full:
            self.overflow = True
            return False
        self.overflow = False
        self._buf.append(int(value))
        return True

    def pop(self) -> int | None:
        """Pop oldest sample; sets underflow if empty."""
        if self.is_empty:
            self.underflow = True
            return None
        self.underflow = False
        return self._buf.popleft()


@dataclass
class PowerFSM:
    """3-state Power Control FSM (PWR_OFF, PWR_IDLE, PWR_PROC)."""

    state: int = PWR_OFF
    fifo: InputFIFO = field(default_factory=InputFIFO)
    gated_cycles: int = 0
    active_cycles: int = 0

    @property
    def state_name(self) -> str:
        return STATE_NAMES[self.state]

    @property
    def dsp_clock_enabled(self) -> bool:
        return self.state == PWR_PROC

    def step(self, enable: bool, adc_valid: bool, adc_data: int = 0) -> tuple[int, int | None]:
        """Advance FSM one sample tick; returns (state, sample_for_dsp)."""
        if not enable:
            self.state = PWR_OFF
            self.fifo.clear()
            self.gated_cycles += 1
            return self.state, None

        if adc_valid:
            self.state = PWR_PROC
            self.fifo.push(adc_data)
            self.active_cycles += 1
            return self.state, self.fifo.pop()

        if not self.fifo.is_empty:
            self.state = PWR_PROC
            self.active_cycles += 1
            return self.state, self.fifo.pop()

        self.state = PWR_IDLE
        self.gated_cycles += 1
        return self.state, None

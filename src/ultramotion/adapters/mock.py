"""Simulated device for hardware-free testing.

Uses a *virtual* host clock (no sleeping), so tests are fast and deterministic.
The device clock is related to the host clock by

    device_time = (1 + drift_ppm * 1e-6) * host_time + offset_s + jitter

which lets sync code be tested against a known offset and drift.
"""

from __future__ import annotations

import math
import random

from ultramotion.adapters.base import DeviceAdapter
from ultramotion.core.types import ClockSource, Sample, StreamMetadata


class MockAdapter(DeviceAdapter):
    """Synthetic single-channel stream: a sine wave sampled at ``rate_hz``.

    Args:
        rate_hz: Nominal sampling rate.
        offset_s: Constant offset of the device clock relative to the host clock.
        drift_ppm: Clock drift of the device relative to the host (parts per million).
        jitter_s: Std. dev. of Gaussian timestamp jitter.
        drop_frames: Sequence numbers that are generated but never delivered
            (simulates dropped frames).
        signal_hz: Frequency of the sine payload.
        seed: RNG seed for reproducible jitter.
        device_id: Identifier stored in metadata.
    """

    def __init__(
        self,
        rate_hz: float = 100.0,
        offset_s: float = 0.0,
        drift_ppm: float = 0.0,
        jitter_s: float = 0.0,
        drop_frames: frozenset[int] | set[int] = frozenset(),
        signal_hz: float = 1.0,
        seed: int = 0,
        device_id: str = "mock",
    ) -> None:
        if rate_hz <= 0:
            raise ValueError("rate_hz must be positive")
        self._rate_hz = rate_hz
        self._offset_s = offset_s
        self._drift = drift_ppm * 1e-6
        self._jitter_s = jitter_s
        self._drop = frozenset(drop_frames)
        self._signal_hz = signal_hz
        self._rng = random.Random(seed)
        self._device_id = device_id
        self._connected = False
        self._running = False
        self._next_seq = 0

    @property
    def metadata(self) -> StreamMetadata:
        return StreamMetadata(
            device_id=self._device_id,
            modality="mock",
            nominal_rate_hz=self._rate_hz,
            clock_source=ClockSource.SIMULATED,
            units="1",
            coordinate_frame="n/a",
            device_version="mock",
            software_version="mock",
            extra={
                "offset_s": self._offset_s,
                "drift_ppm": self._drift * 1e6,
                "jitter_s": self._jitter_s,
            },
        )

    def connect(self) -> None:
        self._connected = True

    def start(self) -> None:
        if not self._connected:
            raise RuntimeError("connect() before start()")
        self._running = True

    def stop(self) -> None:
        self._running = False

    def close(self) -> None:
        self._running = False
        self._connected = False

    def read(self, max_samples: int = 1) -> list[Sample]:
        """Generate the next ``max_samples`` samples (dropped frames are skipped)."""
        if not self._running:
            return []
        out: list[Sample] = []
        while len(out) < max_samples:
            seq = self._next_seq
            self._next_seq += 1
            if seq in self._drop:
                continue
            host_t = seq / self._rate_hz  # virtual host clock
            dev_t = (1.0 + self._drift) * host_t + self._offset_s
            if self._jitter_s:
                dev_t += self._rng.gauss(0.0, self._jitter_s)
            out.append(
                Sample(
                    timestamp_s=dev_t,
                    clock_source=ClockSource.SIMULATED,
                    data=math.sin(2.0 * math.pi * self._signal_hz * host_t),
                    host_time_s=host_t,
                    sequence=seq,
                )
            )
        return out

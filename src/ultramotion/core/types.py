"""Device-agnostic data types.

Timestamps are always in seconds (SI). Every sample records WHICH clock its
timestamp belongs to, because the devices do not share a clock.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ClockSource(str, Enum):
    """Clock domain a timestamp belongs to."""

    HOST_MONOTONIC = "host_monotonic"  # time.perf_counter() on the acquisition PC
    QUALISYS = "qualisys"  # QTM frame clock
    XSENS = "xsens"  # Xsens / MVN clock
    ULTRASOUND = "ultrasound"  # ultrasound device clock
    ANALOG_SYNC = "analog_sync"  # derived from the sync channel on the Qualisys analog board
    SIMULATED = "simulated"  # mock sources
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class StreamMetadata:
    """Metadata stored with every recording of one stream."""

    device_id: str
    modality: str  # e.g. "mocap", "imu", "ultrasound"
    nominal_rate_hz: float
    clock_source: ClockSource
    units: str  # SI unit of the payload, e.g. "m", "rad/s", "1" (dimensionless)
    coordinate_frame: str  # e.g. "lab", "sensor", "n/a"; state it explicitly
    device_version: str = "unknown"  # hardware / firmware version
    software_version: str = "unknown"  # SDK / application version
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Sample:
    """One timestamped sample from one device.

    Attributes:
        timestamp_s: Time in seconds, in the clock domain given by ``clock_source``.
        clock_source: Which clock ``timestamp_s`` belongs to.
        host_time_s: Host ``perf_counter`` time at arrival, if known. Useful for
            estimating latency, but includes transport and buffering delay.
        sequence: Device frame counter, if the device provides one. Use it to
            detect dropped frames.
        data: Payload (array, dict, ...). Its schema is defined by the adapter.
    """

    timestamp_s: float
    clock_source: ClockSource
    data: Any
    host_time_s: float | None = None
    sequence: int | None = None

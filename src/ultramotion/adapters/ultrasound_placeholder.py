"""PLACEHOLDER ultrasound adapter. Contains NO knowledge of the real device.

The real device is proprietary and confidential; its API, frame format and
timing are unknown here and must not be guessed. Replace this file with the
real implementation (kept out of any public repository) once the interface is
confirmed with the device developers.

Open questions that decide the implementation (see
``docs/sync-ultrasound-frsync-to-qualisys-analog.md``):
    * How are frames delivered (SDK call, network stream, files)?
    * Is there a device timestamp or frame counter, and in which clock?
    * What does the frame-sync pulse mark relative to image acquisition?
    * Are pulses emitted during freeze/preview, and how does pulse k map to
      stored frame k when frames are dropped?
"""

from __future__ import annotations

from ultramotion.adapters.base import DeviceAdapter
from ultramotion.core.types import ClockSource, Sample, StreamMetadata


class UltrasoundPlaceholderAdapter(DeviceAdapter):
    """Raises ``NotImplementedError`` for everything except metadata."""

    def __init__(self, nominal_rate_hz: float = 30.0) -> None:
        self._rate_hz = nominal_rate_hz

    @property
    def metadata(self) -> StreamMetadata:
        return StreamMetadata(
            device_id="ultrasound-placeholder",
            modality="ultrasound",
            nominal_rate_hz=self._rate_hz,
            clock_source=ClockSource.UNKNOWN,
            units="n/a",
            coordinate_frame="n/a",
        )

    def connect(self) -> None:
        raise NotImplementedError("Ultrasound interface not defined yet; see module docstring.")

    def start(self) -> None:
        raise NotImplementedError

    def stop(self) -> None:
        return None

    def read(self, max_samples: int = 1) -> list[Sample]:
        raise NotImplementedError

    def close(self) -> None:
        return None

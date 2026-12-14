# Ultrasound FR SYNC → Qualisys analog board: compatibility finding

Date: 2026-12-04. Status: recommendation, pending bench validation.

## Question
Can the Qualisys analog board (MCC USB-2533 or USB-1608G) reliably capture the ultrasound FR SYNC pulse (~1 µs per frame, 30 Hz)?

## Finding
Not directly. In QTM, the analog board samples each channel at a fixed, frame-synced rate (usually a multiple of the camera rate, typically 0.5–2 kHz). The USB-2533 is a multiplexed sample-and-hold ADC (1 MS/s aggregate, 1 µs default settling). A 1 µs pulse is seen only if a sample instant lands on it:

P(detect per pulse) ≈ pulse width × per-channel rate
- 1 kHz → 0.1 %; 2 kHz → 0.2 %; 10 kHz → 1 %; 100 kHz (QTM ceiling, see below) → 10 %
- Because 100 Hz / 30 Hz = 10/3, the pulse phase repeats every 3 frames on the analog grid and only drifts slowly with clock drift. Detections arrive in bursts with long gaps, not at random.
- A sample that lands on the pulse may also read a reduced amplitude, because 1 µs equals the default settling time.

The USB-2533 digital inputs and counters can resolve ~25–50 ns pulses, but QTM does not record them.

### Upper limit on analog rate (checked 2026-12-04)
- In External sync (frame sync) mode, the board is clocked by the CSU/camera sync output. QTM docs: sync output multiplier max 1000, output frequency max 100 kHz. With cameras at 100 Hz, the ceiling is 1000× = 100 kHz.
- 10 000× (1 MS/s) and 20 000× (2 MS/s) are not configurable. 2 MS/s also exceeds the USB-2533's 1 MS/s aggregate hardware limit.
- Nyquist (fs > 2·f) does not apply to detecting a short pulse. A pulse is not band-limited. Reliable detection needs sample period < pulse width, with margin: fs ≳ 2–3 MS/s for a 1 µs pulse, on a single channel, with settled amplitude. That is out of reach for this hardware path.

### Device-side constraint (from ultrasound developer, 2026-12-04)
- The FR SYNC pulse width is set in SigmaServer and is currently hardcoded at ~1 µs.
- Extending it beyond ~3 µs causes image artefacts: a visible line in the image. This happens because an edge then falls in the RX phase. At 1 µs, both edges fall in the TX phase.
- **Rule: every edge the device itself produces on FR SYNC must fall in the TX phase.** Lengthening the pulse in software is ruled out.
- Developer's proposal: a flip-flop that is set by FR SYNC and cleared by TX sync. This gives a pulse of one pulse-repetition interval (≥ 80 µs; varies with PRF/depth). It would need about ≥ 25 kHz analog rate (250×), which caps the board at about 40 enabled channels (USB-2533) or about 10 (USB-1608G). This is a fallback only.

## Recommendation
Put an **isolated, high-input-impedance, non-retriggerable pulse stretcher** between FR SYNC and a spare analog channel. This leaves the device's own 1 µs signal unchanged; only the receiving side creates the long pulse.
- Input: Schmitt-trigger input, high impedance, with no 50 Ω termination unless the developer confirms the output is designed for it. Keep the load light so the device's driver sources minimal current.
- Galvanic isolation: required. The device is applied to a subject, and isolation also stops the stretcher's late falling edge (in the RX phase) from coupling back into the device ground.
- One-shot output: 5 V TTL, **5 ms** wide. Constraints: width ≥ 2 analog samples, and width < frame period (33.3 ms at 30 Hz). 5 ms also stays valid up to ~150 Hz frame rates.
- QTM: External sync (frame sync), analog rate 2000 Hz (20× camera rate). Enable channels contiguously. Range ±10 V.
- Software: rising-edge detection at ~2.5 V with hysteresis. Each edge gives the ultrasound frame time in the Qualisys clock domain.
- **Mandatory acceptance test:** image a phantom with the stretcher connected and the Qualisys system running. Compare against images with FR SYNC disconnected, and check for line artefacts.

## Expected sync error
- Edge quantization: 1/fs_a = 0.5 ms at 2 kHz. The error is uniform, so correcting by half a sample leaves ±0.25 ms.
- Isolator and one-shot delays: < 0.1 µs, negligible.
- **Dominant unknown:** what FR SYNC marks relative to image acquisition (frame start, end, or data ready), and the within-frame sweep time (up to ~33 ms for line-by-line B-mode). This must come from the device developers or a physical test.

## Alternatives considered
- **Longer pulse in SigmaServer.** Ruled out: it causes RX-phase artefacts above ~3 µs.
- **Flip-flop FR SYNC→TX sync.** Gives ≥ 80 µs pulses with no artefacts, but needs a high analog rate and a change to the device hardware. Fallback only.
- **CSU Event input.** Pulse-width and timing specs are not published, and a ≥5 ms hold-off applies. Usable as a cross-check only.
- **CSU SYNC input as external timebase** (multiplier 10, divisor 3). This hardware-locks the Qualisys clock to the ultrasound clock. It is rejected for now: the camera clock would depend on a research device whose frame rate may change or stop (freeze). Revisit if the ultrasound frame rate proves stable and drift becomes the limiting error.
- **Separate µs timestamper** (microcontroller input capture or a DAQ counter) for both Qualisys sync out and FR SYNC. Only worth it if < 0.1 ms is needed.

## Open items to verify
- Ultrasound FR SYNC: logic level, polarity, drive or output impedance, isolation, jitter.
- Artefact mechanism: is it on-board switching inside the device, or load current or ground return through the FR SYNC cable? Did the 50 µs test show the line with only the scope attached?
- Ultrasound FR SYNC behaviour: whether pulses occur during freeze or preview, and how pulse k maps to stored frame k (dropped frames).
- Qualisys support: minimum pulse width and threshold for the CSU SYNC and Event inputs, and event timestamp resolution.
- Which analog board is installed (USB-2533: 1 MS/s; USB-1608G: 250 kS/s), and which channels are free.

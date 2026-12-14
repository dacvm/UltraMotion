# UltraMotion

Research software for acquiring and synchronizing Qualisys motion capture, Xsens inertial data and a wearable B-mode ultrasound device, in real time and offline.

Status: early scaffold. Only the adapter interface, a mock source and timestamp validation exist so far.

## Setup (Windows 11, PowerShell)
```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

## Layout
See `CLAUDE.md` for the design principles and the folder layout. Design notes are in `docs/`.

## Confidentiality
The ultrasound device is confidential. Keep device specifications, SDK files and recordings out of this repository. `data/` is git-ignored.

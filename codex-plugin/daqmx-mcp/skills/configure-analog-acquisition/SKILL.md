---
name: configure-analog-acquisition
description: Configure a finite analog-voltage input request using explicit allowed channels, bounded timing, range, terminal mode, and optional trigger.
---

Discover capabilities first. Require an explicit allowed device and full channel names. Require exactly one of sample count or duration, then show rate, effective samples/duration, voltage range, terminal mode, and optional `/Device/PFI#` edge trigger. Ask for qualified review when wiring/range/mode is uncertain. Do not silently substitute settings, request continuous operation, use outputs, or bypass a rejected limit.

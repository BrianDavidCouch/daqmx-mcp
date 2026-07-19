---
name: use-mock-backend
description: Develop and test daqmx-mcp safely with the deterministic mock backend and no NI driver or physical hardware.
---

Confirm `get_server_status` reports `mock`. Use only returned `MockDev1` channels. Explain that waveforms/digital values/self-test are deterministic software behavior and validate workflows, not NI driver, hardware timing, routing, wiring, or electrical behavior. Exercise discovery, bounded acquisition, recording, separately enabled bounded output transactions, rejection paths, and error explanation without presenting results as hardware evidence.

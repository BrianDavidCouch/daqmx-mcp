---
name: discover-hardware
description: Safely discover allowed NI-DAQmx, NI simulated, or mock input devices and physical channels without changing hardware state.
---

State that this is an independent community project. Call `get_server_status`, then `list_devices`. Ask the user to select an explicit returned device before calling details or channel listing. Report whether it is mock/simulated/physical and show only server-returned allowed names. Never invent a name, broaden an allowlist, reset a device, or treat discovery/self-test as proof of electrical safety.

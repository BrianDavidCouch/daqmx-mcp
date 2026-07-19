---
name: safely-drive-outputs
description: Review and execute tightly bounded analog-voltage waveform/static output or digital-line output through daqmx-mcp. Use when a user asks to drive, generate, set, pulse, or test an allowed NI-DAQmx output terminal.
---

# Safely Drive Outputs

Treat every output request as a physical state change that may damage equipment or injure people.

1. Call `get_server_status`. Stop if output is disabled. Never propose bypassing configuration.
2. Call `get_device_details` and `list_physical_channels` for the explicit device. Use only separately allowlisted `analog_output` or `digital_output` channels.
3. Present the exact channel, load purpose, voltage or logic state, waveform shape, amplitude, offset, frequency, rate, finite samples/duration or hold time, and configured safe state for qualified review. Do not infer wiring, load ratings, grounding, or safe levels.
4. Require an unambiguous user decision to drive the reviewed output before setting `confirm_output=true`. Do not treat discovery, troubleshooting, or a request to check availability as authorization.
5. Call only one bounded transaction:
   - `set_analog_outputs` for explicit static voltages and a bounded hold;
   - `generate_analog_output` for finite sine, square, or triangle voltage generation;
   - `set_digital_outputs` for explicit line states and a bounded hold.
6. Verify `safe_state_restored=true`. If the result reports `OUTPUT_SAFE_STATE_FAILED`, treat the terminal state as unknown, tell the user to make the system safe outside the process, and do not retry automatically.

Never request continuous output, regeneration, counter output, relays, reset, calibration changes, arbitrary properties, shell execution, or expanded allowlists. Never claim that a successful call proves the voltage/state reached the load or that the connected system is electrically safe. In mock mode, state explicitly that no physical terminal was driven.

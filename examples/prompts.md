# Example prompts

- Use the mock backend to list allowed devices and channels. Explain which results are simulated.
- Review a proposed 1 kHz, 1,000-sample differential acquisition on an explicitly allowed channel; do not execute until the review is complete.
- Acquire a bounded voltage preview from the selected allowed channel and summarize its statistics without claiming electrical safety.
- Record a finite two-channel acquisition to a new TDMS basename inside the approved directory, then report only the path and summary.
- Explain DAQmx error -200284 and identify trigger/clock checks without changing the request.
- Show server limits and allowlists before suggesting a mock acquisition.
- Review a bounded 5 Hz, 1 V amplitude sine output on an allowed mock AO channel without executing it.
- After explicit approval, generate that finite mock waveform and verify the result reports safe-state restoration.
- Review a bounded digital-line pulse, including the configured safe state, without assuming the load or wiring is safe.

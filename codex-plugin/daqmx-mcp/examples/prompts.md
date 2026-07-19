# Prompts

- Discover allowed input hardware, clearly distinguishing mock, NI simulated, and physical devices.
- Review this proposed finite voltage acquisition for bounds, terminal mode, voltage range, trigger, and allowlists. Do not execute it.
- Record a reviewed acquisition to a new TDMS basename and return only summary metadata.
- Explain this complete DAQmx code/message and suggest checks that do not change hardware state.
- Review a 5 Hz, 1 V amplitude finite sine wave on an allowed mock analog-output channel, but do not drive it yet.
- After I approve the reviewed plan, generate the bounded mock waveform and confirm the safe state was restored.

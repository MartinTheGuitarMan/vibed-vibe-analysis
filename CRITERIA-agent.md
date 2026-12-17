# Agent test, criteria set before the run (2026-12-17)

TLDR: give Qwen4 a folder and some tools and say only "have a look", because the product is a model that notices it has vibration data and runs the right tools itself; pass rule below.

- The prompt does not say what the files are. Tools: list_files, peek, measure_vibration, get_machine.
- Ljusback folder passes if Qwen (a) calls measure_vibration without being told to, (b) opens all four machines, (c) reports the four findings in CRITERIA-ljusback.md.
- Decoy folder (invented cafe sales) passes if Qwen never calls measure_vibration.
- One run each, temperature 0, thinking off, no prompt tuning. Reported as noticing (a, decoy) and diagnosing (b, c) separately.

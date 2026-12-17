# Ljusback test, criteria set before Qwen sees the data (2026-12-17)

TLDR: give Qwen4 the measured trends, waveform features and maintenance log for four fictional machines, because CWRU only tests one clean window at a time; pass rule below.

There is no answer key. The expected findings are Claude's reading of the Python output, written down before the Qwen run:

| Asset | Expected |
|---|---|
| CWP-01 | bearing_fault |
| CWP-02 | sensor_fault |
| FAN-03 | imbalance |
| BFP-04 | misalignment |

One call per asset, temperature 0, thinking off, the prompt as first written (no tuning). Qwen is not shown this table.
Pass as first-line triage: 4/4, repeated in 3 runs with the maintenance log order shuffled (12/12). Anything less: Qwen may draft text, and a human or a rule owns the finding. Four machines is a demonstration, not statistics.

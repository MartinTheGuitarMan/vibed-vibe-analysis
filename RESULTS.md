# Results (2026-12-18)

TLDR: tested whether Qwen4-35B (2-bit, local) can triage vibration data, because the product idea is "drop a folder, the model runs the tools"; it notices and runs the tools well, but it should not own the diagnosis. Scored against criteria committed before each run and against the answer key (kept outside the repo, opened after the runs).

| Test | Pass rule (set first) | Result | Verdict |
|---|---|---|---|
| CWRU, 100 locked windows | Qwen >= rules + 5 pts to diagnose | rules 75, Qwen 75; ball faults 0/25 for both; 0/20 false diagnoses; write-up kept the finding 100/100 | **Rules diagnose, LLM writes up** |
| Ljusback, with log, 3 runs | 12/12 | 8/12: CWP-01 3/3, BFP-04 2/3, CWP-02 0/3 (said bearing fault), FAN-03 0/3 (unknown) | Fail |
| Ljusback, log removed | 4/4 | 1/4: CWP-01 only (CWP-02 imbalance, BFP-04 looseness, FAN-03 unknown) | Fail |
| Agent, unnamed folder | calls the tool unprompted, opens all four, 4 findings; decoy: no tool | all met, 4/4 findings; decoy folder recognised as cafe sales | Pass (n=1) |

Answer key scoring of the agent run: 8.5 of 10 (lost: falling kurtosis not read as late stage; FAN-03 rise blamed on fan speed instead of normalising for it, though the finding was right; "radial" for an axial point). No invented peaks: every number came from a tool call.

## Reading
- BFP-04 needed the maintenance log (misalignment 2/3 with it, 0/1 without). The log nearly named the answer.
- CWP-02 is rule-checkable: readings while speed_rpm = 0. Qwen missed it in the structured arm and caught it in the agent run.
- The agent run beat the structured runs on the same measurements. Cause unknown (it also read the asset file and could write free text); one run, do not lean on it.
- Our tool had a flaw: weekly medians hide FAN-03's weekday/weekend speed swing. Normalise by speed first.

## Limits
Two datasets, one 2-bit model, tiny n. `measure_vibration` was written after seeing the Ljusback data, so the agent test shows noticing and tool use, not that the tools generalise. CWRU leaks between loads. A larger quant was not tried.

## Way forward
Small tool server with deterministic detectors (stopped-machine check, speed-normalised trends, kurtosis stage, bearing-tone SNR); Qwen orchestrates the tools and writes up; a rule or a human owns the finding. Next: add those detectors, then rerun the blind arm.

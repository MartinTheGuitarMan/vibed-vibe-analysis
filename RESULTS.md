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

## Addendum 2026-12-18 evening: agent test, 10 seeds, old tools (v1) against detector tools (v2)

TLDR: ran the agent test 10 times with and without deterministic detectors in the tool output, because one run proved little; with detectors it was 10 of 10, without 5 of 10 by the script, but the v1 score is unreliable and the honest gap is smaller.

| | v1 (no detectors) | v2 (detectors) |
|---|---|---|
| Runs passing (script, as pre-registered) | 5 / 10 | **10 / 10** |
| Tool called unprompted | 10 / 10 | 10 / 10 |
| Decoy: tool called | 0 / 10 | 0 / 10 |

- **v2 passes** the pre-set rule (>= 9 of 10). It also never mis-called the decoy, in either version.
- **v1's 5/10 is inflated by scoring.** v1 often wrote prose, not one label per machine, and the script took stray words ("flat and healthy envelope") or missed capitals. Reading the five failed v1 runs: seeds 3, 6 and 9 were substantively right; seeds 5 and 10 were real misses (both on FAN-03, calling the speed-driven rise normal). A second regex did no better (it flipped a passing run), so I stopped and kept the original scoring (`results/agent2-original-scoring.json`). Honest v1 range: about 6 to 8 of 10.
- So "v2 beats v1 by >= 3 runs" is **not cleanly decided**: the gap is about 2 to 4. The direction is clear, the size is not.
- **v2 is partly relaying the detectors.** Its CWP-02 text is the INSTRUMENTATION flag nearly verbatim. That is the design (a rule owns the finding, the model reports it), but 10/10 measures the detectors plus a reliable messenger, not diagnostic skill. In one v2 run FAN-03 was right for the right label but still blamed "increasing fan speed", so the like-for-like trend was not really used.
- Detectors were written after the key was read: this shows reliability, not generalisation. Still one dataset, one 2-bit model.

Next step that would settle it: a second invented site the detectors have never seen, and a format-forcing final answer (one JSON line per machine) so scoring needs no guessing.

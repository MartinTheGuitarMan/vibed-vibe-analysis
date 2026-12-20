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

## Addendum 2026-12-18 night: second mill, JSON answers, 40 scored runs (criteria: `CRITERIA-mill2.md`)
TLDR: on an unseen mill the detector tools did **not** help and were slightly worse; two of the three pass rules fail, and the earlier "v2 10/10 vs v1 5/10" is explained by scoring, not by the detectors.

All four-machine-correct counts, 10 seeds, temperature 0.5, JSON last line scored by script. No server errors, no truncation, tools called 40/40.

| Mill | v1 (no flags) | v2 (detector flags) |
|---|---|---|
| Mill 1 (Ljusbäck) | 9/10 | 9/10 |
| Mill 2 (Granvik), unseen | 9/10 | **5/10** |

- Rule 1 (v2 on mill 2 ≥7/10): **FAIL**, 5/10.
- Rule 2 (v2 on mill 1 ≥9/10): pass, 9/10 (v1 also 9/10).
- Rule 3 (v2 beats v1 by ≥3): **FAIL**. v1 is equal or better on both mills.
- Per machine, mill 2 v2: DEB-01 10/10, PMP-03 10/10 (no false alarm on the healthy pump), FAN-04 10/10 (dead sensor found every time), CNV-02 looseness 5/10; the other 5 said `misalignment`. Mill 2 v1: CNV-02 looseness 9/10, one `misalignment`.
- Mill 1, both versions: one run called FAN-03 `healthy` instead of imbalance, otherwise perfect.
- Reading (inference, one answer read): in the wrong v2 runs the model quotes the 1x/2x/3x harmonics and calls it misalignment while noting the 0.5x component. The detector flags, which say nothing about looseness, seem to pull it toward the flag-friendly story. Not tested further.
- Consequence: the earlier 10/10 vs 5/10 came from prose scoring problems and mill-1 tailoring. With a JSON answer, plain tools were as good as detector tools. What the detectors give is mostly relayed flags; the model already found the dead sensor and the healthy pump unaided.
- Against ChatGPT free (one plain run, 3/4, missed looseness): Qwen v1 got looseness 9/10 on mill 2. Different setups, one run against ten; not a ranking.
- Still true: invented data, one 2-bit quant, no human baseline (not run, on hold by choice).

### Post-hoc reading (not pre-registered, added 2026-12-19 after a reader's remark)
TLDR: by how a maintenance planner would grade it, the model never said "all fine" about a mill 2 machine that was faulty, so the misses are rarer than the strict score suggests; the strict score above stands.

Three tiers, counted from the saved answers, per faulty machine call (a fault named at the right machine counts as "flagged"):
- Exact label right.
- Flagged with a wrong fault label (a mechanic still goes to the machine; misalignment vs looseness is the example).
- Missed: the machine called `healthy`.

| Mill | Faulty-machine calls | Exact | Flagged, wrong label | **Missed (healthy)** | Healthy pump called faulty |
|---|---|---|---|---|---|
| Mill 1 (v1+v2) | 80 | 78 | 0 | 2 (FAN-03, once in v1, once in v2) | n/a (no healthy machine) |
| Mill 2 (v1+v2) | 60 | 54 | 6 (CNV-02 as misalignment) | **0** | 0 of 20 |

- Wrong labels are not equal. Only 2 of the 6 wrong CNV-02 answers named loosening, mounting or the feet in the text (keyword check, crude); the rest pointed at the coupling or the 0.5x line. Whether that finds the fault depends on the mechanic.
- Strict scoring on mill 2 v2 (5/10) and the tiered view (0 missed faults) answer different questions. A better test would pre-register the tiers and score whether the stated action names the right part.

## Addendum 2026-12-20: Q4 rerun, same 40-run test with a 4-bit quant (criteria: `CRITERIA-q4.md`, set before the run)
TLDR: the 4-bit quant (`UD-IQ4_XS`) fixed mill 2 with detector flags (5/10 to 8/10) and got mill 2 plain tools to 10/10, but did worse on mill 1 (7/10 and 6/10, down from 9/10), so the pre-set "holds the level" rule fails; a bigger quant is not simply better.

Only the model file changed (`UD-IQ2_M` to `UD-IQ4_XS`, same Qwen4-35B-A3B). Prompts, tools, detectors, seeds 1-10, temperature 0.5 and JSON scoring are unchanged. Full GPU offload worked on the first try (no `--cpu-moe` fallback). 40 of 40 runs finished, 0 truncated, tools called 40/40; about 64 minutes in all. Server restarts were not counted.

| Mill | v1 (no flags), Q2 then Q4 | v2 (detector flags), Q2 then Q4 |
|---|---|---|
| Mill 1 (Ljusbäck) | 9/10, **7/10** | 9/10, **6/10** |
| Mill 2 (Granvik), unseen | 9/10, **10/10** | 5/10, **8/10** |

- Rule 1 (v1 at least 9/10 on both mills): **FAIL**, mill 1 got 7/10 (mill 2 got 10/10).
- Rule 2 (v2 on mill 2 at least 7/10): pass, 8/10.
- Rule 3 (one Q4 arm beats its Q2 arm by 3 or more): pass, mill 2 v2 went from 5 to 8.
- Rule 5 says 1 or 2 runs out of 10 are noise. The mill 1 v1 drop is 2 runs, so the rule 1 failure is borderline; the mill 1 v2 drop is 3 runs.
- Mill 1 misses are all the same kind: a faulty machine called `healthy`. FAN-03 (imbalance) 3 times in v1 and 4 times in v2; BFP-04 (misalignment) twice in v2. CWP-01 and CWP-02 were right in all 20 runs.
- Mill 2 misses: CNV-02 (looseness) called `misalignment` twice in v2 (5 of 10 on Q2). No faulty machine called `healthy`; the healthy pump PMP-03 and the dead-sensor fan FAN-04 were right in all 20 runs; DEB-01 right in all 20.
- No explanation is claimed for the mill 1 drop (one quant pair, 10 seeds, answers not read for cause). It could be the quant, sampling at temperature 0.5, or chance.
- Still true: invented data, no human baseline (on hold by choice), one model family. The model is now tested at two quants (2-bit and 4-bit), not more.
- Raw per-run results: `results/agent3-q4.json` (40 runs) and `results/agent3-q4-plumbing.json` (4-run gate before the full run).

## Addendum 2026-12-20: MaFaulDa, public data neither quant nor the prompt was tuned on (criteria: `CRITERIA-mafaulda.md`, approved before the test windows were read)
TLDR: on real public vibration data (MaFaulDa, 99 test windows), none of the three models beat ten lines of rules by the pre-set 5 points, so the rule is "rules diagnose, LLM writes up" for all three; the models almost always repeat the rules' finding when asked to write it up, but as diagnosers they are about as good as the rules (52, 49 and 56 right against 54), and the gaps between them are under 10 points, so no model or quant is claimed better.

Four classes (`normal`, `imbalance`, `misalignment`, `bearing_fault`), features measured by Python and the only thing the model sees. Prompt v3 frozen on dev windows before the first test run. Arms: Qwen4-35B at 2-bit (Q2) and 4-bit (Q4), and Meta's Muse Glimmer 1.5 30B (INT4, added at your approval with no tuning of its own). All three: local, temperature 0, JSON answers, 0 invalid replies.

| Arm | Right of 99 | Rules (same windows) | False diagnoses on 20 no-signal controls | Write-up keeps the rules' finding | Verdict by the pre-set rule |
|---|---|---|---|---|---|
| Qwen Q2 | 52 (53 %) | 54 (55 %) | 2 | 99 / 99 | Rules diagnose, LLM writes up |
| Qwen Q4 | 49 (49 %) | 54 | 0 | 99 / 99 | Rules diagnose, LLM writes up |
| Muse Glimmer 1.5 | 56 (57 %) | 54 | 5 | 98 / 99 | Rules diagnose, LLM writes up |

- **Nobody reached "LLM diagnoses"** (needed rules plus 5 points and at most 2 false diagnoses). Muse was closest on accuracy (+2 over rules) and worst on controls (5 of 20).
- **Between arms:** Q4 minus Q2 is -3 points, Muse minus Q2 +4, Muse minus Q4 +7. All under the pre-set 10 points, so none is claimed as a difference (n = 99, one dataset).
- **Where they fail:** misalignment is the weak class for everyone (right 2 of 25 for Q2, 3 for Q4, 5 for Muse); they call it `normal` (11, 10, 13 times) or `bearing_fault` (10, 12, 7). Imbalance is best (Q2 16 of 25, Q4 12, Muse 18). `normal` is right 12 of 24 for Q2, 14 for Q4 and Muse. Full confusion tables: `python score_mafaulda.py q2 q4 muse`.
- **Controls:** all three said `normal` for the 10 white-noise windows. The 10 phase-randomised ones, which keep the spectrum of a healthy machine, gave Q2 two false faults (misalignment and imbalance), Q4 none, Muse five (all `misalignment`). That is the same "the amplitudes look like faults" error as the misalignment misses.
- **Write-up arm:** asked to restate the rules' finding, Q2 and Q4 kept it every time and Muse 98 of 99 times. The models are fine at writing up what a rule found.
- **Speed (from the night log; not a pre-set measure):** per test window about 8.5 s for Q2, 13 s for Q4 and 74 s for Muse (Muse has no thinking-off switch: `reasoning_effort: low`, 1500-token limit, against Qwen's 400). The whole run took about 4.5 hours in the night window.
- **Server flags:** `-c 4096 -np 1 --jinja`, full GPU offload first. The Q4 server log shows CPU expert overrides (`--cpu-moe`) in some start-ups; the logs hold several sessions (dev, smoke and test), so which flags the test run itself used is not recorded for Q4. Q2 and Muse logs show none.
- **Prompt choice (dev only):** of three prompt versions, v3 (healthy ranges plus "always pick the most likely class") scored best on the 115 dev windows: 62 (Q2) and 66 (Q4), against 43 and 49 for v1 and 56 and 27 for v2, and 75 for the rules. It was frozen before the first test run. Muse saw the prompt chosen on Qwen's dev readings.
- **Known leak, stated in the criteria:** `normal` and the bearing faults have one condition each, so the same machine and damage sit in both dev and test (split only by rotation speed). That helps the rules and the models on those classes, not on imbalance and misalignment, where severities are split.
- **Limits:** one dataset from one machine simulator, 99 windows, one run per arm, features chosen by me (this tests reading features, not raw signals), no human baseline, Muse compared with Qwen on a prompt written for Qwen. Not a benchmark; nothing here says anything about Muse's coding or agent ability.
- Raw per-window results: `results/mafaulda-{q2,q4,muse}-{test,controls,writeup}.json`. The tracked files hold derived feature numbers and model answers, no raw MaFaulDa signal.

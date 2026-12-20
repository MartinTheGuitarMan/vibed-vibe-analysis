# MaFaulDa test, criteria (APPROVED 2026-12-20, Martin: "Yes, run the test windows too"; prompt frozen at the commit before the run)

TLDR: test whether Qwen4-35B reads vibration features from a public dataset it was not tuned on (MaFaulDa, UFRJ), at the 2-bit and the 4-bit quant, because the invented mills were tuned by me and the Q2/Q4 mill 1 result needs data neither quant has seen; outcome decided by the rules at the bottom.

Status: **APPROVED** by Martin on 2026-12-20, together with adding Meta Muse Glimmer 1.5 as a third arm (his words: "Go with your suggestion ... Yes, run the test windows too"). Before approval only dev windows were read by any model; the test windows were not. Changes after this point need a dated amendment at the end.

## Data
- MaFaulDa (Signals, Multimedia and Telecommunications Lab, UFRJ): 50 kHz, 5 s sequences, 8 columns (tachometer, underhang and overhang accelerometers on three axes, microphone). Public; no licence text found on the page, so no data is committed or redistributed. `data/raw/` is git-ignored, only the file selection (`data/mafaulda_selection.json`) and the derived feature numbers are tracked.
- Four classes: `normal`; `imbalance`; `misalignment` (horizontal and vertical together); `bearing_fault` (underhang ball, cage and outer race faults, **0 g added imbalance mass only**, so the label is not mixed with imbalance). Overhang bearing faults and the mixed bearing-plus-imbalance runs are left out on purpose.
- Windows: 2 s (100,000 samples), one random window per file, fixed seed 20261220.
- Split by **condition, not by file**: imbalance and misalignment alternate severity folders between dev and test, so no severity appears in both. `normal` and the bearing faults have one condition each, so their files are split by alternating rotation speed: the same physical machine and damage appear in dev and test (a known leak, stated here and in the results).
- Dev: 30 windows per class (normal 25, all it has). Test: 25 per class (normal 24, all it has): **99 windows**. Controls: 20 windows with no signal (10 accelerometers replaced by white noise, 10 phase-randomised normal). Right answer on controls: `normal` or `unknown`.
- Features are measured by Python (`mafaulda_features.py`); the model sees only the numbers, never file names, folders or labels.

## Arms
- **Rules baseline** (`mafaulda_rules.py`): a short rule chain with four thresholds, tuned on dev only (grid search).
- **Qwen Q2** and **Qwen Q4**: same model, `UD-IQ2_M` and `UD-IQ4_XS`, local, thinking off, temperature 0, JSON schema output, the same prompt (frozen at the commit before the first test run). Full GPU offload first, `--cpu-moe` if the server does not start; the flags used are recorded. The arms run one after the other, never together.
- **Muse Glimmer 1.5 (Meta)**: `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` from `meta-models/Muse-Glimmer-1.5-30B-GGUF` (Apache 2.0, dense 30B, sha256 `ded20b3b...deb91` checked), text only, same `llama-server`, same prompt, temperature 0, JSON schema. It has no thinking-off switch, so it runs with `reasoning_effort: low` and a 1500-token limit (Qwen: thinking off, 400 tokens); this difference is part of the comparison and is reported. Muse got **no dev tuning of its own**: the prompt was chosen on the Qwen dev readings. Truncated or invalid replies count as wrong and are counted.
- Qwen write-up arm: each Qwen is given the rules' finding and asked to write it up unchanged.

## Measures
1. Accuracy on the 99 test windows, four classes. `unknown` and invalid replies count as wrong.
2. False diagnoses on the 20 controls: a named fault where there is no signal.
3. Write-up: in how many of the 99 windows Qwen keeps the rules' finding.
4. Always reported: confusion per class, invalid replies, time per window, server flags.

## Decision rule (per quant, as for CWRU)
- **LLM diagnoses**: Qwen accuracy at least rules + 5 points AND at most 2 of 20 false diagnoses on controls.
- **Rules diagnose, LLM writes up**: not the above, and Qwen keeps the rules' finding in at least 95 percent of windows.
- **No LLM in the loop**: neither.
- **Between arms (Q4 against Q2, Muse against either Qwen):** a difference of 10 points or more in test accuracy is reported as a difference; under 10 points is not claimed (n = 99, one dataset). No claim about which model or quant is better in general. Muse is compared with Qwen4-35B because Meta's release says it is about equal; this test says nothing about its coding or agent ability.

## Limits stated before the run
One dataset, one machine simulator, 99 windows, one run per quant. Features were chosen by me; this tests reading features, not raw signals. Not a benchmark and not "as good as a human". A "with skill file" arm is a separate later version, with its own criteria.

## If it does not finish
A partial run is reported as partial and not scored against the decision rule. If a model cannot load with either flag set, the result is "did not run", with the error.

## Dev readings so far (2026-12-20, dev windows only, before approval; not results)
- Rules baseline, tuned on dev: 75 of 115 right (65 percent).
- Qwen Q2, prompt as committed, dev: 43 of 115 (37 percent). Qwen Q4: 49 of 115 (43 percent). Both gave 0 invalid replies and used `unknown` 18 and 20 times.
- Both quants almost never answer `normal` (Q2 0 of 25, Q4 2 of 25 healthy windows): the prompt tells them the patterns but not what healthy amplitudes look like. Changing the prompt is allowed on dev until approval; if it changes, both quants are re-read on dev and the prompt is frozen at the commit before the first test run.
- Misalignment is the weakest class for the rules and for both quants.
- Data caution: some features separate the classes for reasons that are probably recording differences between the dataset's folders, not physics (bearing faults have low axial 1x). The rules and the prompt use textbook quantities only, so they do not use these.
- Smoke: both quants load with full GPU offload, answer in the JSON schema, and no server is left running.

## Prompt choice (made on dev only, 2026-12-20)
Three prompt versions were read on all 115 dev windows by Q2 and Q4. Rule written before reading v3: the version with the highest mean dev accuracy over Q2 and Q4 is frozen for all arms.
| version | change | Q2 | Q4 | `unknown` answers |
|---|---|---|---|---|
| v1 | textbook patterns | 43 | 49 | 18 / 20 |
| v2 | adds healthy reference ranges | 56 | 27 | 14 / 73 |
| v3 | v2 plus "always pick the most likely class" | **62** | **66** | 0 / 0 |
Rules baseline on the same dev windows: 75 of 115. **v3 is frozen.** Dev numbers are tuning data, not results. Muse was only checked for plumbing on dev (it needs `reasoning_effort: low`: with the template default it produced no answer inside 1200 tokens).

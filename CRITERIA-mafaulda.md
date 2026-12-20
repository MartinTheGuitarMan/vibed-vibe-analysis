# MaFaulDa test, criteria (DRAFT 2026-12-20, not approved, nothing run on the test set)

TLDR: test whether Qwen4-35B reads vibration features from a public dataset it was not tuned on (MaFaulDa, UFRJ), at the 2-bit and the 4-bit quant, because the invented mills were tuned by me and the Q2/Q4 mill 1 result needs data neither quant has seen; outcome decided by the rules at the bottom.

Status: **DRAFT.** Martin approves before the first test run. Allowed before approval: building the features, tuning rules and prompt on dev windows, and an 8-window plumbing smoke on dev. The test windows are not read by any model before approval.

## Data
- MaFaulDa (Signals, Multimedia and Telecommunications Lab, UFRJ): 50 kHz, 5 s sequences, 8 columns (tachometer, underhang and overhang accelerometers on three axes, microphone). Public; no licence text found on the page, so no data is committed or redistributed. `data/raw/` is git-ignored, only the file selection (`data/mafaulda_selection.json`) and the derived feature numbers are tracked.
- Four classes: `normal`; `imbalance`; `misalignment` (horizontal and vertical together); `bearing_fault` (underhang ball, cage and outer race faults, **0 g added imbalance mass only**, so the label is not mixed with imbalance). Overhang bearing faults and the mixed bearing-plus-imbalance runs are left out on purpose.
- Windows: 2 s (100,000 samples), one random window per file, fixed seed 20261220.
- Split by **condition, not by file**: imbalance and misalignment alternate severity folders between dev and test, so no severity appears in both. `normal` and the bearing faults have one condition each, so their files are split by alternating rotation speed: the same physical machine and damage appear in dev and test (a known leak, stated here and in the results).
- Dev: 30 windows per class (normal 25, all it has). Test: 25 per class (normal 24, all it has): **99 windows**. Controls: 20 windows with no signal (10 accelerometers replaced by white noise, 10 phase-randomised normal). Right answer on controls: `normal` or `unknown`.
- Features are measured by Python (`mafaulda_features.py`); the model sees only the numbers, never file names, folders or labels.

## Arms
- **Rules baseline** (`mafaulda_rules.py`): a short rule chain with four thresholds, tuned on dev only (grid search).
- **Qwen Q2** and **Qwen Q4**: same model, `UD-IQ2_M` and `UD-IQ4_XS`, local, thinking off, temperature 0, JSON schema output, the same prompt (frozen at the commit before the first test run). Full GPU offload first, `--cpu-moe` if the server does not start; the flags used are recorded. Q2 and Q4 run one after the other, never together.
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
- **Q4 against Q2:** a difference of 10 points or more in test accuracy is reported as a difference; under 10 points is not claimed (n = 99, one dataset). No claim about which quant is better in general.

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

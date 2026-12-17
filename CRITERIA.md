# Criteria, set before any run (2026-12-17)

TLDR: compare if-statements with Qwen4 on the same bearing features, because we want to know where an LLM belongs in vibration triage; outcome decided by the rule at the bottom.

## Setup
- Data: CWRU, drive end, 12 kHz (normal files are 48 kHz, decimated to 12 kHz), faults 0.007" and 0.021", outer race at 6 o'clock.
- Dev: motor loads 0 and 1 hp. Rule thresholds and the prompt may be tuned here only.
- Test: motor loads 2 and 3 hp, 100 windows of 2 s, 25 per class (normal, inner, outer, ball), fixed seed. Run once.
- Controls: 20 windows with no bearing in them (10 white noise, 10 phase-randomised normal). Right answer: normal or unknown.
- Both arms get the same feature values. Qwen never sees file names or labels.
- Qwen4-35B-A3B IQ2_M, local, thinking off, temperature 0, JSON schema output.

## Measures
1. Accuracy on the 100 test windows, 4 classes. "unknown" counts as wrong.
2. False diagnoses on the 20 controls: a named fault where there is no bearing.

## Decision rule
- **LLM diagnoses**: Qwen accuracy >= rules + 5 points AND false diagnoses <= 2/20.
- **Rules diagnose, LLM writes up**: not the above, and Qwen, given the rules' finding, keeps that finding in >= 95/100 test windows.
- **No LLM in the loop**: neither.

One dataset, one model, one quant, 100 windows: this decides the next step for this project, nothing more general. CWRU is known to be easy and to leak between loads (same physical bearings in dev and test).

The washing machine is a demo and is not part of the proof.

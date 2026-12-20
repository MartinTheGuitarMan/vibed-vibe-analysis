# vibed-vibe-analysis

A just-for-fun experiment: can a small local language model triage machine vibration data, and what does it need to do it well?

**Everything here is invented or public.** The two "mills" are fictional, generated data. The bearing data is the public CWRU set. It is a personal project, not a benchmark and not a product.

## What was tested
Pass criteria were committed **before** each run (`CRITERIA*.md`), and failures are reported.

| Test | Question | Result |
|---|---|---|
| CWRU bearing windows | Does Qwen4-35B (2-bit, local) beat ten lines of if-statements at naming the fault? | No: tie at 75/100 (both missed every ball fault) |
| Mill 1 ("Ljusbäck"), model reads digests | Does it find four hidden faults, including a misalignment caused by maintenance and a sensor fault? | 8/12 with the maintenance log, 1/4 without it |
| Agent test, unnamed folder with tools | Does it notice it has vibration data and run the right tools itself? | Yes; 10/10 with deterministic detectors in the tool output, 5/10 without by script (about 6-8 by reading; see `RESULTS.md`) |
| Mill 2 ("Granvik"), unseen | Do the detectors generalise to faults they were not written for? | v1 9/10, v2 5/10 all-four-right (pre-set rule was 7/10: fail). Detector flags did not help; see `RESULTS.md` |
| Q4 rerun, same 40 runs with a 4-bit quant | Is the 2-bit quant the limit? | Mixed: mill 2 v2 5/10 to 8/10 and v1 10/10, but mill 1 fell to 7/10 (v1) and 6/10 (v2) from 9/10; the pre-set "holds the level" rule fails. See `RESULTS.md` |
| MaFaulDa, real public data, 99 test windows | On data nobody tuned on, do the models beat the rules? Qwen 2-bit, Qwen 4-bit and Meta Muse Glimmer 1.5 | No: 52, 49 and 56 right against 54 for the rules (pre-set bar: rules +5); all three just restate the rules' finding when asked to write it up. Gaps between models are under 10 points, so none is claimed better. Misalignment is the weak class for all. See `RESULTS.md` |
| ChatGPT Free cross-check | An outside model with a code tool, raw files, no detectors | 3 of 4 (model shown only as "6"; one run) |

The headline: the model is good at **noticing, running tools and writing up**; a rule layer should **own the finding**. Details, limits and every caveat are in [`RESULTS.md`](RESULTS.md). No human analysts were tested, so nothing here says "as good as a human".

## Honest limits
- Invented data, small samples, one model family at two quants (2-bit for most tests, 4-bit for the Q4 rerun), one outside-model run and, on MaFaulDa only, a second model (Muse Glimmer 1.5).
- The detectors were written after the answer key for mill 1 was read, so that test shows reliability, not generalisation. Mill 2 was built to test that.
- Early on, a parser misscored prose answers; the original scoring is kept next to my reading.
- The CWRU prompt originally named the bearing's make. The make was removed before publishing (git history rewritten to match; file contents otherwise identical), so that prompt text differs by a few words from what the model saw.

## Run it
```
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python fetch_cwru.py && .venv/bin/python features.py && .venv/bin/python rules.py tune
.venv/bin/python synth_mill2.py          # regenerates mill 2 (seeded)
.venv/bin/python ljus_measure.py data/mill2
```
The model runs need `llama-server` (llama.cpp) and a Qwen4-35B-A3B GGUF at the path in `qwen.py`; `agent3.py` is the final agent test.

## Layout
`CRITERIA*.md` pass rules, written first · `RESULTS.md` results · `features.py`, `rules.py`, `detectors.py`, `ljus_measure.py` the deterministic measuring · `qwen*.py`, `agent*.py` model runs · `synth_mill2.py` the invented mill · `data/` the invented mills · `results/` raw outputs.

MIT licence.

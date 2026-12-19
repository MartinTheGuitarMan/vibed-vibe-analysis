# Q4 rerun, criteria set before the run (2026-12-19)

TLDR: rerun the same 40-run agent test with a 4-bit quant of the same model, because the only open question from the night run was whether the 2-bit quant is the limit (looseness vs misalignment, detector flags hurting on mill 2); rules below.

## What changes and what does not
- Only the model file changes: `UD-IQ4_XS` instead of `UD-IQ2_M` (same Qwen4-35B-A3B, same publisher). Server memory flags may differ (see below); they do not affect sampling.
- Unchanged: `agent3.py` prompts, tools v1/v2, detectors, seeds 1-10, temperature 0.5, 3000-token limit, JSON last-line scoring, interleaving, both mills. No prompt, tool or detector change after the run starts.
- Harness edit before the run: `agent3.py` reads the model path, an output tag and extra server flags from environment variables. With none set it behaves as before.
- MoE note (Martin, 2026-12-19): a 20 GB MoE can run on 24 GB because only the active experts are touched. Server starts with full GPU offload; if it dies, the same step is retried with `--cpu-moe` (experts in CPU memory). Whichever flags worked are recorded.

## Pass rules (Q2 results for reference: v1 9/10 and 9/10, v2 9/10 and 5/10)
1. **Holds the level:** Q4 with plain tools (v1) gets all four right in at least 9 of 10 runs on both mills.
2. **Fixes the unseen mill:** Q4 with detector flags (v2) on mill 2 gets all four right in at least 7 of 10 runs (the rule Q2 failed).
3. **Quant is a lever:** at least one Q4 arm beats its Q2 arm by 3 or more runs. Only mill 2 v2 can (the other Q2 arms are at 9/10).
4. Always reported: per-machine counts, faulty machines called healthy, false alarms on the healthy pump, wrong labels, truncated answers, server restarts, flags used, time per run.
5. Differences of 1 or 2 runs out of 10 are noise.

## If it does not finish
- Hard stop at 07:00 (the night window ends). Partial runs are saved and reported as partial; rules are scored only if all 10 seeds complete.
- If the model cannot load or the plumbing gate fails, the result is "did not run on this Mac", with the error. No extrapolation, no substitute quant.

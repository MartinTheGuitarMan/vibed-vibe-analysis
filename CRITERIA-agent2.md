# Agent test v2, criteria set before the run (2026-12-18)

TLDR: add detectors to the tool output and run the agent test 10 times with old and new tools, because the first agent run was one lucky-or-not sample; pass rule below.

- Detectors (detectors.py), flagged in `get_machine` output: stopped-machine readings, like-for-like speed trend, kurtosis-stage, step change next to a work order, bearing tone. Written AFTER the answer key was read, so this test measures reliability with better tools, not generalisation.
- 10 runs per tool version (v1 = agent.py tools, v2 = with detectors), same prompt, temperature 0.5, seeds 1-10, one llama-server, interleaved v1/v2. Each run: the Ljusback folder and the decoy.
- A run passes when the final answer names the four findings of CRITERIA-ljusback.md (parsed by script, first label after each asset name) AND measure_vibration was called without being told AND the decoy run never calls it.
- v2 passes if >= 9 of 10 runs pass. Report v1 beside it. If v2 beats v1 by < 3 runs, the detectors did not matter.
- No prompt or detector changes after the first run starts.

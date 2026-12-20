"""Checks without any model or dataset: python test_mafaulda.py"""
import json, numpy as np, tempfile, os
import mafaulda_features as F, mafaulda_rules as R, score_mafaulda as S

def synth(f0=25.0, amp=None, seed=0):
    rng = np.random.default_rng(seed); t = np.arange(F.N) / F.FS; w = rng.normal(0, 0.02, (F.N, 8)).astype(np.float32)
    w[:, 0] = (np.sin(2 * np.pi * f0 * t) > 0.9).astype(np.float32)            # tachometer pulses once per turn
    for c, a in (amp or {}).items(): w[:, F.CH[c]] += a * np.sin(2 * np.pi * f0 * t)
    return w

w = synth(25.0, {"u_rad": 0.5})
assert abs(F.shaft_hz(w[:, 0]) - 25.0) < 0.5, "tachometer speed"
f = F.features(w, 25.0); assert abs(f["u_rad_1x_g"] - 0.5) < 0.05 and f["u_ax_1x_g"] < 0.05, "1x amplitude and axis"
T = {"bearing": 50.0, "axial_ratio": 0.8, "axial_g": 0.2, "perp_1x_per_hz2": 0.0004, "order": ["bearing_fault", "misalignment", "imbalance"]}
assert R.diagnose(F.features(synth(25.0, {"u_rad": 0.5, "o_rad": 0.5}), 25.0), T) == "imbalance"
assert R.diagnose(F.features(synth(25.0, {"u_ax": 0.5, "o_ax": 0.5, "u_rad": 0.1, "o_rad": 0.1}), 25.0), T) == "misalignment"
assert R.diagnose(F.features(synth(25.0), 25.0), T) == "normal"
# the scorer must not give credit for bad output: unknown, invalid and a missing finding are all wrong
rows = [{"label": "normal", "qwen": {"finding": x}, "rules": "normal"} for x in ("normal", "unknown", "invalid", "bearing_fault")]
assert S.accuracy(rows, "qwen") == (1, 4) and S.accuracy(rows, "rules") == (4, 4)
d = tempfile.mkdtemp(); os.makedirs(d + "/results"); os.chdir(d)
mk = lambda name, fnd, label="imbalance": json.dump([{"label": label, "qwen": {"finding": fnd}, "rules": "imbalance"}] * 20, open(f"results/{name}.json", "w"))
mk("mafaulda-qx-test", "imbalance"); mk("mafaulda-qx-controls", "bearing_fault", "white-noise"); mk("mafaulda-qx-writeup", "imbalance")
assert S.score("qx")["control_false_diagnoses"] == (20, 20), "planted false diagnoses on controls are counted"
mk("mafaulda-qy-test", "unknown"); mk("mafaulda-qy-controls", "normal", "white-noise"); mk("mafaulda-qy-writeup", "unknown")
assert S.score("qy")["qwen"] == (0, 20) and S.score("qy")["verdict"] == "No LLM in the loop", "planted all-unknown output scores zero"
print("ok")

"""The short rules baseline for MaFaulDa. `python mafaulda_rules.py tune` picks the three thresholds on dev windows only."""
import itertools, json, sys
import numpy as np

def scores(f):
    """Textbook quantities. Imbalance acts perpendicular to the shaft (radial and tangential), misalignment mostly axially at 1x and 2x."""
    bearing = max(np.mean([f[f"{k}_h{h}_snr"] for h in (1, 2, 3)]) for k in ("BPFO", "BPFI", "BSF", "FTF"))
    perp = np.hypot(f["u_rad_1x_g"], f["u_tan_1x_g"]) + np.hypot(f["o_rad_1x_g"], f["o_tan_1x_g"])
    axial = sum(f[f"{a}_{k}x_g"] for a in ("u_ax", "o_ax") for k in (1, 2))
    return {"bearing": bearing, "axial_ratio": axial / max(perp, 1e-9), "axial_g": axial, "perp_1x_per_hz2": perp / f["shaft_hz"] ** 2}

CHECKS = {
    "bearing_fault": lambda s, T: s["bearing"] >= T["bearing"],
    "misalignment": lambda s, T: s["axial_ratio"] >= T["axial_ratio"] and s["axial_g"] >= T["axial_g"],
    "imbalance": lambda s, T: s["perp_1x_per_hz2"] >= T["perp_1x_per_hz2"]}

def decide(s, T):
    for name in T["order"]:                 # the order of the three checks is tuned on dev too
        if CHECKS[name](s, T): return name
    return "normal"

def diagnose(f, T=None):
    return decide(scores(f), T or json.load(open("mafaulda_threshold.json"))["T"])

def grid(values, n=12):
    v = np.unique(np.round(values, 6)); mid = (v[:-1] + v[1:]) / 2
    return list(mid[np.linspace(0, len(mid) - 1, min(n, len(mid))).astype(int)])

if __name__ == "__main__":
    dev = json.load(open("data/mafaulda_windows.json"))["dev"]; S = [scores(w["features"]) for w in dev]; y = [w["label"] for w in dev]
    G = {k: grid([s[k] for s in S]) for k in S[0]}; best = (-1, None)
    for order, t in itertools.product(itertools.permutations(CHECKS), itertools.product(*G.values())):
        T = {**dict(zip(G, t)), "order": order}; acc = sum(decide(s, T) == w["label"] for s, w in zip(S, dev)) / len(dev)
        if acc > best[0]: best = (acc, T)
    json.dump({"T": {k: (list(v) if k == "order" else float(v)) for k, v in best[1].items()}, "dev_accuracy": best[0]}, open("mafaulda_threshold.json", "w"), indent=1); print(best)

"""The 10-line baseline. `python rules.py tune` picks the threshold on dev only."""
import json, sys
T = json.load(open("threshold.json"))["T"] if "tune" not in sys.argv else None

def diagnose(f, t=None):
    t = T if t is None else t
    score = {c: sum(f[f"{k}_h{h}_snr"] for h in (1, 2, 3)) / 3
             for c, k in {"outer": "BPFO", "inner": "BPFI", "ball": "2xBSF"}.items()}
    best = max(score, key=score.get)
    return best if score[best] >= t else "normal"

if __name__ == "__main__":
    dev = json.load(open("data/windows.json"))["dev"]
    acc, t = max((sum(diagnose(w["features"], t / 4) == w["label"] for w in dev) / len(dev), t / 4) for t in range(4, 200))
    json.dump({"T": t, "dev_accuracy": acc}, open("threshold.json", "w"))
    print(t, acc)

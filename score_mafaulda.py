"""Score the MaFaulDa run against CRITERIA-mafaulda.md. Counts only; the decision text comes from the rules in the criteria file.
usage: python score_mafaulda.py [q2 q4]"""
import collections, json, sys
from pathlib import Path
CLASSES = ["normal", "imbalance", "misalignment", "bearing_fault"]

def load(name):
    p = Path(f"results/{name}.json"); return json.load(open(p)) if p.exists() else None

def accuracy(rows, key):
    right = sum((r[key]["finding"] if isinstance(r[key], dict) else r[key]) == r["label"] for r in rows)   # unknown and invalid count as wrong
    return right, len(rows)

def confusion(rows, key):
    c = collections.Counter(); [c.update([(r["label"], r[key]["finding"] if isinstance(r[key], dict) else r[key])]) for r in rows]; return c

def score(quant):
    test, ctrl, wr = (load(f"mafaulda-{quant}-{s}") for s in ("test", "controls", "writeup"))
    if test is None: return None
    out = {"quant": quant, "n_test": len(test), "qwen": accuracy(test, "qwen"), "rules": accuracy(test, "rules"),
           "invalid": sum(r["qwen"]["finding"] == "invalid" for r in test), "confusion": confusion(test, "qwen")}
    if ctrl: out["control_false_diagnoses"] = (sum(r["qwen"]["finding"] not in ("normal", "unknown") for r in ctrl), len(ctrl))
    if wr: out["writeup_kept"] = (sum(r["qwen"]["finding"] == r["rules"] for r in wr), len(wr))
    out["verdict"] = verdict(out); return out

def verdict(o):
    """CRITERIA-mafaulda.md decision rule."""
    n = o["n_test"]; q, r = o["qwen"][0] / n * 100, o["rules"][0] / n * 100
    fd = o.get("control_false_diagnoses"); kept = o.get("writeup_kept")
    if fd is None or kept is None: return "incomplete (controls or write-up missing)"
    if q >= r + 5 and fd[0] <= 2: return "LLM diagnoses"
    if kept[0] / kept[1] >= 0.95: return "Rules diagnose, LLM writes up"
    return "No LLM in the loop"

if __name__ == "__main__":
    res = [score(q) for q in (sys.argv[1:] or ["q2", "q4"])]
    for o in res:
        if o is None: print("no results"); continue
        print(o["quant"], "n", o["n_test"], "qwen %d/%d" % o["qwen"], "rules %d/%d" % o["rules"], "invalid", o["invalid"], "controls", o.get("control_false_diagnoses"), "writeup kept", o.get("writeup_kept"), "->", o["verdict"])
        for c in CLASSES: print("  ", c.ljust(14), {p: n for (t, p), n in sorted(o["confusion"].items()) if t == c})
    ok = [o for o in res if o]
    for i, a in enumerate(ok):
        for b in ok[i + 1:]:
            d = (b["qwen"][0] - a["qwen"][0]) / a["n_test"] * 100
            print("%s minus %s accuracy: %+.0f points (%s)" % (b["quant"], a["quant"], d, "reported as a difference" if abs(d) >= 10 else "under 10 points: not claimed"))

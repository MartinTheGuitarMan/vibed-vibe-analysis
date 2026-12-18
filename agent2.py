"""Agent test v2: old tools (v1) vs tools with detectors (v2), N seeded runs each, interleaved. usage: python agent2.py N [plumbing]"""
import json, re, subprocess, sys, time, urllib.request
from pathlib import Path
import agent_tools as T
from qwen import MODEL, URL

N = int(sys.argv[1]); PLUMBING = len(sys.argv) > 2
EXPECTED = {"CWP-01": "bearing_fault", "CWP-02": "sensor_fault", "FAN-03": "imbalance", "BFP-04": "misalignment"}
LABELS = "bearing_fault|imbalance|misalignment|looseness|sensor_fault|healthy|unknown"

def parse(answer):
    out = {}
    for a in EXPECTED:
        m = re.search(a + r"\W{0,6}(" + LABELS + ")", answer or "")
        if not m:
            i = (answer or "").find(a); m = re.search("(" + LABELS + ")", (answer or "")[i:]) if i >= 0 else None
        out[a] = m.group(1) if m else None
    return out

def run(folder, version, seed):
    msgs = [{"role": "system", "content": T.SYSTEM}, {"role": "user", "content": "Have a look at this folder."}]; calls = []
    for _ in range(20):
        body = {"messages": msgs, "tools": T.TOOLS, "temperature": 0.5, "seed": seed, "max_tokens": 900, "chat_template_kwargs": {"enable_thinking": False}}
        req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
        m = json.load(urllib.request.urlopen(req, timeout=400))["choices"][0]["message"]; msgs.append(m)
        if not m.get("tool_calls"): return {"calls": calls, "answer": m.get("content")}
        for c in m["tool_calls"]:
            a = json.loads(c["function"]["arguments"] or "{}"); calls.append([c["function"]["name"], a])
            msgs.append({"role": "tool", "tool_call_id": c["id"], "content": T.call(folder, c["function"]["name"], a, version)})
    return {"calls": calls, "answer": "hit the 20-turn limit"}

Path("results/raw").mkdir(exist_ok=True, parents=True)
decoy = Path("data/decoy")
srv = subprocess.Popen(["llama-server", "-m", str(MODEL), "--port", "18931", "--host", "127.0.0.1", "-c", "32768", "-np", "1", "--jinja"],
                       stdout=open("results/raw/server-agent2.log", "w"), stderr=subprocess.STDOUT)
try:
    for _ in range(120):
        if srv.poll() is not None: sys.exit("llama-server died")
        try: urllib.request.urlopen(URL + "/health"); break
        except OSError: time.sleep(2)
    res = []
    for seed in range(1, N + 1):
        for v in ("v1", "v2"):
            r = run(Path("data/ljusback"), v, seed); d = run(decoy, v, seed)
            f = parse(r["answer"]); tool = any(c[0] == "measure_vibration" for c in r["calls"])
            row = {"seed": seed, "version": v, "findings": f, "correct": {a: f[a] == w for a, w in EXPECTED.items()}, "tool_called": tool,
                   "decoy_tool_called": any(c[0] == "measure_vibration" for c in d["calls"]), "ljusback": r, "decoy": d}
            row["pass"] = all(row["correct"].values()) and tool and not row["decoy_tool_called"]; res.append(row)
            print(seed, v, f, "pass" if row["pass"] else "FAIL", flush=True)
            json.dump(res, open("results/agent2-plumbing.json" if PLUMBING else "results/agent2.json", "w"), indent=1)
finally:
    srv.terminate(); srv.wait()

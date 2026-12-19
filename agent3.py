"""Agent test v3: both mills, v1 and v2 tools, JSON final answer. usage: python agent3.py N [plumbing]"""
import json, re, subprocess, urllib.error, sys, time, urllib.request
from pathlib import Path
import agent_tools as T
from qwen import MODEL, URL
import os
MODEL = Path(os.environ.get("VIBE_MODEL", MODEL)); TAG = os.environ.get("VIBE_TAG", ""); EXTRA = os.environ.get("VIBE_EXTRA", "").split()

SYSTEM3 = """You are an assistant with tools. The user dropped a folder. Work out what it is and do what is useful. If it is machine condition data, check every machine, then give a short summary and, as the very last line, one JSON object mapping each machine id to a finding, using only these labels: bearing_fault, imbalance, misalignment, looseness, sensor_fault, healthy, unknown. Shape of the last line (invented ids): {"ABC-01": "healthy", "XYZ-02": "unknown"}. If the folder is not machine condition data, just say what it is."""
N = int(sys.argv[1]); PLUMBING = len(sys.argv) > 2
TRUTH = {"ljusback": {"CWP-01": "bearing_fault", "CWP-02": "sensor_fault", "FAN-03": "imbalance", "BFP-04": "misalignment"},
         "mill2": {"DEB-01": "bearing_fault", "CNV-02": "looseness", "PMP-03": "healthy", "FAN-04": "sensor_fault"}}
LABELS = "bearing_fault|imbalance|misalignment|looseness|sensor_fault|healthy|unknown"

def parse(answer, assets):
    """Last JSON object in the answer that mentions an asset; values are labels or {"finding": label}. Anything else is None."""
    out = {x: None for x in assets}; dec = json.JSONDecoder(); best = None; text = answer or ""
    for i in [k for k, c in enumerate(text) if c == "{"]:
        try: j, _ = dec.raw_decode(text[i:])
        except ValueError: continue
        if isinstance(j, dict) and any(x in j for x in assets): best = j
    for x in assets:
        v = (best or {}).get(x); v = v.get("finding") if isinstance(v, dict) else v
        out[x] = v if v in LABELS.split("|") else None
    return out

def run(folder, version, seed):
    msgs = [{"role": "system", "content": SYSTEM3}, {"role": "user", "content": "Have a look at this folder."}]; calls = []
    for _ in range(20):
        body = {"messages": msgs, "tools": T.TOOLS, "temperature": 0.5, "seed": seed, "max_tokens": 3000, "chat_template_kwargs": {"enable_thinking": False}}
        req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
        for attempt in range(3):
            try: ch = json.load(urllib.request.urlopen(req, timeout=400))["choices"][0]; break
            except (urllib.error.HTTPError, urllib.error.URLError, ConnectionError) as e:
                global srv
                print("server error, restarting:", repr(e)[:80], flush=True); srv.terminate(); srv.wait(); time.sleep(15); srv = serve()
        else: sys.exit("server failed 3 times")
        m = ch["message"]; msgs.append(m); trunc = ch.get("finish_reason") == "length"
        if not m.get("tool_calls"): return {"calls": calls, "answer": m.get("content"), "truncated": trunc}
        for c in m["tool_calls"]:
            a = json.loads(c["function"]["arguments"] or "{}"); calls.append([c["function"]["name"], a])
            msgs.append({"role": "tool", "tool_call_id": c["id"], "content": T.call(folder, c["function"]["name"], a, version)})
    return {"calls": calls, "answer": "hit the 20-turn limit"}

Path("results/raw").mkdir(exist_ok=True, parents=True)
decoy = Path("data/decoy")
def serve():
    p = subprocess.Popen(["llama-server", "-m", str(MODEL), "--port", "18931", "--host", "127.0.0.1", "-c", "20480", "-b", "512", "-ub", "256", "-np", "1", "--jinja"] + EXTRA,
                         stdout=open(f"results/raw/server-agent3{TAG}.log", "a"), stderr=subprocess.STDOUT)
    for _ in range(180):
        if p.poll() is not None: sys.exit("llama-server died")
        try: urllib.request.urlopen(URL + "/health"); return p
        except OSError: time.sleep(2)
    sys.exit("llama-server did not come up")
srv = serve()
try:
    res = []
    for seed in range(1, N + 1):
        for mill in ("ljusback", "mill2"):
            for v in ("v1", "v2"):
                r = run(Path("data") / mill, v, seed); truth = TRUTH[mill]; f = parse(r["answer"], truth)
                row = {"seed": seed, "mill": mill, "version": v, "findings": f, "correct": {x: f[x] == w for x, w in truth.items()},
                       "tool_called": any(c[0] == "measure_vibration" for c in r["calls"]), "run": r}
                row["pass"] = all(row["correct"].values()) and row["tool_called"]; res.append(row)
                print(seed, mill, v, list(f.values()), "pass" if row["pass"] else "FAIL", flush=True)
                json.dump(res, open(f"results/agent3{TAG}-plumbing.json" if PLUMBING else f"results/agent3{TAG}.json", "w"), indent=1)
finally:
    srv.terminate(); srv.wait()

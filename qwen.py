"""Ask local Qwen4 about feature windows. Starts and stops its own llama-server.
usage: python qwen.py smoke | prove"""
import json, subprocess, sys, time, urllib.request
from pathlib import Path
import rules

MODEL = Path.home() / "Models/qwen4-35b-a3b/UD-IQ2_M/Qwen4-35B-A3B-UD-IQ2_M-00001-of-00002.gguf"
URL = "http://127.0.0.1:18931"
SYSTEM = """You are a vibration analyst. You get features from a 2 s accelerometer window on a motor's drive-end bearing (6205 deep-groove ball bearing).
*_snr values are envelope-spectrum peak height divided by the noise floor at a fault frequency and its harmonics h1-h3.
BPFO = outer race fault, BPFI = inner race fault, 2xBSF = ball fault. Noise alone typically gives snr 2-5.
A real fault usually shows a clearly raised family of harmonics; ball faults are often weak. Kurtosis near 3 is Gaussian.
Answer normal when no family is clearly raised. Choose unknown only when the evidence is strong but contradictory. Be brief."""

def schema(findings):
    return {"type": "object", "properties": {"evidence": {"type": "string", "maxLength": 400},
            "finding": {"enum": findings}, "confidence": {"enum": ["low", "medium", "high"]}},
            "required": ["evidence", "finding", "confidence"]}

def ask(f, given=None):
    user = json.dumps(f)
    if given:
        user += f"\nThe detector's finding is: {given}. Write up the evidence for a technician. The detector owns the finding; report it unchanged."
    body = {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            "temperature": 0, "max_tokens": 400, "chat_template_kwargs": {"enable_thinking": False},
            "response_format": {"type": "json_schema", "json_schema": {"name": "t", "schema": schema(["normal", "inner", "outer", "ball", "unknown"])}}}
    req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    raw = json.load(urllib.request.urlopen(req, timeout=180))["choices"][0]["message"]["content"]
    try: return json.loads(raw)
    except ValueError: return {"finding": "invalid", "evidence": raw}

def run(name, rows, given=False):
    out, t0 = [], time.time()
    for i, w in enumerate(rows):
        r = ask(w["features"], rules.diagnose(w["features"]) if given else None)
        out.append({**w, "rules": rules.diagnose(w["features"]), "qwen": r})
        print(f"{name} {i+1}/{len(rows)} {time.time()-t0:.0f}s {w['label']} -> {r['finding']}", flush=True)
        Path(f"results/{name}.json").write_text(json.dumps(out, indent=1))

if __name__ == "__main__":
    Path("results/raw").mkdir(parents=True, exist_ok=True)
    log = open("results/raw/server.log", "w")
    srv = subprocess.Popen(["llama-server", "-m", str(MODEL), "--port", "18931", "--host", "127.0.0.1", "-c", "4096", "-np", "1", "--jinja"], stdout=log, stderr=log)
    try:
        for _ in range(120):
            if srv.poll() is not None: sys.exit("llama-server died, see results/raw/server.log")
            try: urllib.request.urlopen(URL + "/health"); break
            except OSError: time.sleep(2)
        d = json.load(open("data/windows.json"))
        if sys.argv[1] == "smoke":
            run("smoke", d["dev"][::20])
        else:
            run("test", d["test"]); run("controls", d["controls"]); run("writeup", d["test"], given=True)
    finally:
        srv.terminate(); srv.wait()

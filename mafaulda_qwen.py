"""Ask local Qwen4 about MaFaulDa feature windows, at the 2-bit (q2) or the 4-bit (q4) quant. Starts and stops its own llama-server.
usage: python mafaulda_qwen.py q2|q4|muse smoke|prove     smoke = 8 dev windows (plumbing only); dev = all dev windows (for prompt tuning, allowed before approval); prove = test, controls, write-up (run once per quant)"""
import json, os, subprocess, sys, time, urllib.request
from pathlib import Path
import mafaulda_rules as rules

MODELS = {"q2": "qwen4-35b-a3b/UD-IQ2_M/Qwen4-35B-A3B-UD-IQ2_M-00001-of-00002.gguf", "q4": "qwen4-35b-a3b/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf",
          "muse": "muse-glimmer-1.5-30b/Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf"}   # muse: Meta Muse Glimmer 1.5 30B, INT4 Q4_K, text only (no projector, no drafter)
URL = "http://127.0.0.1:18931"
LABELS = ["normal", "imbalance", "misalignment", "bearing_fault", "unknown"]
BASE = """You are a vibration analyst. You get features from a 2 s window on a machinery fault simulator: a shaft with two bearings (u_ = underhang side, o_ = overhang side) and a tachometer.
Accelerometer axes: ax = axial, rad = radial, tan = tangential. *_rms_g is acceleration in g; *_kurtosis is near 3 for Gaussian vibration.
*_1x_g, *_2x_g, *_3x_g are the vibration amplitudes in g at 1, 2 and 3 times the shaft speed (shaft_hz is the speed in Hz).
BPFO, BPFI, BSF and FTF are bearing fault orders (outer race, inner race, ball, cage). *_snr is the envelope-spectrum peak height divided by the noise floor at that order and its harmonics h1-h3 on the underhang radial sensor. Noise alone typically gives snr 2-5.
Textbook patterns: imbalance shows a high radial 1x that grows with speed squared. Misalignment shows raised axial vibration at 1x and 2x. A bearing fault shows a clearly raised family of envelope snr values. A healthy machine shows none of these.
"""
REFERENCE = """Healthy reference (10th, 50th and 90th percentile over healthy dev windows, any speed 17-56 Hz): u_rad_1x_g 0.02/0.14/0.23, u_tan_1x_g 0.005/0.04/0.07, u_ax_1x_g 0.15/0.20/0.23, o_ax_1x_g 0.03/0.14/0.28, u_ax_2x_g 0.01/0.02/0.06, u_rad_rms_g 0.32/0.39/0.51, kurtosis 2.4/2.8/3.7; envelope snr at BPFO 1.9/3.2/6.3, BPFI 2.9/4.5/6.4, BSF 1.0/1.8/2.4, FTF 1.3/2.0/2.8. Answer normal when the values sit inside these ranges and no pattern is clearly raised above them.
"""
END = {"v1": "Choose unknown only when the evidence is strong but contradictory. Be brief.",
       "v3": "Always choose the most likely of normal, imbalance, misalignment or bearing_fault, even when the evidence is mixed. Use unknown only if a value is missing or physically impossible. Be brief."}
# prompt versions, tuned on dev only (see CRITERIA-mafaulda.md): v1 textbook patterns; v2 adds the healthy reference; v3 adds the reference and asks for a best guess
PROMPTS = {"v1": BASE + END["v1"], "v2": BASE + REFERENCE + END["v1"], "v3": BASE + REFERENCE + END["v3"]}
PROMPT_VERSION = os.environ.get("VIBE_PROMPT", "v3")
SYSTEM = PROMPTS[PROMPT_VERSION]

def schema():
    return {"type": "object", "properties": {"evidence": {"type": "string", "maxLength": 400}, "finding": {"enum": LABELS}, "confidence": {"enum": ["low", "medium", "high"]}},
            "required": ["evidence", "finding", "confidence"]}

KW = {"muse": {"reasoning_effort": "low"}}   # Muse Glimmer has no thinking switch: its template takes reasoning_effort, and the default (xhigh) never finishes in 1200 tokens
MAX_TOKENS = {"muse": 1500}
QUANT = "q2"   # set by main

def ask(f, given=None):
    user = json.dumps(f)
    if given: user += f"\nThe detector's finding is: {given}. Write up the evidence for a technician. The detector owns the finding; report it unchanged."
    body = {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}], "temperature": 0, "max_tokens": MAX_TOKENS.get(QUANT, 400),
            "chat_template_kwargs": {"enable_thinking": False, **KW.get(QUANT, {})}, "response_format": {"type": "json_schema", "json_schema": {"name": "t", "schema": schema()}}}
    req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    raw = json.load(urllib.request.urlopen(req, timeout=900))["choices"][0]["message"]["content"]
    try: return json.loads(raw)
    except ValueError: return {"finding": "invalid", "evidence": raw}

def run(name, rows, given=False):
    out, t0 = [], time.time()
    for i, w in enumerate(rows):
        r = ask(w["features"], rules.diagnose(w["features"]) if given else None)
        out.append({**w, "rules": rules.diagnose(w["features"]), "qwen": r})
        print(f"{name} {i+1}/{len(rows)} {time.time()-t0:.0f}s {w['label']} -> {r['finding']}", flush=True)
        Path(f"results/{name}.json").write_text(json.dumps(out, indent=1))

def serve(quant, extra):
    model = Path.home() / "Models" / MODELS[quant]
    p = subprocess.Popen(["llama-server", "-m", str(model), "--port", "18931", "--host", "127.0.0.1", "-c", "4096", "-np", "1", "--jinja"] + extra,
                         stdout=open(f"results/raw/server-mafaulda-{quant}.log", "a"), stderr=subprocess.STDOUT)
    for _ in range(180):
        if p.poll() is not None: return None
        try: urllib.request.urlopen(URL + "/health"); return p
        except OSError: time.sleep(2)
    p.terminate(); return None

if __name__ == "__main__":
    quant, mode = sys.argv[1], sys.argv[2]; QUANT = quant; Path("results/raw").mkdir(parents=True, exist_ok=True)
    srv = serve(quant, []) or serve(quant, ["--cpu-moe"])          # full GPU offload first, experts in CPU memory if that fails
    if srv is None: sys.exit("llama-server did not come up with either set of flags")
    try:
        d = json.load(open("data/mafaulda_windows.json"))
        if mode == "smoke": run(f"mafaulda-{quant}-smoke", d["dev"][::len(d["dev"]) // 8][:8])
        elif mode == "dev": run(f"mafaulda-{quant}-dev-{PROMPT_VERSION}", d["dev"])
        else:
            run(f"mafaulda-{quant}-test", d["test"]); run(f"mafaulda-{quant}-controls", d["controls"]); run(f"mafaulda-{quant}-writeup", d["test"], given=True)
    finally:
        srv.terminate(); srv.wait()

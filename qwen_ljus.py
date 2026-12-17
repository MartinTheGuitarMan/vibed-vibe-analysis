"""Qwen4 triages the four Ljusback machines, three times each with the maintenance log shuffled."""
import json, random, subprocess, sys, time, urllib.request
from qwen import MODEL, URL
M = json.load(open("data/ljusback_measured.json"))
I = json.load(open("data/ljusback/assets_and_maintenance.json"))
FINDINGS = ["bearing_fault", "imbalance", "misalignment", "looseness", "sensor_fault", "healthy", "unknown"]
EXPECTED = {"CWP-01": "bearing_fault", "CWP-02": "sensor_fault", "FAN-03": "imbalance", "BFP-04": "misalignment"}
SYSTEM = """You are a condition monitoring analyst. You get one machine: weekly medians per sensor point (running days only), features from any raw waveforms, and the site maintenance log.
Velocity is mm/s RMS. env_snr values are envelope peaks over noise floor at bearing fault frequencies (noise is about 1-4).
Give the most likely finding, the evidence with dates and numbers, and one recommended action. Say unknown if the data does not support a call. Be brief."""
schema = {"type": "object", "properties": {"evidence": {"type": "string", "maxLength": 700}, "finding": {"enum": FINDINGS},
  "action": {"type": "string", "maxLength": 250}}, "required": ["evidence", "finding", "action"]}

def digest(asset, seed):
    log = list(I["maintenance_log"]); random.Random(seed).shuffle(log)
    out = [f"{asset}: {I['assets'][asset]['desc']}. Duty: {I['assets'][asset]['duty']}."]
    for k, t in M["trends"].items():
        if not k.startswith(asset): continue
        out.append(f"\n{k}  (week starting: velocity, envelope gE, kurtosis)")
        out += [f"{m['from']}: {m.get('vel_rms_mm_s')}, {m.get('env_pk_gE')}, {m.get('kurtosis')}" for m in t]
    for k, d in M["waveforms"].items():
        if k.startswith(asset): out.append(f"\nwaveform {k}: {json.dumps(d)}")
    out.append("\nMaintenance log:"); out += [f"{e['date']} {e['asset']}: {e['text']}" for e in log]
    return "\n".join(out)

log = open("results/raw/server-ljus.log", "w")
srv = subprocess.Popen(["llama-server", "-m", str(MODEL), "--port", "18931", "--host", "127.0.0.1", "-c", "12288", "-np", "1", "--jinja"], stdout=log, stderr=log)
try:
    for _ in range(120):
        if srv.poll() is not None: sys.exit("llama-server died")
        try: urllib.request.urlopen(URL + "/health"); break
        except OSError: time.sleep(2)
    out = []
    for seed in (1, 2, 3):
        for asset, want in EXPECTED.items():
            body = {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": digest(asset, seed)}], "temperature": 0, "max_tokens": 600,
                    "chat_template_kwargs": {"enable_thinking": False}, "response_format": {"type": "json_schema", "json_schema": {"name": "t", "schema": schema}}}
            req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
            raw = json.load(urllib.request.urlopen(req, timeout=300))["choices"][0]["message"]["content"]
            try: r = json.loads(raw)
            except ValueError: r = {"finding": "invalid", "evidence": raw}
            out.append({"run": seed, "asset": asset, "expected": want, **r}); print(seed, asset, want, "->", r["finding"], flush=True)
            json.dump(out, open("results/ljusback.json", "w"), indent=1)
finally:
    srv.terminate(); srv.wait()

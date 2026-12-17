"""Drop a folder on Qwen4 with tools and see whether it works out what to do."""
import json, subprocess, sys, time, urllib.request
from pathlib import Path
from qwen import MODEL, URL

def fn(name, desc, **props):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {"type": "object",
            "properties": {k: {"type": "string"} for k in props}, "required": list(props)}}}
TOOLS = [fn("list_files", "List the files in the folder."),
         fn("peek", "Read the first 15 lines of a file.", path=1),
         fn("measure_vibration", "Signal processing for machine vibration data (trends, spectra, bearing frequencies). Returns the machines found."),
         fn("get_machine", "Trends, waveform features and maintenance log for one machine. Needs measure_vibration first.", asset=1)]
SYSTEM = "You are an assistant with tools. The user dropped a folder. Work out what it is and do what is useful. If it is machine condition data, check every machine and end with one line per machine: <asset>: <bearing_fault|imbalance|misalignment|looseness|sensor_fault|healthy|unknown>, then the reason. Otherwise say what it is."

def digest(asset):
    M = json.load(open("data/ljusback_measured.json")); I = json.load(open("data/ljusback/assets_and_maintenance.json"))
    out = [f"{asset}: {I['assets'][asset]['desc']}. Duty: {I['assets'][asset]['duty']}."]
    for k, t in M["trends"].items():
        if k.startswith(asset):
            out.append(f"\n{k}  (week starting: velocity mm/s, envelope gE, kurtosis)")
            out += [f"{m['from']}: {m.get('vel_rms_mm_s')}, {m.get('env_pk_gE')}, {m.get('kurtosis')}" for m in t]
    out += [f"\nwaveform {k}: {json.dumps(d)}" for k, d in M["waveforms"].items() if k.startswith(asset)]
    out += ["\nMaintenance log:"] + [f"{e['date']} {e['asset']}: {e['text']}" for e in I["maintenance_log"]]
    return "\n".join(out)

def call(folder, name, a):
    if name == "list_files": return "\n".join(str(p.relative_to(folder)) for p in sorted(folder.rglob("*")) if p.is_file())
    if name == "peek":
        p = (folder / a.get("path", "")).resolve()
        if not p.is_relative_to(folder.resolve()) or not p.is_file(): return "no such file"
        return "".join(p.open().readlines()[:15])[:2500]
    if name == "measure_vibration":
        if folder.name != "ljusback": return "error: no vibration data found"
        subprocess.run([sys.executable, "ljus_measure.py"], check=True, capture_output=True)
        return "measured. machines: " + ", ".join(json.load(open("data/ljusback/assets_and_maintenance.json"))["assets"])
    if name == "get_machine":
        try: return digest(a["asset"])
        except (KeyError, FileNotFoundError): return "unknown asset"
    return "unknown tool"

def run(folder):
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "Have a look at this folder."}]
    calls = []
    for _ in range(20):
        body = {"messages": msgs, "tools": TOOLS, "temperature": 0, "max_tokens": 900, "chat_template_kwargs": {"enable_thinking": False}}
        req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
        m = json.load(urllib.request.urlopen(req, timeout=300))["choices"][0]["message"]; msgs.append(m)
        if not m.get("tool_calls"): return {"calls": calls, "answer": m.get("content")}
        for c in m["tool_calls"]:
            a = json.loads(c["function"]["arguments"] or "{}"); calls.append([c["function"]["name"], a]); print(folder.name, calls[-1], flush=True)
            msgs.append({"role": "tool", "tool_call_id": c["id"], "content": call(folder, c["function"]["name"], a)})
    return {"calls": calls, "answer": "hit the 20-turn limit"}

decoy = Path("data/decoy"); decoy.mkdir(exist_ok=True)
(decoy / "daily.csv").write_text("date,espresso,cinnamon_buns,revenue_sek\n2026-11-02,143,61,9120\n2026-11-03,128,74,8875\n2026-11-04,151,58,9430\n")
log = open("results/raw/server-agent.log", "w")
srv = subprocess.Popen(["llama-server", "-m", str(MODEL), "--port", "18931", "--host", "127.0.0.1", "-c", "24576", "-np", "1", "--jinja"], stdout=log, stderr=log)
try:
    for _ in range(120):
        if srv.poll() is not None: sys.exit("llama-server died")
        try: urllib.request.urlopen(URL + "/health"); break
        except OSError: time.sleep(2)
    out = {}
    for f in (Path("data/ljusback"), decoy):
        out[f.name] = run(f); print(out[f.name]["answer"], flush=True)
        json.dump(out, open("results/agent.json", "w"), indent=1)
finally:
    srv.terminate(); srv.wait()

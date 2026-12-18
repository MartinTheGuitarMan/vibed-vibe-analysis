"""Drop a folder on Qwen4 with tools and see whether it works out what to do."""
import json, subprocess, sys, time, urllib.request
from pathlib import Path
import detectors

def fn(name, desc, **props):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {"type": "object",
            "properties": {k: {"type": "string"} for k in props}, "required": list(props)}}}
TOOLS = [fn("list_files", "List the files in the folder."),
         fn("peek", "Read the first 15 lines of a file.", path=1),
         fn("measure_vibration", "Signal processing for machine vibration data (trends, spectra, bearing frequencies). Returns the machines found."),
         fn("get_machine", "Trends, waveform features and maintenance log for one machine. Needs measure_vibration first.", asset=1)]
SYSTEM = "You are an assistant with tools. The user dropped a folder. Work out what it is and do what is useful. If it is machine condition data, check every machine and end with one line per machine: <asset>: <bearing_fault|imbalance|misalignment|looseness|sensor_fault|healthy|unknown>, then the reason. Otherwise say what it is."

def digest(folder, asset):
    M = json.load(open(f"data/{folder.name}_measured.json")); I = json.load(open(f"{folder}/assets_and_maintenance.json"))
    out = [f"{asset}: {I['assets'][asset]['desc']}. Duty: {I['assets'][asset]['duty']}."]
    for k, t in M["trends"].items():
        if k.startswith(asset):
            out.append(f"\n{k}  (week starting: velocity mm/s, envelope gE, kurtosis)")
            out += [f"{m['from']}: {m.get('vel_rms_mm_s')}, {m.get('env_pk_gE')}, {m.get('kurtosis')}" for m in t]
    out += [f"\nwaveform {k}: {json.dumps(d)}" for k, d in M["waveforms"].items() if k.startswith(asset)]
    out += ["\nMaintenance log:"] + [f"{e['date']} {e['asset']}: {e['text']}" for e in I["maintenance_log"]]
    return "\n".join(out)

def call(folder, name, a, version='v1'):
    if name == "list_files": return "\n".join(str(p.relative_to(folder)) for p in sorted(folder.rglob("*")) if p.is_file())
    if name == "peek":
        p = (folder / a.get("path", "")).resolve()
        if not p.is_relative_to(folder.resolve()) or not p.is_file(): return "no such file"
        return "".join(p.open().readlines()[:15])[:2500]
    if name == "measure_vibration":
        if not (folder / "trend_daily.csv").exists(): return "error: no vibration data found"
        subprocess.run([sys.executable, "ljus_measure.py", str(folder)], check=True, capture_output=True)
        return "measured. machines: " + ", ".join(json.load(open(f"{folder}/assets_and_maintenance.json"))["assets"])
    if name == "get_machine":
        try:
            d = digest(folder, a["asset"])
            if version == "v2": d += "\n\nDetector flags (deterministic code, computed from the data):\n" + "\n".join(detectors.flags(str(folder), a["asset"], json.load(open(f"data/{folder.name}_measured.json"))))
            return d
        except (KeyError, FileNotFoundError): return "unknown asset"
    return "unknown tool"


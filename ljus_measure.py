"""Python measures the Ljusback set: weekly trends per running point, and spectra of each waveform."""
import csv, glob, json, os, sys, statistics as st
from datetime import date
import numpy as np
from scipy import signal, stats
F = sys.argv[1] if len(sys.argv) > 1 else "data/ljusback"
A = json.load(open(f"{F}/assets_and_maintenance.json"))["assets"]
rows = [r for r in csv.DictReader(open(f"{F}/trend_daily.csv")) if float(r["speed_rpm"] or 0) > 100]
g = {}
for r in rows:
    y, w, _ = date.fromisoformat(r["timestamp"][:10]).isocalendar()
    g.setdefault((r["asset"], r["point"]), {}).setdefault(w, []).append(r)
out = {"trends": {}, "waveforms": {}}
for (a, p), weeks in g.items():
    t = []
    for w, rs in sorted(weeks.items()):
        m = {"week": w, "days": len(rs), "from": min(x["timestamp"][:10] for x in rs)}
        for k in ("vel_rms_mm_s", "env_pk_gE", "kurtosis", "temp_C"):
            v = [float(x[k]) for x in rs if x[k]]
            if v: m[k] = round(st.median(v), 3)
        t.append(m)
    out["trends"][f"{a} {p}"] = t
    s = lambda k: " ".join(f"{m.get(k, float('nan')):g}" for m in t)
    print(a, p, "\n  vel ", s("vel_rms_mm_s"), "\n  env ", s("env_pk_gE"), "\n  kurt", s("kurtosis"), "\n  temp", s("temp_C"))
for path in sorted(glob.glob(f"{F}/waveforms/*.csv")):
    head = dict(kv.split("=") for kv in open(path).readline()[1:].split())
    x = np.loadtxt(path, skiprows=2); x -= x.mean()
    fs, fr = float(head["fs_hz"]), float(head["speed_rpm"]) / 60
    f = np.fft.rfftfreq(len(x), 1 / fs); win = np.hanning(len(x))
    acc = np.abs(np.fft.rfft(x * win)) * 2 / win.sum()
    vel = np.zeros_like(acc); ok = f > 8; vel[ok] = acc[ok] * 9806.65 / (2 * np.pi * f[ok]) / np.sqrt(2)
    pk = lambda s, c: float(s[np.abs(f - c) < max(4, c * .015)].max())
    sos = signal.butter(4, [500, 10000], "bandpass", fs=fs, output="sos")
    env = np.abs(signal.hilbert(signal.sosfiltfilt(sos, x))); es = np.abs(np.fft.rfft((env - env.mean()) * win))
    floor = np.median(es[(f > 10) & (f < 1500)]); a = A[head["asset"]]
    geo = a["bearing_geometry"]["brg_NDE" if "NDE" in head["point"] else "brg_DE"]
    d = {"rpm": float(head["speed_rpm"]), "kurtosis": round(float(stats.kurtosis(x, fisher=False)), 2)}
    for h in (1, 2, 3): d[f"vel_{h}x_mm_s"] = round(pk(vel, h * fr), 2)
    for h in (0.5, 4, 5): d[f"vel_{h}x_mm_s"] = round(pk(vel, h * fr), 2)
    d["vel_pass_freq_mm_s"] = round(pk(vel, fr * (a.get("vanes") or a["blades"])), 2)
    for k in ("BPFO", "BPFI", "BSF"):
        d[f"env_snr_{k}_h1-3"] = [round(float(es[np.abs(f - geo[k]*fr*h) < max(4, geo[k]*fr*h*.015)].max() / floor), 1) for h in (1, 2, 3)]
    key = path.split("/")[-1][:-4]; out["waveforms"][key] = d; print(key, d)
json.dump(out, open(f"data/{os.path.basename(F)}_measured.json", "w"), indent=1)

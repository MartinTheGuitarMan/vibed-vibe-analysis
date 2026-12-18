"""Invent Granvik Sawmill: a second, fictional site in the same export format as Ljusback. Truth is in CRITERIA-mill2.md, not here."""
import csv, json, os
import numpy as np
from scipy import signal, stats
FS, N, DAYS, START = 25600, 8192, 120, np.datetime64("2026-06-01")
rng = np.random.default_rng(424242); t = np.arange(N) / FS
def geo(n, d, D, typ):
    return {"n": n, "d_mm": d, "D_mm": D, "BPFO": n / 2 * (1 - d / D), "BPFI": n / 2 * (1 + d / D), "BSF": D / (2 * d) * (1 - (d / D) ** 2), "FTF": 0.5 * (1 - d / D), "type": typ}
ASSETS = {
 "DEB-01": {"desc": "Debarker drive motor, 4-pole 90 kW, 50 Hz, direct-coupled", "rpm": 1490, "blades": 6, "brg_DE": "6313", "brg_NDE": "6309", "duty": "continuous, two shifts",
            "bearing_geometry": {"brg_DE": geo(8, 23.0, 105.0, "6313"), "brg_NDE": geo(9, 16.0, 70.0, "6309")}},
 "CNV-02": {"desc": "Chip conveyor gear motor, 4-pole 22 kW, foot-mounted", "rpm": 1470, "vanes": 1, "brg_DE": "6309", "brg_NDE": "6306", "duty": "continuous",
            "bearing_geometry": {"brg_DE": geo(9, 16.0, 70.0, "6309"), "brg_NDE": geo(8, 12.0, 52.0, "6306")}},
 "PMP-03": {"desc": "Process water pump, VFD-driven, 37 kW", "rpm": 1450, "vanes": 5, "brg_DE": "6311", "brg_NDE": "6309", "duty": "continuous, speed follows production",
            "bearing_geometry": {"brg_DE": geo(8, 20.0, 90.0, "6311"), "brg_NDE": geo(9, 16.0, 70.0, "6309")}},
 "FAN-04": {"desc": "Sawdust extraction fan, direct drive 30 kW", "rpm": 1480, "blades": 10, "brg_DE": "6310", "brg_NDE": "6310", "duty": "continuous",
            "bearing_geometry": {"brg_DE": geo(8, 22.0, 80.0, "6310"), "brg_NDE": geo(8, 22.0, 80.0, "6310")}},
}
for a in ASSETS.values():
    for g in a["bearing_geometry"].values():
        for k in ("BPFO", "BPFI", "BSF", "FTF"): g[k] = round(g[k], 5)
POINTS = ["M-DE-H", "M-DE-A", "M-NDE-H"]
LOG = [{"date": "2026-06-24", "asset": "PMP-03", "wo": "WO-31102", "text": "Routine relubrication motor bearings, 18 g each."},
       {"date": "2026-08-19", "asset": "ALL", "wo": "WO-31155", "text": "Planned plant stop days 1-3 (annual electrical inspection)."},
       {"date": "2026-07-03", "asset": "CNV-02", "wo": "WO-31120", "text": "Gearbox oil level topped up, 1.5 l."},
       {"date": "2026-08-30", "asset": "FAN-04", "wo": "WO-31171", "text": "Filter bags replaced in extraction unit."},
       {"date": "2026-07-15", "asset": "DEB-01", "wo": "WO-31130", "text": "Grease top-up motor bearings, 25 g each."}]

def sine(v_rms, f, ph=None): return v_rms * 1.4142 * 2 * np.pi * f / 9806.65 * np.sin(2 * np.pi * f * t + (rng.uniform(0, 6.28) if ph is None else ph))

def speed(asset, d):
    if 80 <= d <= 82: return 0.0
    if asset == "PMP-03": return float(1000 + rng.normal(0, 8)) if (d % 7) in (5, 6) else float(1450 + rng.normal(0, 8))
    return ASSETS[asset]["rpm"] + float(rng.normal(0, 2))

def wave(asset, point, d, rpm):
    if rpm == 0: return rng.normal(0, 0.0015, N)
    fr = rpm / 60; k = rpm / ASSETS[asset]["rpm"]; x = rng.normal(0, 0.05, N)
    base = {"M-DE-H": 0.62, "M-DE-A": 0.34, "M-NDE-H": 0.55}[point] * (k ** 1.5)
    x += sine(base, fr) + sine(base * 0.2, 2 * fr) + sine(0.25 * base, 5 * fr)
    if asset == "DEB-01" and d >= 50:                       # inner race defect on the DE bearing
        g = ASSETS[asset]["bearing_geometry"]["brg_DE"]["BPFI"] * fr; w = {"M-DE-H": 1.0, "M-DE-A": 0.5, "M-NDE-H": 0.2}[point]
        amp = 0.7 * w * min(1, (d - 50) / 60) ** 1.4; tk = np.cumsum(np.full(int(N / FS * g * 1.3), 1 / g) * (1 + rng.normal(0, 0.006, int(N / FS * g * 1.3))))
        imp = np.zeros(N)
        for q in tk[tk < N / FS - 0.002]: imp[int(q * FS)] += amp * 0.5 * (1 + np.cos(2 * np.pi * fr * q))
        kern = np.exp(-np.arange(90) / 11) * np.sin(2 * np.pi * 3300 * np.arange(90) / FS)
        x += np.convolve(imp, kern)[:N] + (sine(2.2 * w * min(1, max(0, d - 85) / 30), g) if d > 85 else 0)
    if asset == "CNV-02" and d >= 45:                       # looseness: harmonic series plus half-order, no envelope
        s = min(1, (d - 45) / 3) * w_ if (w_ := {"M-DE-H": 1.0, "M-DE-A": 0.6, "M-NDE-H": 0.7}[point]) else 0
        for h, v in ((0.5, 0.8), (1, 1.5), (2, 1.6), (3, 1.2), (4, 0.8), (5, 0.5)): x += sine(v * s, h * fr)
        x += rng.normal(0, 0.01, N)
    if asset == "FAN-04" and point == "M-DE-H" and d >= 70: x = rng.normal(0, 0.0004, N)   # dead channel
    return x

def features(x):
    f = np.fft.rfftfreq(N, 1 / FS); X = np.fft.rfft(x - x.mean()) / N; sel = (f >= 10) & (f <= 1000)
    vel = np.sqrt(np.sum((np.sqrt(2) * np.abs(X[sel]) * 9806.65 / (2 * np.pi * f[sel])) ** 2))
    env = np.abs(signal.hilbert(signal.sosfiltfilt(signal.butter(4, [500, 10000], "bandpass", fs=FS, output="sos"), x - x.mean())))
    rms = float(np.sqrt(np.mean(x ** 2)))
    return {"vel_rms_mm_s": vel, "acc_rms_g": rms, "acc_pk_g": float(np.abs(x).max()), "crest": float(np.abs(x).max() / rms), "kurtosis": float(stats.kurtosis(x, fisher=False)), "env_pk_gE": float(env.max())}

out = "data/mill2"; os.makedirs(out + "/waveforms", exist_ok=True)
SNAP = {("DEB-01", "M-DE-H"): (20, 78, 115), ("CNV-02", "M-DE-H"): (100,), ("PMP-03", "M-DE-H"): (60,), ("FAN-04", "M-DE-H"): (100,)}
rows = []
for d in range(DAYS):
    date = str(START + d); ambient = 38 + 0.05 * d + rng.normal(0, 0.5)
    for asset in ASSETS:
        rpm = speed(asset, d)
        for p in POINTS:
            x = wave(asset, p, d, rpm); ft = features(x)
            temp = "" if p == "M-DE-A" else round(ambient + (10 if rpm else -10) + (8 * min(1, max(0, d - 100) / 15) if (asset == "DEB-01" and p == "M-DE-H") else 0) + rng.normal(0, 0.3), 1)
            if rpm == 0 and temp != "": temp = round(ambient + rng.normal(0, 0.3), 1)
            rows.append({"timestamp": f"{date}T02:{rng.integers(0, 59):02d}:00", "asset": asset, "point": p, "speed_rpm": round(rpm, 1), **{k: round(v, 3) for k, v in ft.items()}, "temp_C": temp})
            if d in SNAP.get((asset, p), ()):
                with open(f"{out}/waveforms/{asset}_{p}_{date}.csv", "w") as fh:
                    fh.write(f"# asset={asset} point={p} timestamp={rows[-1]['timestamp']} fs_hz={FS} samples={N} speed_rpm={round(rpm, 1)} unit=g sensor=accelerometer_100mV_per_g\nacc_g\n")
                    fh.write("\n".join(f"{v:.4f}" for v in x) + "\n")
with open(f"{out}/trend_daily.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump({"site": "Granvik Sawmill (fictional)", "measurement": {"system": "online accelerometers, one daily acquisition per point", "fs_hz": FS, "samples": N,
           "vel_rms": "mm/s RMS, 10-1000 Hz", "env_pk_gE": "enveloped acceleration, 500-10000 Hz band, peak",
           "points": {"M-DE-H": "motor drive end, horizontal", "M-DE-A": "motor drive end, axial", "M-NDE-H": "motor non-drive end, horizontal"}},
           "assets": ASSETS, "maintenance_log": LOG}, open(f"{out}/assets_and_maintenance.json", "w"), indent=2)
print(len(rows), "rows")

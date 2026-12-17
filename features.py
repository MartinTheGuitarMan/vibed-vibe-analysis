"""Build dev, test and control windows from CWRU and compute features. Python measures."""
import json
import numpy as np, scipy.io as sio
from scipy import signal, stats

FS, N = 12000, 24000
RPM = [1797, 1772, 1750, 1730]
FILES = {  # class -> {load: [file numbers]}
    "normal": {l: [97 + l] for l in range(4)},
    "inner": {l: [105 + l, 209 + l] for l in range(4)},
    "ball": {l: [118 + l, 222 + l] for l in range(4)},
    "outer": {l: [130 + l, 234 + l] for l in range(4)},
}
ORDERS = {"BPFO": 3.5848, "BPFI": 5.4152, "2xBSF": 4.7135}  # 6205 deep-groove ball bearing, x shaft speed

def load(n):
    x = sio.loadmat(f"data/raw/{n}.mat")[f"X{n:03d}_DE_time"].ravel()
    return signal.decimate(x, 4) if n <= 100 else x

def features(x, rpm):
    x = x - x.mean()
    sos = signal.butter(4, [2000, 5000], "bandpass", fs=FS, output="sos")
    env = np.abs(signal.hilbert(signal.sosfiltfilt(sos, x)))
    spec = np.abs(np.fft.rfft((env - env.mean()) * np.hanning(len(env))))
    f = np.fft.rfftfreq(len(env), 1 / FS)
    floor = np.median(spec[(f > 5) & (f < 1000)])
    out = {"rpm": rpm, "rms_g": float(np.sqrt((x**2).mean())),
           "kurtosis": float(stats.kurtosis(x, fisher=False)),
           "crest_factor": float(np.abs(x).max() / np.sqrt((x**2).mean()))}
    for name, o in ORDERS.items():
        for h in (1, 2, 3):
            c = o * h * rpm / 60
            out[f"{name}_h{h}_snr"] = float(spec[(f > c * .98) & (f < c * 1.02)].max() / floor)
    return {k: round(v, 3) for k, v in out.items()}

def windows(loads, per_class, rng):
    rows = []
    for label, by_load in FILES.items():
        pool = [(n, l) for l in loads for n in by_load[l]]
        for i in range(per_class):
            n, l = pool[i % len(pool)]
            x = load(n); s = rng.integers(0, len(x) - N)
            rows.append({"label": label, "file": n, "features": features(x[s:s + N], RPM[l])})
    return rows

rng = np.random.default_rng(20261217)
sets = {"dev": windows([0, 1], 40, rng), "test": windows([2, 3], 25, rng), "controls": []}
normal = load(99)
for i in range(10):
    sets["controls"].append({"label": "white-noise", "features": features(rng.normal(0, .07, N), RPM[i % 4])})
    s = rng.integers(0, len(normal) - N); X = np.fft.rfft(normal[s:s + N])
    y = np.fft.irfft(np.abs(X) * np.exp(1j * rng.uniform(0, 2 * np.pi, len(X))), N)
    sets["controls"].append({"label": "phase-randomised", "features": features(y, RPM[2])})
json.dump(sets, open("data/windows.json", "w"), indent=1)
print({k: len(v) for k, v in sets.items()})

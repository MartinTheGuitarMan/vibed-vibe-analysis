"""Features for MaFaulDa windows (50 kHz, 8 columns: tachometer, underhang axial/radial/tangential, overhang axial/radial/tangential, microphone).
Python measures; the model only reads the numbers. Run `python mafaulda_features.py` to build data/mafaulda_windows.json from the selection."""
import json, sys
import numpy as np
from scipy import signal, stats
from pathlib import Path

FS, N = 50000, 100000                       # 2 s windows
CH = {"u_ax": 1, "u_rad": 2, "u_tan": 3, "o_ax": 4, "o_rad": 5, "o_tan": 6}
ORDERS = {"BPFO": 2.998, "BPFI": 5.002, "BSF": 1.871, "FTF": 0.375}   # bearing orders from the dataset page, x shaft speed

def read_csv(path):
    return np.loadtxt(path, delimiter=",", dtype=np.float32)

def shaft_hz(tach):
    """Rotation frequency from the 1-pulse-per-turn tachometer: the lowest strong spectral line between 8 and 70 Hz, refined by parabola.
    (Counting edges failed on noisy tachometer files; the spectrum line does not.)"""
    t = (tach - tach.mean()).astype(np.float64); spec = np.abs(np.fft.rfft(t * np.hanning(len(t)))); f = np.fft.rfftfreq(len(t), 1 / FS)
    band = np.flatnonzero((f >= 8) & (f <= 70)); peak = spec[band].max()
    i = band[np.flatnonzero(spec[band] >= 0.5 * peak)[0]]
    i = i - 1 + int(np.argmax(spec[i - 1:i + 2]))                      # local maximum next to the first strong line
    a, b, c = np.log(spec[i - 1:i + 2] + 1e-12); d = a - 2 * b + c
    return float(f[i] + (0.5 * (a - c) / d if d else 0) * (f[1] - f[0]))

def order_amp(x, f0, k, w=0.03):
    """Peak amplitude in g near k times the shaft speed."""
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x)))) * 2 / np.hanning(len(x)).sum()
    f = np.fft.rfftfreq(len(x), 1 / FS)
    h = max(k * f0 * w, 1.5 * (f[1] - f[0])); m = (f > k * f0 - h) & (f < k * f0 + h)      # at least one bin each side
    return float(spec[m].max())

def features(win, f0):
    """win: array (N, 8); f0: shaft speed in Hz measured on the whole 5 s file (shaft_hz). Returns a flat dict of rounded numbers."""
    out = {"shaft_hz": f0, "rpm": f0 * 60}
    for name, c in CH.items():
        x = win[:, c].astype(np.float64); x = x - x.mean()
        out[f"{name}_rms_g"] = float(np.sqrt((x ** 2).mean())); out[f"{name}_kurtosis"] = float(stats.kurtosis(x, fisher=False))
        for k in (1, 2, 3): out[f"{name}_{k}x_g"] = order_amp(x, f0, k)
    x = win[:, CH["u_rad"]].astype(np.float64); x = x - x.mean()
    env = np.abs(signal.hilbert(signal.sosfiltfilt(signal.butter(4, [4000, 12000], "bandpass", fs=FS, output="sos"), x)))
    spec = np.abs(np.fft.rfft((env - env.mean()) * np.hanning(len(env)))); f = np.fft.rfftfreq(len(env), 1 / FS)
    floor = np.median(spec[(f > 5) & (f < 1000)])
    for name, o in ORDERS.items():
        for h in (1, 2, 3):
            c = o * h * f0; hw = max(c * .02, 1.5 * (f[1] - f[0])); out[f"{name}_h{h}_snr"] = float(spec[(f > c - hw) & (f < c + hw)].max() / floor)
    return {k: round(v, 4) for k, v in out.items()}

def build(seed=20261220):
    sel = json.load(open("data/mafaulda_selection.json")); rng = np.random.default_rng(seed); raw = Path("data/raw/mafaulda")
    sets = {"dev": [], "test": [], "controls": []}; normals = []
    for part in ("dev", "test"):
        for cls, files in sel[part].items():
            for f in files:
                d = read_csv(raw / f); f0 = shaft_hz(d[:, 0]); s = int(rng.integers(0, len(d) - N)); w = d[s:s + N]
                sets[part].append({"label": cls, "file": f, "features": features(w, f0)})
                if part == "test" and cls == "normal": normals.append((w, f0))
    for i in range(10):   # controls: right answer is normal or unknown
        w, f0 = normals[i][0].copy(), normals[i][1]
        w[:, 1:7] = rng.normal(0, 0.05, w[:, 1:7].shape)                                      # accelerometers replaced by white noise
        sets["controls"].append({"label": "white-noise", "features": features(w, f0)})
        w, f0 = normals[10 + i][0].copy(), normals[10 + i][1]; X = np.fft.rfft(w[:, 1:7], axis=0)
        w[:, 1:7] = np.fft.irfft(np.abs(X) * np.exp(1j * rng.uniform(0, 2 * np.pi, X.shape)), N, axis=0)   # phase-randomised normal
        sets["controls"].append({"label": "phase-randomised", "features": features(w, f0)})
    json.dump(sets, open("data/mafaulda_windows.json", "w"), indent=1); print({k: len(v) for k, v in sets.items()})

if __name__ == "__main__":
    build()

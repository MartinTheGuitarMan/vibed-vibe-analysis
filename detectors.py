"""Deterministic detectors for the Ljusback set. Flags go into get_machine output; the model may not own a finding without them."""
import csv, json, statistics as st
from datetime import date

def load(folder):
    rows = list(csv.DictReader(open(f"{folder}/trend_daily.csv")))
    for r in rows:
        r["d"] = date.fromisoformat(r["timestamp"][:10]); r["rpm"] = float(r["speed_rpm"] or 0)
        for k in ("vel_rms_mm_s", "env_pk_gE", "kurtosis"): r[k] = float(r[k])
    return rows

LOG = json.load(open('data/ljusback/assets_and_maintenance.json'))['maintenance_log']

def week(r): return r["d"].isocalendar()[:2]

def flags(folder, asset, measured):
    rows = [r for r in load(folder) if r["asset"] == asset]; out = []
    # 1 stopped-machine readings: a stopped machine cannot vibrate
    for p in sorted({r["point"] for r in rows}):
        stopped = [r for r in rows if r["point"] == p and r["rpm"] < 100]
        bad = [r for r in stopped if r["vel_rms_mm_s"] > 0.3 or r["kurtosis"] > 20]
        if bad:
            others = [r for r in rows if r["point"] != p and r["rpm"] < 100 and r["d"] in {b["d"] for b in bad}]
            out.append(f"INSTRUMENTATION {asset} {p}: {len(bad)} of {len(stopped)} days with speed 0 rpm show vel>0.3 mm/s or kurtosis>20 (first {min(b['d'] for b in bad)}); "
                       f"other points on the same machine read max {max([o['vel_rms_mm_s'] for o in others] or [0]):.2f} mm/s on those days. A stopped machine cannot vibrate: suspect sensor or cable.")
    run = [r for r in rows if r["rpm"] >= 100]
    # 2 like-for-like speed trend
    rpms = sorted(r["rpm"] for r in run); modal = st.mode([round(x / 50) * 50 for x in rpms])
    lo, hi = rpms[0], rpms[-1]
    like = [r for r in run if abs(r["rpm"] - modal) <= modal * 0.04]
    if hi / lo > 1.2:
        out.append(f"SPEED VARIES {lo:.0f}-{hi:.0f} rpm. Velocity depends on speed, so trend below uses only days at about {modal} rpm ({len(like)} of {len(run)} days).")
    for p in sorted({r["point"] for r in run}):
        pr = [r for r in like if r["point"] == p]; ws = {}
        for r in pr: ws.setdefault(week(r), []).append(r)
        w = [(min(x["d"] for x in v), st.median(x["vel_rms_mm_s"] for x in v), st.median(x["kurtosis"] for x in v), st.median(x["env_pk_gE"] for x in v)) for _, v in sorted(ws.items())]
        if hi / lo > 1.2:
            out.append(f"LIKE-FOR-LIKE velocity {asset} {p} (week, mm/s): " + " ".join(f"{d:%m-%d}:{v:.2f}" for d, v, _, _ in w))
        # 3 kurtosis stage
        if w and max(k for _, _, k, _ in w) > 6:
            pk = max(w, key=lambda x: x[2]); last = w[-1]
            if last[2] < 0.75 * pk[2] and (last[3] >= 0.8 * max(e for *_, e in w) or last[1] >= 0.8 * max(v for _, v, _, _ in w)):
                out.append(f"LATE STAGE {asset} {p}: kurtosis fell from {pk[2]:.1f} (week of {pk[0]}) to {last[2]:.1f} while envelope and velocity stayed near their maximum. In advanced bearing damage impacts smear and kurtosis falls: this is not recovery.")
            first = next((d for d, _, k, _ in w if k > 4), None)
            if first: out.append(f"ONSET {asset} {p}: kurtosis first above 4 in the week of {first}.")
        # 4 step change
        pr.sort(key=lambda r: r["d"])
        for i in range(14, len(pr) - 7):
            before = st.median(r["vel_rms_mm_s"] for r in pr[i - 14:i]); after = st.median(r["vel_rms_mm_s"] for r in pr[i:i + 7])
            if before > 0 and after > 2 * before:
                day = next(r["d"] for r in pr[i:i + 7] if r["vel_rms_mm_s"] > 2 * before)
                wo = [f"{e['wo']} on {e['date']}: {e['text']}" for e in LOG if e["asset"] in (asset, "ALL") and abs((date.fromisoformat(e["date"]) - day).days) <= 3]
                out.append(f"STEP CHANGE {asset} {p}: velocity {before:.2f} -> {after:.2f} mm/s from {day}." + (f" Work order within 3 days: {'; '.join(wo)}" if wo else " No work order within 3 days.")); break
    # 5 bearing tones in waveforms
    for k, d in measured["waveforms"].items():
        if k.startswith(asset):
            for t in ("BPFO", "BPFI", "BSF"):
                s = d[f"env_snr_{t}_h1-3"]
                if min(s) > 8: out.append(f"BEARING TONE {k}: {t} and harmonics at {s} times the noise floor (noise is 1-4).")
    return out

if __name__ == "__main__":
    m = json.load(open("data/ljusback_measured.json"))
    for a in ("CWP-01", "CWP-02", "FAN-03", "BFP-04"): print("\n".join(flags("data/ljusback", a, m)), "\n")

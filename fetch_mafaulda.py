"""Fetch a small, fixed sample of the public MaFaulDa machinery-fault data (UFRJ, 50 kHz, 8 channels, 5 s per sequence).
Only the chosen CSVs are read out of the remote zips with HTTP range requests, so the ~9 GB archives are not downloaded.
Source: Signals, Multimedia and Telecommunications Lab, UFRJ (https://www02.smt.ufrj.br/~offshore/mfs/). Please cite them if you use the data.
usage: python fetch_mafaulda.py list | select | fetch"""
import io, json, re, sys, urllib.request, zipfile
from pathlib import Path
BASE = "https://www02.smt.ufrj.br/~offshore/mfs/database/mafaulda/"
ARCHIVES = ["normal", "imbalance", "horizontal-misalignment", "vertical-misalignment", "underhang"]
OUT = Path("data/raw/mafaulda"); PLAN = Path("data/mafaulda_files.json")

class HttpFile(io.RawIOBase):
    """Seekable read-only view of a remote file via Range requests."""
    def __init__(self, url):
        self.url, self.pos = url, 0
        self.size = int(urllib.request.urlopen(urllib.request.Request(url, method="HEAD")).headers["Content-Length"])
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.size + off}[whence]; return self.pos
    def readinto(self, b):
        n = min(len(b), self.size - self.pos)
        if n <= 0: return 0
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{self.pos + n - 1}"})
        data = urllib.request.urlopen(req, timeout=120).read(); b[:len(data)] = data; self.pos += len(data); return len(data)

def members(name):
    z = zipfile.ZipFile(io.BufferedReader(HttpFile(BASE + name + ".zip"), 1 << 20))
    return z, [i for i in z.infolist() if i.filename.endswith(".csv")]

GROUPS = {  # class -> list of groups; each group = (archive, folder prefix, split key), see CRITERIA-mafaulda.md
    "normal": [("normal", "normal/")],
    "imbalance": [("imbalance", "imbalance/")],
    "misalignment": [("horizontal-misalignment", "horizontal-misalignment/"), ("vertical-misalignment", "vertical-misalignment/")],
    "bearing_fault": [("underhang", "underhang/ball_fault/0g/"), ("underhang", "underhang/cage_fault/0g/"), ("underhang", "underhang/outer_race/0g/")],
}
N_DEV, N_TEST = 30, 25

def select(seed=20261220):
    """Split by condition (severity folder), not by file, so dev and test never share a severity. Normal and the bearing faults have one
    condition each, so they are split by alternating rotation speed (same physical state: a leak, stated in the criteria)."""
    import numpy as np
    rng = np.random.default_rng(seed); plan = json.load(open(PLAN)); sel = {"dev": {}, "test": {}}
    for cls, groups in GROUPS.items():
        pools = {"dev": [], "test": []}
        for arch, prefix in groups:
            files = [f[0] for f in plan[arch] if f[0].startswith(prefix)]
            conds = sorted({f.rsplit("/", 1)[0] for f in files}, key=lambda c: float(re.sub(r"[^0-9.]", "", c.split("/")[-1]) or 0))
            if len(conds) > 1:
                side = {c: ("dev" if i % 2 == 0 else "test") for i, c in enumerate(conds)}
                for f in files: pools[side[f.rsplit("/", 1)[0]]].append((arch, f))
            else:
                for i, f in enumerate(sorted(files, key=lambda f: float(f.rsplit("/", 1)[1][:-4]))): pools["dev" if i % 2 == 0 else "test"].append((arch, f))
        for part, n in (("dev", N_DEV), ("test", N_TEST)):
            by = {}
            for a, f in pools[part]: by.setdefault((a, f.split("/")[1] if cls in ("bearing_fault",) else a), []).append((a, f))
            lists = [[v[j] for j in rng.permutation(len(v))] for v in by.values()]
            pick = []
            while len(pick) < n and any(lists):
                for l in lists:
                    if l and len(pick) < n: pick.append(l.pop())
            sel[part][cls] = pick
    flat = {}
    for part in sel:
        for cls, pick in sel[part].items():
            for a, f in pick: flat.setdefault(a, []).append(f)
    json.dump({"seed": seed, "dev": {c: [f for _, f in v] for c, v in sel["dev"].items()}, "test": {c: [f for _, f in v] for c, v in sel["test"].items()},
               "fetch": flat}, open("data/mafaulda_selection.json", "w"), indent=0)
    print({p: {c: len(v) for c, v in sel[p].items()} for p in sel}, "files:", sum(len(v) for v in flat.values()))

if __name__ == "__main__":
    if sys.argv[1] == "select": select()
    elif sys.argv[1] == "list":
        plan = {}
        for a in ARCHIVES:
            _, m = members(a); plan[a] = [(i.filename, i.file_size, i.compress_size) for i in m]; print(a, len(m), "csv files")
        PLAN.write_text(json.dumps(plan, indent=0))
    else:
        from concurrent.futures import ThreadPoolExecutor
        sel = json.load(open("data/mafaulda_selection.json"))["fetch"]
        def work(job):
            a, names = job; z, _ = members(a)
            for n in names:
                p = OUT / n
                if not p.exists():
                    p.parent.mkdir(parents=True, exist_ok=True); tmp = p.with_suffix(".part"); tmp.write_bytes(z.read(n)); tmp.rename(p); print("fetched", n, flush=True)
        jobs = [(a, names[i::8]) for a, names in sel.items() for i in range(8) if names[i::8]]
        with ThreadPoolExecutor(12) as ex: list(ex.map(work, jobs))

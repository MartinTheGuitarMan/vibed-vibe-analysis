"""Download the public CWRU bearing data used by features.py (drive end, 12 kHz, 0.007 and 0.021 inch faults).
Source: Case Western Reserve University Bearing Data Center. Please cite them if you use the data."""
import urllib.request
from pathlib import Path
FILES = [97, 98, 99, 100, 105, 106, 107, 108, 118, 119, 120, 121, 130, 131, 132, 133, 209, 210, 211, 212, 222, 223, 224, 225, 234, 235, 236, 237]
out = Path("data/raw"); out.mkdir(parents=True, exist_ok=True)
for n in FILES:
    p = out / f"{n}.mat"
    if not p.exists():
        urllib.request.urlretrieve(f"https://engineering.case.edu/sites/default/files/{n}.mat", p); print("fetched", p)

"""Ljusback again, with the maintenance log removed."""
src = open("qwen_ljus.py").read()
for old, new in [('for seed in (1, 2, 3):', 'for seed in (1,):'),
                 ('results/ljusback.json', 'results/ljusback-blind.json'),
                 ('out.append("\\nMaintenance log:"); out += [f"{e[\'date\']} {e[\'asset\']}: {e[\'text\']}" for e in log]', 'pass'),
                 (', and the site maintenance log.', '.')]:
    assert src.count(old) == 1, old
    src = src.replace(old, new)
exec(compile(src, "qwen_ljus_blind", "exec"))

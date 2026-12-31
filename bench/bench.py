#!/usr/bin/env python3
"""Interleaved timing. Usage: bench.py LOG TREE ROUNDS name=binary..."""
import statistics, subprocess, sys, time
LOG, TREE, ROUNDS = sys.argv[1], sys.argv[2], int(sys.argv[3])
TOOLS = [a.split("=", 1) for a in sys.argv[4:]]
WORK = [
 ("log  literal 'fn '", ["-F", "fn ", LOG]), ("log  literal worker (dense)", ["-F", "worker", LOG]),
 ("log  regex fn worker_[0-9]+", ["fn worker_[0-9]+", LOG]), ("log  [a-z]{10,100}", ["[a-z]{10,100}", LOG]),
 ("log  no match", ["-F", "zzqqzz", LOG]),
 ("tree literal 'fn '", ["-F", "fn ", TREE]), ("tree -l fn", ["-l", "fn", TREE]), ("tree -c fn", ["-c", "fn", TREE]),
 (r"tree fn [a-z_]+\(", [r"fn [a-z_]+\(", TREE]), ("tree [a-z]{10,100}", ["[a-z]{10,100}", TREE]),
 ("tree --files", ["--files", TREE]), ("tree no match", ["-F", "zzqqzz", TREE]),
]
print(f"{'median ms':30s}" + "".join(f"{n:>10s}" for n, _ in TOOLS))
for name, args in WORK:
    t = {n: [] for n, _ in TOOLS}
    for r in range(ROUNDS + 1):
        for n, b in TOOLS[r % len(TOOLS):] + TOOLS[:r % len(TOOLS)]:
            extra = ["-nH", "--no-heading"] if n in ("rg", "bgrep") and "--files" not in args and "-l" not in args else []
            t0 = time.perf_counter()
            subprocess.run([b, *extra, *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
            if r: t[n].append((time.perf_counter() - t0) * 1000)
    print(f"{name:30s}" + "".join(f"{statistics.median(t[n]):10.1f}" for n, _ in TOOLS), flush=True)

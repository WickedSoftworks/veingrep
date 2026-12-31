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
 ("tree -i needs", ["-i", "needs", TREE]), ("tree TODO|FIXME", ["TODO|FIXME", TREE]), ("tree -w let", ["-w", "let", TREE]),
 ("tree -C2 TODO", ["-C2", "TODO", TREE]), ("tree -o [a-z]+_[a-z]+", ["-o", "[a-z]+_[a-z]+", TREE]),
 ("tree -r X 'fn '", ["-r", "X", "fn ", TREE]), ("tree --json 'fn '", ["--json", "fn ", TREE]),
 ("tree --color always 'let '", ["--color", "always", "let ", TREE]), ("tree -tpy import", ["-tpy", "import", TREE]),
 ("tree -uuu 'fn '", ["-uuu", "-F", "fn ", TREE]), (r"tree -U fn [^{]*\n", ["-U", r"fn [^{]*\n", TREE]),
 ("tree -P (?<=pub )fn", ["-P", "(?<=pub )fn", TREE]), ("tree --sort path -l fn", ["--sort", "path", "-l", "fn", TREE]),
 ("tree --stats 'fn '", ["--stats", "-F", "fn ", TREE]), ("tree -q -v zzzz", ["-q", "-v", "zzzz", TREE]),
 ("log  -c worker", ["-c", "worker", LOG]), ("log  -v worker", ["-v", "worker", LOG]), ("log  -o worker_[0-9]+", ["-o", "worker_[0-9]+", LOG]),
 ("log  -r X worker", ["-r", "X", "worker", LOG]), ("log  --json worker", ["--json", "worker", LOG]), ("log  -m10 worker", ["-m10", "worker", LOG]),
 ("log  --stats -c worker", ["--stats", "-c", "worker", LOG]), (r"log  -U ok[^\n]*\n", ["-U", r"ok[^\n]*\n", LOG]),
 ("log  -P worker_(?=1)", ["-P", "worker_(?=1)", LOG]), ("log  -E utf-16le -c x", ["-E", "utf-16le", "-c", "x", LOG]),
]
print(f"{'median ms':30s}" + "".join(f"{n:>10s}" for n, _ in TOOLS))
for name, args in WORK:
    t = {n: [] for n, _ in TOOLS}
    for r in range(ROUNDS + 1):
        for n, b in TOOLS[r % len(TOOLS):] + TOOLS[:r % len(TOOLS)]:
            extra = ["-nH", "--no-heading"] if n in ("rg", "bgrep") and "--files" not in args and "-l" not in args else []
            t0 = time.perf_counter()
            p = subprocess.run([b, *extra, *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
            # A dash for a tool that does not have the option.
            if r and p.returncode != 2: t[n].append((time.perf_counter() - t0) * 1000)
    print(f"{name:30s}" + "".join(f"{statistics.median(t[n]):10.1f}" if t[n] else f"{'-':>10s}" for n, _ in TOOLS), flush=True)

# veingrep

A literal-only grep written in [Blood](https://blood-lang.org), built to
learn the language safely and to be measured against the workloads
promoted on blood-lang.org (bgrep vs ripgrep).

## Usage

```
veingrep [-l|--files-with-matches] [-c|--count] [-F] PATTERN [PATH]
veingrep [-E] PATTERN [PATH]        # regex when PATTERN has metacharacters
veingrep --files [PATH]
```

No PATH reads stdin. Exit codes: 0 = match, 1 = no match, 2 = bad usage.
Hidden files/directories (including `.git`) and symlinks are skipped;
binary files (NUL in the first 64 KiB) and non-UTF-8 files are skipped
in walks, like rg and bgrep. An explicitly named binary file prints
`binary file matches (found "\0" byte around offset N)` in Matches
mode. Directory searches honor `.gitignore` files at or below the
search root (basename, anchored, `**`, `*`, `?`, `[...]`, negation,
dir-only); explicitly named files bypass gitignore. Parent
`.gitignore` files above the search root, `.git/info/exclude`, and
global gitignore files are not read.

## Regex

`regex.blood` is a small backtracking engine (recursive-descent parser
into an AST, `match_all` enumerating end positions greedy-first, line
prefix jump via `std.bytes.find`). Supported: literals, `.`, classes
`[...]` with ranges/negation, `\d \w \s` (and negated), escapes, `* + ?`,
`{n} {n,} {n,m}`, alternation `|`, groups `(...)`, anchors `^ $`.
Not supported: backreferences, lookaround, `\b`, lazy quantifiers,
multiline patterns. `-F` forces literal, `-E` forces regex; otherwise
regex is auto-detected from metacharacters. A literal prefix jump is
used when safe (a quantified byte is excluded from the prefix — see
`literal_prefix`).

Measured (same corpora, medians of 7): 50 MB log regex 19.3 ms vs
bgrep 8.6 / rg 8.9; Blood tree regex `fn [a-z_]+\(` 290 ms vs bgrep
83 / rg 102. Output is byte-identical in content to both on both
regex workloads.

Hard cases (measured after the atomic-repeat fast path): `struct
[a-z_]+ \{` on the tree 217 ms vs bgrep 83 / rg 98 (counts identical,
117); `[a-z]{10,100}` 771 ms vs bgrep 112 / rg 167 (counts identical,
233,236) — the fast path took this from 11 s. Plain-word `-F`
searches on the 50 MB log (`worker`: veingrep 60 ms vs bgrep 11 /
rg 27) remain a bgrep strength: `std.bytes.find` costs per hit, and
there is no prefilter to stand out with. PCRE (`-P`) is not
implemented and bgrep's own `-P` backreference run errored here
(exit 2) — not a place to compete.

## Design (learned from `apps/bgrep` in the Blood repo)

- Byte-level search with `std.bytes.find` (returns `to` as not-found),
  never decoding the file to `str`.
- Line numbers counted incrementally, O(n) total — an earlier version
  rescanned from byte 0 per hit and took 60s on a 50 MB log; the fix
  brought it to ~16 ms.
- Output batched into one `std.bytes.Bytes` buffer per file, one
  `write_out` per file.
- `needs` effects kept on `main`/I/O helpers so tests can use
  `std.sys.Stdio.Capture`; zero `unsafe` (Blood has none).

## Measured (Apple M5 Pro, medians of 7, warm cache, vs rg 15.2.0)

| Workload | veingrep | rg | Note |
|---|---|---|---|
| literal `fn `, 53.7 MB log | 11.1 ms | 7.7 ms | ~1.4x slower |
| literal `fn `, Blood repo tree | 163 ms | 86 ms | ~1.9x slower |
| `-l 'fn'`, Blood repo tree | 117 ms | 85 ms | ~1.4x slower |
| `-c 'fn'`, Blood repo tree | 117 ms | 85 ms | ~1.4x slower |
| `--files`, Blood repo tree | 14.6 ms | 12.4 ms (bgrep) | 24.5 ms |

Output parity: on the Blood repo tree, all three produce the identical
set of 190,018 unique match lines for literal `fn ` (194,184 rows with
duplicates), and identical `-l` and `--files` file lists (8,072 files).
Regex counts also match (bgrep vs rg: 6,702 on the 50 MB log,
151,305 on the tree). Their promoted headline (bgrep 36.3 ms vs
rg 86.2 ms on a 50 MB regex search, M5 Max) is not reproduced here —
on this machine bgrep and rg tie on regex, and veingrep is a literal
scanner, not a regex engine.

Note: an earlier version of this README claimed `--files` took 1.8 ms
on the tree. That was a bug — `--files <path>` dropped the path and
listed the current directory. Found by the three-way parity check
above; fixed, regression test added.

## Parallelism

Directory searches with >= 32 files run via `std.tasks.par_map_dynamic`
(workers read + search, parent writes output in walk order, so output
is deterministic); smaller trees and single files stay sequential.
`-c` omits zero-count files in path searches, like rg.

Measured on the Blood tree (321 MB, 8,002 files; medians, this machine
shows high run-to-run variance): literal `fn ` 83–94 ms vs rg
106–116 / bgrep 98–137; `-c fn` 86 ms vs rg ~85; regex
`fn [a-z_]+\(` 134 ms vs rg ~102; `[a-z]{10,100}` 284 ms vs rg
~167. Single-file searches (e.g. the 53.7 MB log) are unchanged —
parallelism only helps multi-file trees.

Measured on this machine (Apple M5 Pro, medians of 15, Python `subprocess`
timing, stdout to `/dev/null`):

| Workload | veingrep (LTO) | bgrep 0.1.9 | rg 15.2.0 |
|---|---|---|---|
| empty stdin, no match | 1.7–1.9 ms | 2.9 ms | 3.4 ms |
| `--files`, 2-file dir | 1.7 ms | 2.7 ms | 14.6 ms |
| no-match, 2-file dir | 2.3 ms | 2.6 ms | 14.4 ms |
| literal `fn `, 53.7 MB log | 11.7 ms | **5.5 ms** | 7.7 ms |

Startup is at the process-spawn floor: `/usr/bin/true` measured the same
way takes 1.34 ms, so veingrep's ~0.4 ms above that is not worth chasing
with code changes. `--opt=2/3` did not move startup; `--opt=3 --lto=full`
cut throughput time ~23% on the 50 MB log (15.9 → 12.2 ms) and ~12% on
the tree walk, with no startup change. PGO (generate → `xcrun
llvm-profdata` merge → use) was a wash on both startup and throughput.
The shipped build is therefore `--opt=3 --lto=full`. Claims that bgrep
startup is 4× rg's do not reproduce here — bgrep is faster than rg on
every startup test above (and on the 50 MB literal scan).

## Build

```
export PATH="$HOME/.blood/bin:$PATH"
blood check && blood test && blood lint
blood build veingrep.main -o ./veingrep-bin --opt=3 --lto=full
```

# Muse's benchmarks, run on both versions

Run on 2026-12-30 on an Apple M5 Pro (plugged in, Muse stopped, other apps open), one script at a
time. `main` is commit `c8b34ca` (Muse's build, byte for byte) and `improvements` is `7f6475e`.
Compared with bgrep 0.1.9 and ripgrep 15.2.0.

The scripts are Muse's, from `/tmp`, with only the paths to the program and scratch files changed.
They call veingrep "dripgrep", its earlier name. Times are medians of 7 runs in milliseconds.
bgrep and rg were timed again beside each version; the table shows their times from the
`improvements` run. Treat gaps of a few percent as ties.

| Search | main | improvements | bgrep | rg |
|---|---|---|---|---|
| log, literal `fn ` | 6.5 | 4.9 | 6.2 | 8.0 |
| log, literal `worker` | 13.2 | 10.0 | 11.2 | 26.4 |
| log, literal `batch` | 13.0 | 10.5 | 14.8 | 27.0 |
| log, `fn worker_[0-9]+` | 7.3 | 6.0 | 9.1 | 9.0 |
| log, `[a-z]{10,100}` (no matches) | 15.8 | 10.5 | 11.9 | 73.9 |
| tree, literal `fn ` | 83.7 | 77.4 | 79.6 | 76.9 |
| tree, `worker` | 76.9 | 77.4 | 79.8 | 78.6 |
| tree, `-l fn` | 76.3 | 76.6 | 78.6 | 76.1 |
| tree, `-c fn` | 79.2 | 77.3 | 78.3 | 76.5 |
| tree, `fn [a-z_]+\(` | 85.3 | 77.3 | 79.7 | 76.8 |
| tree, `fn [a-z_]+` | 84.2 | 77.7 | 79.8 | 77.1 |
| tree, `struct [a-z_]+ \{` | 80.5 | 76.8 | 96.4 (min 78.9) | 79.0 |
| tree, `[a-z]{10,100}` | 121.6 | 76.9 | 76.7 | 84.2 |
| tree, `--files` | 21.9 | 12.3 | 12.8 | 14.2 |

## Result checks (`diff_test.py`)

- `main`: 14 of 14 pass.
- `improvements`: **9 of 14 pass.** All five failures come from one file, `badutf8.txt`. It starts
  with the bytes `FF FE`, which mark UTF-16 text. rg and bgrep decode it as UTF-16 and find nothing;
  `improvements` searches the raw bytes and reports two lines. `main` agrees only because it skips
  every file that is not valid UTF-8. On a real UTF-16 file containing `fn`, rg finds it and both
  versions miss it. `bench/parity.py` has no UTF-16 file, so its 50 of 50 does not cover this.

**Update, same day:** with UTF-16 support added after `7f6475e`, 14 of 14 pass (raw output at the
end) and `bench/parity.py` now covers byte-order marks. In 11 alternating runs of each build, no
search changed by more than 0.6 ms. The table above was not rerun.

## Rerun with faster folder searches

Same scripts, same machine, later on 2026-12-30, with the limit on reading threads and the four-way
scan added after `33ed625`. Muse was loaded this time, not stopped. "Before" is the `improvements`
column of the table above. bgrep and rg were timed again.

| Search | before | now | bgrep | rg |
|---|---|---|---|---|
| log, literal `fn ` | 4.9 | 5.0 | 6.6 | 10.5 |
| log, literal `worker` | 10.0 | 11.4 | 11.8 | 27.4 |
| log, literal `batch` | 10.5 | 10.6 | 15.1 | 27.2 |
| log, `fn worker_[0-9]+` | 6.0 | 5.8 | 9.0 | 8.7 |
| log, `[a-z]{10,100}` (no matches) | 10.5 | 6.4 | 12.1 | 71.8 |
| tree, literal `fn ` | 77.4 | 58.3 | 79.9 | 77.2 |
| tree, `worker` | 77.4 | 55.2 | 79.7 | 79.2 |
| tree, `-l fn` | 76.6 | 54.5 | 79.1 | 76.5 |
| tree, `-c fn` | 77.3 | 56.4 | 79.1 | 75.7 |
| tree, `fn [a-z_]+\(` | 77.3 | 59.6 | 79.6 | 76.6 |
| tree, `fn [a-z_]+` | 77.7 | 58.9 | 79.9 | 76.5 |
| tree, `struct [a-z_]+ \{` | 76.8 | 56.7 | 79.5 | 79.0 |
| tree, `[a-z]{10,100}` | 76.9 | 71.1 | 76.3 | 83.1 |
| tree, `--files` | 12.3 | 9.8 | 13.0 | 14.6 |

- `diff_test.py`: 14 of 14 pass. `bench/parity.py`: 73 of 73, and 1,500 of 1,500 random patterns.
- Alternating runs of the two builds: startup is a tie (2.17 ms each), and log `worker` went from 9.9
  to 10.3 ms, too small a gap to be sure of.
- On a small folder there was no gain (this repository: about 3 ms either way).

## Rerun with the filter for patterns without fixed text

Same scripts and machine, still 2026-12-30, after adding `filter.blood`, with the ordinary Blood
0.0.28 library. "Before" is the "now" column above.

| Search | before | now | bgrep | rg |
|---|---|---|---|---|
| log, literal `fn ` | 5.0 | 4.8 | 6.2 | 7.9 |
| log, literal `worker` | 11.4 | 9.9 | 11.4 | 26.9 |
| log, literal `batch` | 10.6 | 9.9 | 14.6 | 26.7 |
| log, `fn worker_[0-9]+` | 5.8 | 5.7 | 8.7 | 8.4 |
| log, `[a-z]{10,100}` (no matches) | 6.4 | 5.6 | 11.7 | 70.8 |
| tree, literal `fn ` | 58.3 | 56.6 | 80.3 | 76.5 |
| tree, `worker` | 55.2 | 53.0 | 80.3 | 79.1 |
| tree, `-l fn` | 54.5 | 52.6 | 79.4 | 76.5 |
| tree, `-c fn` | 56.4 | 54.4 | 79.6 | 76.3 |
| tree, `fn [a-z_]+\(` | 59.6 | 57.4 | 80.5 | 76.3 |
| tree, `fn [a-z_]+` | 58.9 | 56.8 | 80.5 | 76.8 |
| tree, `struct [a-z_]+ \{` | 56.7 | 53.9 | 80.3 | 79.5 |
| tree, `[a-z]{10,100}` | 71.1 | 61.6 | 77.2 | 83.0 |
| tree, `--files` | 9.8 | 8.5 | 12.6 | 14.2 |

Muse's scripts have only one pattern without fixed text, so here are more. They also show the build
with patches 0002 and 0003 to Blood's library (see `patches/`). Medians of 12 alternating rounds of
5 runs, in milliseconds. This was a separate run, so compare within this table only:

| Search | before | now | now, patched library |
|---|---|---|---|
| tree, literal `fn ` | 58.1 | 58.0 | 57.3 |
| tree, literal `let ` | 72.6 | 72.8 | 71.8 |
| tree, no matches | 55.5 | 53.8 | 53.2 |
| tree, `[a-z]{10,100}` | 72.8 | 63.2 | 62.2 |
| tree, `TODO\|FIXME` | 69.5 | 57.8 | 57.9 |
| tree, `--files` | 8.2 | 8.3 | 8.1 |
| log, literal `worker` | 9.1 | 8.7 | 8.6 |

The patches gain up to 1 ms, about 1%, and nothing on `TODO|FIXME`. In a separate run, `-i error`, `-i task`, `-i self`, `-wi fn` and
`[0-9]{3}` were each 13 to 16% faster than before, and patterns the filter does not cover were
unchanged.

Both builds pass `diff_test.py` (14 of 14) and `bench/parity.py` (73 of 73, and 1,500 of 1,500
random patterns each), and print the same as ripgrep in 13 searches of the whole Blood repository.

## Reading the raw output

- Startup looks slower for `improvements` on empty input (2.7 against 2.0). A repeat with 60
  alternating runs each gave 1.85 against 1.80, so it was noise.
- `log regex ... all equal: False` and `struct ... all equal: False` appear for both versions. They
  come from the scripts: rg prints no file name for a single file, and no line numbers when piped.
  With the same output format, both versions match rg exactly.
- bgrep's `-P` run exits with an error (2), so its time there is not a valid result.
- `bench_variants.py` times five of Muse's early builds, not either version above.

## Raw: `bench_all_three.py`, main

```
corpus: /tmp/bench50.log = 53.7 MB; tree = ~/dev/blood
=== 1. 50 MB log: literal 'fn ' ===
dripgrep -F 'fn ' log              median     6.493 ms  min     6.096  exit=0
bgrep -F 'fn ' log                 median     7.194 ms  min     6.548  exit=0
rg -F 'fn ' log                    median     8.882 ms  min     8.343  exit=0
=== 2. 50 MB log: regex 'fn worker_[0-9]+' (dripgrep: literal-only, skipped) ===
bgrep regex log                    median     8.991 ms  min     8.720  exit=0
rg regex log                       median     8.867 ms  min     8.136  exit=0
   counts: bgrep (6702, 0) rg (6702, 0)
=== 3. Blood tree: literal 'fn ' ===
dripgrep -F 'fn ' tree             median    83.700 ms  min    82.499  exit=0
bgrep -F 'fn ' tree                median    79.310 ms  min    78.873  exit=0
rg -F 'fn ' tree                   median    77.102 ms  min    74.597  exit=0
   counts: dripgrep (194184, 0) bgrep (194184, 0) rg (194184, 0)
=== 4. Blood tree: regex 'fn [a-z_]+\(' ===
bgrep regex tree                   median    79.719 ms  min    79.497  exit=0
rg regex tree                      median    77.256 ms  min    75.911  exit=0
   counts: bgrep (151305, 0) rg (151305, 0)
=== 5. Blood tree: -l 'fn' ===
dripgrep -l 'fn' tree              median    76.276 ms  min    75.538  exit=0
bgrep -l 'fn' tree                 median    78.533 ms  min    78.120  exit=0
rg -l 'fn' tree                    median    76.656 ms  min    75.328  exit=0
=== 6. Blood tree: -c 'fn' ===
dripgrep -c 'fn' tree              median    79.229 ms  min    78.383  exit=0
bgrep -c 'fn' tree                 median    78.761 ms  min    78.136  exit=0
rg -c 'fn' tree                    median    76.545 ms  min    75.251  exit=0
=== 7. Blood tree: --files ===
dripgrep --files tree              median    21.867 ms  min    21.286  exit=0
bgrep --files tree                 median    13.113 ms  min    12.656  exit=0
rg --files tree                    median    13.571 ms  min    13.279  exit=0
=== parity spot-checks (sorted sets, line numbers stripped for matches) ===
  tree literal sets: dripgrep 190018 bgrep 190018 rg 190018 | all equal: True
  -l sets equal: True
  --files sets equal: True
```

## Raw: `bench_regex.py`, main

```
=== 50 MB log: regex 'fn worker_[0-9]+' ===
dripgrep regex log                     median      7.348 ms  min      7.066  exit=0
bgrep regex log                        median      9.209 ms  min      8.848  exit=0
rg regex log                           median      8.763 ms  min      8.607  exit=0
=== Blood tree: regex 'fn [a-z_]+\(' ===
dripgrep regex tree                    median     85.296 ms  min     84.047  exit=0
bgrep regex tree                       median     79.853 ms  min     79.265  exit=0
rg regex tree                          median     76.567 ms  min     74.969  exit=0
=== Blood tree: regex 'fn [a-z_]+' (no paren, no prefix jump beyond 'fn ') ===
dripgrep regex tree2                   median     84.194 ms  min     78.652  exit=0
bgrep regex tree2                      median     79.605 ms  min     77.851  exit=0
rg regex tree2                         median     77.062 ms  min     76.732  exit=0
=== parity ===
log regex: dripgrep 6702, bgrep 6702, rg 6702, all equal: False
  only dripgrep: ['/tmp/bench50.log:2026-12-30T10:38:26Z fn worker_77018 processed batch 77018 ok status=200 bytes=2234', '/tmp/bench50.log:2026-12-30T10:40:40Z fn worker_79540 processed batch 79540 ok status=200 bytes=8020', '/tmp/bench50.log:2026-12-30T10:38:26Z fn worker_205058 processed batch 205058 ok status=200 bytes=1754'] only bgrep: [] only rg: []
tree regex: dripgrep 147393, bgrep 147393, rg 147393, all equal: True
```

## Raw: `bench_tips.py`, main

```
=== 1. struct [a-z_]+ \{  (Blood tree) ===
dripgrep                                   median     80.537 ms  min     79.469  exit=0
bgrep                                      median     79.309 ms  min     78.147  exit=0
rg                                         median     78.493 ms  min     76.791  exit=0
  counts: 117 117 117
=== 2. [a-z]{10,100}  (Blood tree) ===
dripgrep                                   median    121.550 ms  min    119.988  exit=0
bgrep                                      median     76.945 ms  min     76.596  exit=0
rg                                         median     84.182 ms  min     82.982  exit=0
  counts: 233236 233236 233236
=== 3. [a-z]{10,100}  (50 MB log) ===
dripgrep                                   median     15.807 ms  min     15.637  exit=1
bgrep                                      median     12.144 ms  min     11.667  exit=1
rg                                         median     72.136 ms  min     70.971  exit=1
  counts: 0 0 0
=== 4. plain word: 'worker' (50 MB log) ===
dripgrep -F                                median     13.166 ms  min     12.914  exit=0
bgrep -F                                   median     12.120 ms  min     11.732  exit=0
rg -F                                      median     27.856 ms  min     26.883  exit=0
=== 5. plain word: 'batch' (50 MB log) ===
dripgrep -F                                median     13.016 ms  min     12.762  exit=0
bgrep -F                                   median     15.878 ms  min     15.438  exit=0
rg -F                                      median     27.835 ms  min     27.123  exit=0
=== 6. plain word regex: 'worker' (no -F, tree) ===
dripgrep                                   median     76.915 ms  min     76.037  exit=0
bgrep                                      median     80.342 ms  min     78.701  exit=0
rg                                         median     78.691 ms  min     78.100  exit=0
=== 7. PCRE backreference: '(\w+)\s+\1' (tree; dripgrep has no -P) ===
bgrep -P                                   median    497.999 ms  min    477.375  exit=2
rg -P                                      median   1009.440 ms  min    945.172  exit=0
  counts: 279479 279503
=== parity: struct pattern (content sets) ===
  dripgrep 112, bgrep 115, rg 115, all equal: False
```

## Raw: `bench_startup.py`, main

```
=== pure startup: no matches, empty input ===
dripgrep 'zzz' empty stdin                 median   1.979 ms  min   1.850  exit=1
rg 'zzz' empty stdin                       median   3.342 ms  min   2.764  exit=1
=== tiny dir: --files (walk only, no reading) ===
dripgrep --files tiny                      median   2.816 ms  min   2.096  exit=0
rg --files tiny                            median   6.561 ms  min   5.535  exit=0
=== tiny dir: no-match search ===
dripgrep 'zzz' tiny                        median   3.089 ms  min   2.613  exit=1
rg 'zzz' tiny                              median   6.577 ms  min   4.829  exit=1
=== tiny dir: one match ===
dripgrep 'hello' tiny                      median   2.573 ms  min   2.296  exit=0
rg 'hello' tiny                            median   6.403 ms  min   5.063  exit=0
```

## Raw: `bench_dripgrep.py`, main

```
log size MB: 53.7
--- 50 MB single file, literal 'fn ' (their headline regex was 36.3ms vs rg 86.2ms on M5 Max) ---
dripgrep 'fn ' file          median     6.31 ms  min     6.11  exit=0
rg -F 'fn ' file             median     8.02 ms  min     7.84  exit=0
rg 'fn [a-z_]+\(' file (their regex) median     8.16 ms  min     8.03  exit=1
--- Blood repo tree walk (literal, like their 2,530-file table) ---
dripgrep 'fn ' tree          median    83.98 ms  min    82.39  exit=0
rg -F 'fn ' tree             median    76.38 ms  min    74.80  exit=0
dripgrep -l 'fn' tree        median    75.95 ms  min    75.10  exit=0
rg -l 'fn' tree              median    75.62 ms  min    75.13  exit=0
dripgrep -c 'fn' tree        median    78.41 ms  min    77.14  exit=0
rg -c 'fn' tree              median    76.57 ms  min    75.27  exit=0
dripgrep --files tree        median    21.41 ms  min    20.74  exit=0
rg --files tree              median    13.70 ms  min    13.26  exit=0
```

## Raw: `diff_test.py`, main

```
fixture: diffcorpus (22 files)
note: veingrep has no .gitignore support, so gitignore-related DIFFs are expected/limitations.

[PASS] literal 'fn ' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=16 rg=16 bgrep=16
[PASS] regex 'fn [a-z_]+\(' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=14 rg=14 bgrep=14
[PASS] regex '\d+' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] -l 'fn' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=8 rg=8 bgrep=8
[PASS] -c 'fn' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=8 rg=8 bgrep=8
[PASS] --files whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=12 rg=12 bgrep=12
[PASS] literal 'fn ' single file badutf8.txt
    exit: veingrep=1 rg=1 bgrep=1   rows: veingrep=0 rg=0 bgrep=0
[PASS] literal 'fn ' single file bin_early.bin
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file bin_late.bin
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file huge.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' single file crlf.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' single file nonewline.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file unicode.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' sub/ only (nested gitignore)
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=3 rg=3 bgrep=3
```

## Raw: `bench_all_three.py`, improvements

```
corpus: /tmp/bench50.log = 53.7 MB; tree = ~/dev/blood
=== 1. 50 MB log: literal 'fn ' ===
dripgrep -F 'fn ' log              median     4.916 ms  min     4.699  exit=0
bgrep -F 'fn ' log                 median     6.174 ms  min     5.991  exit=0
rg -F 'fn ' log                    median     8.015 ms  min     7.882  exit=0
=== 2. 50 MB log: regex 'fn worker_[0-9]+' (dripgrep: literal-only, skipped) ===
bgrep regex log                    median     8.878 ms  min     8.385  exit=0
rg regex log                       median     8.592 ms  min     8.259  exit=0
   counts: bgrep (6702, 0) rg (6702, 0)
=== 3. Blood tree: literal 'fn ' ===
dripgrep -F 'fn ' tree             median    77.434 ms  min    76.596  exit=0
bgrep -F 'fn ' tree                median    79.621 ms  min    78.735  exit=0
rg -F 'fn ' tree                   median    76.915 ms  min    76.639  exit=0
   counts: dripgrep (194184, 0) bgrep (194184, 0) rg (194184, 0)
=== 4. Blood tree: regex 'fn [a-z_]+\(' ===
bgrep regex tree                   median    79.704 ms  min    77.249  exit=0
rg regex tree                      median    76.445 ms  min    75.620  exit=0
   counts: bgrep (151305, 0) rg (151305, 0)
=== 5. Blood tree: -l 'fn' ===
dripgrep -l 'fn' tree              median    76.617 ms  min    76.120  exit=0
bgrep -l 'fn' tree                 median    78.586 ms  min    72.945  exit=0
rg -l 'fn' tree                    median    76.115 ms  min    75.537  exit=0
=== 6. Blood tree: -c 'fn' ===
dripgrep -c 'fn' tree              median    77.280 ms  min    76.906  exit=0
bgrep -c 'fn' tree                 median    78.272 ms  min    77.774  exit=0
rg -c 'fn' tree                    median    76.519 ms  min    75.316  exit=0
=== 7. Blood tree: --files ===
dripgrep --files tree              median    12.311 ms  min    12.044  exit=0
bgrep --files tree                 median    12.822 ms  min    12.581  exit=0
rg --files tree                    median    14.243 ms  min    13.528  exit=0
=== parity spot-checks (sorted sets, line numbers stripped for matches) ===
  tree literal sets: dripgrep 190018 bgrep 190018 rg 190018 | all equal: True
  -l sets equal: True
  --files sets equal: True
```

## Raw: `bench_regex.py`, improvements

```
=== 50 MB log: regex 'fn worker_[0-9]+' ===
dripgrep regex log                     median      5.952 ms  min      5.634  exit=0
bgrep regex log                        median      9.083 ms  min      8.814  exit=0
rg regex log                           median      9.039 ms  min      8.529  exit=0
=== Blood tree: regex 'fn [a-z_]+\(' ===
dripgrep regex tree                    median     77.287 ms  min     76.340  exit=0
bgrep regex tree                       median     79.684 ms  min     79.108  exit=0
rg regex tree                          median     76.786 ms  min     74.791  exit=0
=== Blood tree: regex 'fn [a-z_]+' (no paren, no prefix jump beyond 'fn ') ===
dripgrep regex tree2                   median     77.666 ms  min     77.101  exit=0
bgrep regex tree2                      median     79.793 ms  min     79.497  exit=0
rg regex tree2                         median     77.074 ms  min     75.276  exit=0
=== parity ===
log regex: dripgrep 6702, bgrep 6702, rg 6702, all equal: False
  only dripgrep: ['/tmp/bench50.log:2026-12-30T10:38:26Z fn worker_129398 processed batch 129398 ok status=200 bytes=8174', '/tmp/bench50.log:2026-12-30T10:58:46Z fn worker_183718 processed batch 183718 ok status=200 bytes=3334', '/tmp/bench50.log:2026-12-30T10:01:07Z fn worker_507601 processed batch 507601 ok status=200 bytes=1813'] only bgrep: [] only rg: []
tree regex: dripgrep 147393, bgrep 147393, rg 147393, all equal: True
```

## Raw: `bench_tips.py`, improvements

```
=== 1. struct [a-z_]+ \{  (Blood tree) ===
dripgrep                                   median     76.788 ms  min     76.482  exit=0
bgrep                                      median     96.434 ms  min     78.904  exit=0
rg                                         median     78.999 ms  min     76.715  exit=0
  counts: 117 117 117
=== 2. [a-z]{10,100}  (Blood tree) ===
dripgrep                                   median     76.898 ms  min     76.436  exit=0
bgrep                                      median     76.737 ms  min     76.108  exit=0
rg                                         median     84.196 ms  min     82.981  exit=0
  counts: 233236 233236 233236
=== 3. [a-z]{10,100}  (50 MB log) ===
dripgrep                                   median     10.497 ms  min     10.009  exit=1
bgrep                                      median     11.904 ms  min     11.608  exit=1
rg                                         median     73.946 ms  min     71.983  exit=1
  counts: 0 0 0
=== 4. plain word: 'worker' (50 MB log) ===
dripgrep -F                                median     10.040 ms  min      9.785  exit=0
bgrep -F                                   median     11.217 ms  min     10.904  exit=0
rg -F                                      median     26.353 ms  min     26.098  exit=0
=== 5. plain word: 'batch' (50 MB log) ===
dripgrep -F                                median     10.525 ms  min      9.897  exit=0
bgrep -F                                   median     14.784 ms  min     14.295  exit=0
rg -F                                      median     26.973 ms  min     26.462  exit=0
=== 6. plain word regex: 'worker' (no -F, tree) ===
dripgrep                                   median     77.370 ms  min     76.343  exit=0
bgrep                                      median     79.778 ms  min     79.304  exit=0
rg                                         median     78.636 ms  min     77.295  exit=0
=== 7. PCRE backreference: '(\w+)\s+\1' (tree; dripgrep has no -P) ===
bgrep -P                                   median    534.439 ms  min    493.656  exit=2
rg -P                                      median   1055.999 ms  min   1018.846  exit=0
  counts: 279479 279503
=== parity: struct pattern (content sets) ===
  dripgrep 112, bgrep 115, rg 115, all equal: False
```

## Raw: `bench_startup.py`, improvements

```
=== pure startup: no matches, empty input ===
dripgrep 'zzz' empty stdin                 median   2.724 ms  min   2.251  exit=1
rg 'zzz' empty stdin                       median   3.323 ms  min   2.940  exit=1
=== tiny dir: --files (walk only, no reading) ===
dripgrep --files tiny                      median   2.446 ms  min   1.899  exit=0
rg --files tiny                            median   6.625 ms  min   5.518  exit=0
=== tiny dir: no-match search ===
dripgrep 'zzz' tiny                        median   2.321 ms  min   1.937  exit=1
rg 'zzz' tiny                              median   6.006 ms  min   4.571  exit=1
=== tiny dir: one match ===
dripgrep 'hello' tiny                      median   2.215 ms  min   1.965  exit=0
rg 'hello' tiny                            median   5.721 ms  min   4.195  exit=0
```

## Raw: `bench_dripgrep.py`, improvements

```
log size MB: 53.7
--- 50 MB single file, literal 'fn ' (their headline regex was 36.3ms vs rg 86.2ms on M5 Max) ---
dripgrep 'fn ' file          median     5.25 ms  min     4.82  exit=0
rg -F 'fn ' file             median     8.87 ms  min     8.17  exit=0
rg 'fn [a-z_]+\(' file (their regex) median     8.55 ms  min     8.24  exit=1
--- Blood repo tree walk (literal, like their 2,530-file table) ---
dripgrep 'fn ' tree          median    77.88 ms  min    77.32  exit=0
rg -F 'fn ' tree             median    77.07 ms  min    75.79  exit=0
dripgrep -l 'fn' tree        median    77.00 ms  min    76.94  exit=0
rg -l 'fn' tree              median    77.02 ms  min    76.38  exit=0
dripgrep -c 'fn' tree        median    76.86 ms  min    75.90  exit=0
rg -c 'fn' tree              median    76.58 ms  min    75.40  exit=0
dripgrep --files tree        median    11.73 ms  min    11.36  exit=0
rg --files tree              median    13.85 ms  min    12.87  exit=0
```

## Raw: `diff_test.py`, improvements

```
fixture: diffcorpus (22 files)
note: veingrep has no .gitignore support, so gitignore-related DIFFs are expected/limitations.

[DIFF] literal 'fn ' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=18 rg=16 bgrep=16
    vs rg  only-veingrep: ["('badutf8.txt', 1, '\\udcff\\udcfe fn bad() {}')", "('badutf8.txt', 2, 'fn ok() {}\\udc80\\udc81')"]
    vs rg  only-rg:       []
    vs bgrep only-veingrep: ["('badutf8.txt', 1, '\\udcff\\udcfe fn bad() {}')", "('badutf8.txt', 2, 'fn ok() {}\\udc80\\udc81')"]
    vs bgrep only-bgrep:    []
[DIFF] regex 'fn [a-z_]+\(' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=16 rg=14 bgrep=14
    vs rg  only-veingrep: ["('badutf8.txt', 1, '\\udcff\\udcfe fn bad() {}')", "('badutf8.txt', 2, 'fn ok() {}\\udc80\\udc81')"]
    vs rg  only-rg:       []
    vs bgrep only-veingrep: ["('badutf8.txt', 1, '\\udcff\\udcfe fn bad() {}')", "('badutf8.txt', 2, 'fn ok() {}\\udc80\\udc81')"]
    vs bgrep only-bgrep:    []
[PASS] regex '\d+' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[DIFF] -l 'fn' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=9 rg=8 bgrep=8
    vs rg  only-veingrep: ["'badutf8.txt'"]
    vs rg  only-rg:       []
    vs bgrep only-veingrep: ["'badutf8.txt'"]
    vs bgrep only-bgrep:    []
[DIFF] -c 'fn' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=9 rg=8 bgrep=8
    vs rg  only-veingrep: ["'badutf8.txt'"]
    vs rg  only-rg:       []
    vs bgrep only-veingrep: ["'badutf8.txt'"]
    vs bgrep only-bgrep:    []
[PASS] --files whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=12 rg=12 bgrep=12
[DIFF] literal 'fn ' single file badutf8.txt
    exit: veingrep=0 rg=1 bgrep=1   rows: veingrep=2 rg=0 bgrep=0
    vs rg  only-veingrep: ["('badutf8.txt', 1, '\\udcff\\udcfe fn bad() {}')", "('badutf8.txt', 2, 'fn ok() {}\\udc80\\udc81')"]
    vs rg  only-rg:       []
    vs bgrep only-veingrep: ["('badutf8.txt', 1, '\\udcff\\udcfe fn bad() {}')", "('badutf8.txt', 2, 'fn ok() {}\\udc80\\udc81')"]
    vs bgrep only-bgrep:    []
[PASS] literal 'fn ' single file bin_early.bin
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file bin_late.bin
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file huge.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' single file crlf.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' single file nonewline.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file unicode.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' sub/ only (nested gitignore)
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=3 rg=3 bgrep=3
```

## Raw: `bench_variants.py`, early builds

```
=== startup: empty stdin, no match ===
default (earlier)                  median    1.854 ms  min    1.722  exit=1
--opt=2                            median    1.763 ms  min    1.635  exit=1
--opt=3                            median    1.775 ms  min    1.612  exit=1
--opt=3 --lto=full                 median    1.753 ms  min    1.637  exit=1
--dev                              median    2.145 ms  min    1.945  exit=1
=== startup: --files tiny dir ===
default (earlier)                  median    1.795 ms  min    1.698  exit=0
--opt=2                            median    1.780 ms  min    1.625  exit=0
--opt=3                            median    1.744 ms  min    1.694  exit=0
--opt=3 --lto=full                 median    1.807 ms  min    1.638  exit=0
--dev                              median    2.227 ms  min    2.145  exit=0
=== 50 MB log literal ===
default (earlier)                  median   17.498 ms  min   17.250  exit=0
--opt=2                            median   17.800 ms  min   17.547  exit=0
--opt=3                            median   17.320 ms  min   16.872  exit=0
--opt=3 --lto=full                 median   12.873 ms  min   12.554  exit=0
--dev                              median   29.934 ms  min   29.312  exit=0
=== Blood tree walk ===
default (earlier)                  median  196.727 ms  min  193.811  exit=0
--opt=2                            median  202.380 ms  min  190.140  exit=0
--opt=3                            median  199.167 ms  min  194.399  exit=0
--opt=3 --lto=full                 median  174.065 ms  min  169.824  exit=0
--dev                              median  384.410 ms  min  372.242  exit=0
rg -F fn 50MB (ref)                median    8.002 ms  min    7.736  exit=0
rg -F fn tree (ref)                median   76.884 ms  min   74.515  exit=0
```

## Raw: `diff_test.py`, improvements with UTF-16 support

```
fixture: diffcorpus (22 files)
note: veingrep has no .gitignore support, so gitignore-related DIFFs are expected/limitations.

[PASS] literal 'fn ' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=16 rg=16 bgrep=16
[PASS] regex 'fn [a-z_]+\(' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=14 rg=14 bgrep=14
[PASS] regex '\d+' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] -l 'fn' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=8 rg=8 bgrep=8
[PASS] -c 'fn' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=8 rg=8 bgrep=8
[PASS] --files whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=12 rg=12 bgrep=12
[PASS] literal 'fn ' single file badutf8.txt
    exit: veingrep=1 rg=1 bgrep=1   rows: veingrep=0 rg=0 bgrep=0
[PASS] literal 'fn ' single file bin_early.bin
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file bin_late.bin
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file huge.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' single file crlf.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' single file nonewline.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file unicode.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' sub/ only (nested gitignore)
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=3 rg=3 bgrep=3
```

## Raw: `bench_all_three.py`, rerun with faster folder searches

```
corpus: /tmp/bench50.log = 53.7 MB; tree = ~/dev/blood
=== 1. 50 MB log: literal 'fn ' ===
dripgrep -F 'fn ' log              median     5.012 ms  min     4.503  exit=0
bgrep -F 'fn ' log                 median     6.561 ms  min     6.315  exit=0
rg -F 'fn ' log                    median    10.513 ms  min     8.246  exit=0
=== 2. 50 MB log: regex 'fn worker_[0-9]+' (dripgrep: literal-only, skipped) ===
bgrep regex log                    median     9.038 ms  min     8.822  exit=0
rg regex log                       median     8.735 ms  min     8.491  exit=0
   counts: bgrep (6702, 0) rg (6702, 0)
=== 3. Blood tree: literal 'fn ' ===
dripgrep -F 'fn ' tree             median    58.332 ms  min    57.950  exit=0
bgrep -F 'fn ' tree                median    79.890 ms  min    79.581  exit=0
rg -F 'fn ' tree                   median    77.165 ms  min    75.069  exit=0
   counts: dripgrep (194184, 0) bgrep (194184, 0) rg (194184, 0)
=== 4. Blood tree: regex 'fn [a-z_]+\(' ===
bgrep regex tree                   median    79.812 ms  min    79.645  exit=0
rg regex tree                      median    76.463 ms  min    75.190  exit=0
   counts: bgrep (151305, 0) rg (151305, 0)
=== 5. Blood tree: -l 'fn' ===
dripgrep -l 'fn' tree              median    54.491 ms  min    54.294  exit=0
bgrep -l 'fn' tree                 median    79.092 ms  min    78.738  exit=0
rg -l 'fn' tree                    median    76.472 ms  min    75.164  exit=0
=== 6. Blood tree: -c 'fn' ===
dripgrep -c 'fn' tree              median    56.385 ms  min    55.372  exit=0
bgrep -c 'fn' tree                 median    79.085 ms  min    78.637  exit=0
rg -c 'fn' tree                    median    75.738 ms  min    74.967  exit=0
=== 7. Blood tree: --files ===
dripgrep --files tree              median     9.795 ms  min     9.492  exit=0
bgrep --files tree                 median    13.008 ms  min    12.795  exit=0
rg --files tree                    median    14.615 ms  min    13.580  exit=0
=== parity spot-checks (sorted sets, line numbers stripped for matches) ===
  tree literal sets: dripgrep 190018 bgrep 190018 rg 190018 | all equal: True
  -l sets equal: True
  --files sets equal: True
```

## Raw: `bench_regex.py`, rerun with faster folder searches

```
=== 50 MB log: regex 'fn worker_[0-9]+' ===
dripgrep regex log                     median      5.786 ms  min      5.566  exit=0
bgrep regex log                        median      8.980 ms  min      8.671  exit=0
rg regex log                           median      8.706 ms  min      8.463  exit=0
=== Blood tree: regex 'fn [a-z_]+\(' ===
dripgrep regex tree                    median     59.637 ms  min     59.114  exit=0
bgrep regex tree                       median     79.620 ms  min     79.255  exit=0
rg regex tree                          median     76.562 ms  min     75.321  exit=0
=== Blood tree: regex 'fn [a-z_]+' (no paren, no prefix jump beyond 'fn ') ===
dripgrep regex tree2                   median     58.918 ms  min     58.260  exit=0
bgrep regex tree2                      median     79.889 ms  min     77.026  exit=0
rg regex tree2                         median     76.462 ms  min     75.955  exit=0
=== parity ===
log regex: dripgrep 6702, bgrep 6702, rg 6702, all equal: False
  only dripgrep: ['/tmp/bench50.log:2026-12-30T10:36:12Z fn worker_91956 processed batch 91956 ok status=200 bytes=7428', '/tmp/bench50.log:2026-12-30T10:23:41Z fn worker_29003 processed batch 29003 ok status=200 bytes=8039', '/tmp/bench50.log:2026-12-30T10:09:03Z fn worker_92829 processed batch 92829 ok status=200 bytes=777'] only bgrep: [] only rg: []
tree regex: dripgrep 147393, bgrep 147393, rg 147393, all equal: True
```

## Raw: `bench_tips.py`, rerun with faster folder searches

```
=== 1. struct [a-z_]+ \{  (Blood tree) ===
dripgrep                                   median     56.727 ms  min     56.358  exit=0
bgrep                                      median     79.516 ms  min     78.933  exit=0
rg                                         median     78.957 ms  min     74.434  exit=0
  counts: 117 117 117
=== 2. [a-z]{10,100}  (Blood tree) ===
dripgrep                                   median     71.079 ms  min     70.461  exit=0
bgrep                                      median     76.350 ms  min     75.939  exit=0
rg                                         median     83.065 ms  min     81.161  exit=0
  counts: 233236 233236 233236
=== 3. [a-z]{10,100}  (50 MB log) ===
dripgrep                                   median      6.354 ms  min      6.209  exit=1
bgrep                                      median     12.075 ms  min     11.754  exit=1
rg                                         median     71.812 ms  min     71.420  exit=1
  counts: 0 0 0
=== 4. plain word: 'worker' (50 MB log) ===
dripgrep -F                                median     11.374 ms  min     10.550  exit=0
bgrep -F                                   median     11.756 ms  min     11.450  exit=0
rg -F                                      median     27.409 ms  min     26.913  exit=0
=== 5. plain word: 'batch' (50 MB log) ===
dripgrep -F                                median     10.572 ms  min     10.157  exit=0
bgrep -F                                   median     15.113 ms  min     14.635  exit=0
rg -F                                      median     27.239 ms  min     26.944  exit=0
=== 6. plain word regex: 'worker' (no -F, tree) ===
dripgrep                                   median     55.236 ms  min     54.422  exit=0
bgrep                                      median     79.736 ms  min     79.556  exit=0
rg                                         median     79.151 ms  min     77.657  exit=0
=== 7. PCRE backreference: '(\w+)\s+\1' (tree; dripgrep has no -P) ===
bgrep -P                                   median    507.374 ms  min    467.776  exit=2
rg -P                                      median   1042.693 ms  min   1002.766  exit=0
  counts: 279479 279503
=== parity: struct pattern (content sets) ===
  dripgrep 112, bgrep 115, rg 115, all equal: False
```

## Raw: `bench_startup.py`, rerun with faster folder searches

```
=== pure startup: no matches, empty input ===
dripgrep 'zzz' empty stdin                 median   2.173 ms  min   2.014  exit=1
rg 'zzz' empty stdin                       median   2.884 ms  min   2.707  exit=1
=== tiny dir: --files (walk only, no reading) ===
dripgrep --files tiny                      median   2.247 ms  min   1.999  exit=0
rg --files tiny                            median   6.042 ms  min   4.780  exit=0
=== tiny dir: no-match search ===
dripgrep 'zzz' tiny                        median   2.494 ms  min   2.110  exit=1
rg 'zzz' tiny                              median   5.994 ms  min   4.898  exit=1
=== tiny dir: one match ===
dripgrep 'hello' tiny                      median   2.476 ms  min   2.167  exit=0
rg 'hello' tiny                            median   5.768 ms  min   4.687  exit=0
```

## Raw: `bench_dripgrep.py`, rerun with faster folder searches

```
log size MB: 53.7
--- 50 MB single file, literal 'fn ' (their headline regex was 36.3ms vs rg 86.2ms on M5 Max) ---
dripgrep 'fn ' file          median     5.04 ms  min     4.65  exit=0
rg -F 'fn ' file             median     8.41 ms  min     8.23  exit=0
rg 'fn [a-z_]+\(' file (their regex) median     8.27 ms  min     8.08  exit=1
--- Blood repo tree walk (literal, like their 2,530-file table) ---
dripgrep 'fn ' tree          median    60.01 ms  min    58.65  exit=0
rg -F 'fn ' tree             median    77.11 ms  min    76.06  exit=0
dripgrep -l 'fn' tree        median    56.84 ms  min    54.81  exit=0
rg -l 'fn' tree              median    76.00 ms  min    74.87  exit=0
dripgrep -c 'fn' tree        median    58.68 ms  min    57.62  exit=0
rg -c 'fn' tree              median    76.27 ms  min    75.68  exit=0
dripgrep --files tree        median     9.84 ms  min     9.44  exit=0
rg --files tree              median    14.48 ms  min    13.50  exit=0
```

## Raw: `diff_test.py`, rerun with faster folder searches

```
fixture: diffcorpus (22 files)
note: veingrep has no .gitignore support, so gitignore-related DIFFs are expected/limitations.

[PASS] literal 'fn ' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=16 rg=16 bgrep=16
[PASS] regex 'fn [a-z_]+\(' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=14 rg=14 bgrep=14
[PASS] regex '\d+' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] -l 'fn' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=8 rg=8 bgrep=8
[PASS] -c 'fn' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=8 rg=8 bgrep=8
[PASS] --files whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=12 rg=12 bgrep=12
[PASS] literal 'fn ' single file badutf8.txt
    exit: veingrep=1 rg=1 bgrep=1   rows: veingrep=0 rg=0 bgrep=0
[PASS] literal 'fn ' single file bin_early.bin
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file bin_late.bin
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file huge.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' single file crlf.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' single file nonewline.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file unicode.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' sub/ only (nested gitignore)
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=3 rg=3 bgrep=3
```

## Raw: `bench_all_three.py`, rerun with the filter

```
corpus: /tmp/bench50.log = 53.7 MB; tree = ~/dev/blood
=== 1. 50 MB log: literal 'fn ' ===
dripgrep -F 'fn ' log              median     4.784 ms  min     4.747  exit=0
bgrep -F 'fn ' log                 median     6.202 ms  min     5.834  exit=0
rg -F 'fn ' log                    median     7.942 ms  min     7.808  exit=0
=== 2. 50 MB log: regex 'fn worker_[0-9]+' (dripgrep: literal-only, skipped) ===
bgrep regex log                    median     8.611 ms  min     8.580  exit=0
rg regex log                       median     8.258 ms  min     8.144  exit=0
   counts: bgrep (6702, 0) rg (6702, 0)
=== 3. Blood tree: literal 'fn ' ===
dripgrep -F 'fn ' tree             median    56.615 ms  min    56.175  exit=0
bgrep -F 'fn ' tree                median    80.263 ms  min    79.682  exit=0
rg -F 'fn ' tree                   median    76.461 ms  min    76.053  exit=0
   counts: dripgrep (194184, 0) bgrep (194184, 0) rg (194184, 0)
=== 4. Blood tree: regex 'fn [a-z_]+\(' ===
bgrep regex tree                   median    80.569 ms  min    80.471  exit=0
rg regex tree                      median    76.389 ms  min    74.806  exit=0
   counts: bgrep (151305, 0) rg (151305, 0)
=== 5. Blood tree: -l 'fn' ===
dripgrep -l 'fn' tree              median    52.597 ms  min    52.202  exit=0
bgrep -l 'fn' tree                 median    79.391 ms  min    79.140  exit=0
rg -l 'fn' tree                    median    76.545 ms  min    75.130  exit=0
=== 6. Blood tree: -c 'fn' ===
dripgrep -c 'fn' tree              median    54.369 ms  min    53.901  exit=0
bgrep -c 'fn' tree                 median    79.646 ms  min    79.409  exit=0
rg -c 'fn' tree                    median    76.293 ms  min    75.238  exit=0
=== 7. Blood tree: --files ===
dripgrep --files tree              median     8.543 ms  min     8.315  exit=0
bgrep --files tree                 median    12.613 ms  min    12.379  exit=0
rg --files tree                    median    14.247 ms  min    13.225  exit=0
=== parity spot-checks (sorted sets, line numbers stripped for matches) ===
  tree literal sets: dripgrep 190018 bgrep 190018 rg 190018 | all equal: True
  -l sets equal: True
  --files sets equal: True
```

## Raw: `bench_regex.py`, rerun with the filter

```
=== 50 MB log: regex 'fn worker_[0-9]+' ===
dripgrep regex log                     median      5.714 ms  min      5.564  exit=0
bgrep regex log                        median      8.732 ms  min      8.553  exit=0
rg regex log                           median      8.435 ms  min      8.274  exit=0
=== Blood tree: regex 'fn [a-z_]+\(' ===
dripgrep regex tree                    median     57.442 ms  min     57.038  exit=0
bgrep regex tree                       median     80.541 ms  min     80.200  exit=0
rg regex tree                          median     76.322 ms  min     75.343  exit=0
=== Blood tree: regex 'fn [a-z_]+' (no paren, no prefix jump beyond 'fn ') ===
dripgrep regex tree2                   median     56.844 ms  min     56.470  exit=0
bgrep regex tree2                      median     80.461 ms  min     80.158  exit=0
rg regex tree2                         median     76.834 ms  min     75.912  exit=0
=== parity ===
log regex: dripgrep 6702, bgrep 6702, rg 6702, all equal: False
  only dripgrep: ['/tmp/bench50.log:2026-12-30T10:19:13Z fn worker_646699 processed batch 646699 ok status=200 bytes=1087', '/tmp/bench50.log:2026-12-30T10:30:30Z fn worker_241530 processed batch 241530 ok status=200 bytes=7890', '/tmp/bench50.log:2026-12-30T10:07:49Z fn worker_229987 processed batch 229987 ok status=200 bytes=1831'] only bgrep: [] only rg: []
tree regex: dripgrep 147393, bgrep 147393, rg 147393, all equal: True
```

## Raw: `bench_tips.py`, rerun with the filter

```
=== 1. struct [a-z_]+ \{  (Blood tree) ===
dripgrep                                   median     53.900 ms  min     52.971  exit=0
bgrep                                      median     80.342 ms  min     80.156  exit=0
rg                                         median     79.535 ms  min     79.067  exit=0
  counts: 117 117 117
=== 2. [a-z]{10,100}  (Blood tree) ===
dripgrep                                   median     61.600 ms  min     60.850  exit=0
bgrep                                      median     77.194 ms  min     77.063  exit=0
rg                                         median     83.023 ms  min     81.711  exit=0
  counts: 233236 233236 233236
=== 3. [a-z]{10,100}  (50 MB log) ===
dripgrep                                   median      5.555 ms  min      5.276  exit=1
bgrep                                      median     11.708 ms  min     11.535  exit=1
rg                                         median     70.798 ms  min     70.650  exit=1
  counts: 0 0 0
=== 4. plain word: 'worker' (50 MB log) ===
dripgrep -F                                median      9.903 ms  min      9.612  exit=0
bgrep -F                                   median     11.402 ms  min     11.243  exit=0
rg -F                                      median     26.884 ms  min     26.687  exit=0
=== 5. plain word: 'batch' (50 MB log) ===
dripgrep -F                                median      9.867 ms  min      9.403  exit=0
bgrep -F                                   median     14.642 ms  min     14.414  exit=0
rg -F                                      median     26.666 ms  min     26.417  exit=0
=== 6. plain word regex: 'worker' (no -F, tree) ===
dripgrep                                   median     53.020 ms  min     52.031  exit=0
bgrep                                      median     80.304 ms  min     74.474  exit=0
rg                                         median     79.126 ms  min     78.414  exit=0
=== 7. PCRE backreference: '(\w+)\s+\1' (tree; dripgrep has no -P) ===
bgrep -P                                   median    495.712 ms  min    474.939  exit=2
rg -P                                      median   1037.925 ms  min    999.756  exit=0
  counts: 279479 279503
=== parity: struct pattern (content sets) ===
  dripgrep 112, bgrep 115, rg 115, all equal: False
```

## Raw: `bench_startup.py`, rerun with the filter

```
=== pure startup: no matches, empty input ===
dripgrep 'zzz' empty stdin                 median   2.075 ms  min   1.819  exit=1
rg 'zzz' empty stdin                       median   2.742 ms  min   2.485  exit=1
=== tiny dir: --files (walk only, no reading) ===
dripgrep --files tiny                      median   2.032 ms  min   1.913  exit=0
rg --files tiny                            median   5.716 ms  min   4.452  exit=0
=== tiny dir: no-match search ===
dripgrep 'zzz' tiny                        median   2.361 ms  min   2.125  exit=1
rg 'zzz' tiny                              median   5.865 ms  min   4.558  exit=1
=== tiny dir: one match ===
dripgrep 'hello' tiny                      median   2.362 ms  min   2.082  exit=0
rg 'hello' tiny                            median   5.842 ms  min   4.515  exit=0
```

## Raw: `bench_dripgrep.py`, rerun with the filter

```
log size MB: 53.7
--- 50 MB single file, literal 'fn ' (their headline regex was 36.3ms vs rg 86.2ms on M5 Max) ---
dripgrep 'fn ' file          median     5.11 ms  min     4.84  exit=0
rg -F 'fn ' file             median     8.22 ms  min     8.01  exit=0
rg 'fn [a-z_]+\(' file (their regex) median     7.95 ms  min     7.90  exit=1
--- Blood repo tree walk (literal, like their 2,530-file table) ---
dripgrep 'fn ' tree          median    56.19 ms  min    55.81  exit=0
rg -F 'fn ' tree             median    75.69 ms  min    75.17  exit=0
dripgrep -l 'fn' tree        median    53.03 ms  min    52.59  exit=0
rg -l 'fn' tree              median    76.40 ms  min    74.87  exit=0
dripgrep -c 'fn' tree        median    55.54 ms  min    55.17  exit=0
rg -c 'fn' tree              median    75.39 ms  min    74.76  exit=0
dripgrep --files tree        median     8.85 ms  min     8.70  exit=0
rg --files tree              median    14.53 ms  min    13.25  exit=0
```

## Raw: `diff_test.py`, rerun with the filter

```
fixture: diffcorpus (22 files)
note: veingrep has no .gitignore support, so gitignore-related DIFFs are expected/limitations.

[PASS] literal 'fn ' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=16 rg=16 bgrep=16
[PASS] regex 'fn [a-z_]+\(' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=14 rg=14 bgrep=14
[PASS] regex '\d+' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] -l 'fn' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=8 rg=8 bgrep=8
[PASS] -c 'fn' whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=8 rg=8 bgrep=8
[PASS] --files whole tree
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=12 rg=12 bgrep=12
[PASS] literal 'fn ' single file badutf8.txt
    exit: veingrep=1 rg=1 bgrep=1   rows: veingrep=0 rg=0 bgrep=0
[PASS] literal 'fn ' single file bin_early.bin
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file bin_late.bin
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file huge.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' single file crlf.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' single file nonewline.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=1 rg=1 bgrep=1
[PASS] literal 'fn ' single file unicode.txt
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=2 rg=2 bgrep=2
[PASS] literal 'fn ' sub/ only (nested gitignore)
    exit: veingrep=0 rg=0 bgrep=0   rows: veingrep=3 rg=3 bgrep=3
```

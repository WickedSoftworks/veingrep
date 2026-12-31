# Confusion log — veingrep development

> The notes below describe the `main` branch. These claims in them turned out to be wrong:
>
> - **"Non-UTF-8 files are skipped (matches rg and bgrep)."** Both search them. The test file began
>   with `FF FE`, a UTF-16 marker, which made ripgrep decode it as UTF-16 and find nothing.
> - **"14/14 verified" did not cover the regex engine.** `foo|bar` only searched for `foo`, because
>   the literal prefix stopped at `|` and was still required. Random patterns compared with
>   ripgrep (`bench/parity.py`) find this kind of bug in seconds.
> - **"Dir-only patterns prune."** `build/` only matched at the top level (its trailing slash made
>   it anchored), `foo/**` matched nothing, and a second-level `.gitignore` was dropped in searches.
> - `-i`, `-v` and other unknown flags were ignored, so those searches gave wrong answers with
>   no warning.

For comparing a rewrite (e.g. Claude) against this implementation:
what tripped the model up, what was misleading, and what turned out
to matter. Dates are session-relative; all numbers are Apple M5 Pro,
medians, same machine.

## Language / toolchain traps (Blood 0.0.28)

- **`let mut` does not exist.** Locals are mutable until borrowed;
  `mut` goes only at call sites (`f(mut x)`). Patch tools and
  generators keep reintroducing `let mut` — re-run
  `sed -i '' 's/let mut /let /g'` after bulk edits, then check.
- **`std.os.args()` already excludes argv[0].** Slicing off the first
  element silently drops the first flag/pattern. The `-c`/`-l` modes
  then "worked" by accident (pattern became path, mode fell back).
- **`str` never copies.** Structs holding `str`/`Vec` fields cannot
  `@derive(Copy)`. And `str` slices are *views*: storing a slice
  (`s[a..b]`, `trim_end()`, `pat.split("/")` elements, `text.lines()`
  elements) past its scope is rejected by the ownership checker.
  `std.text.trim`/`trim_end` return `raw_str_view` despite docs
  claiming an owned copy. The fix that finally worked: work on owned
  `Vec<u8>` and decode segments with `std.text.from_utf8_slice` (which
  *fails*, it is not a `Result`).
- **`std.path.relative` returns `str` directly** (no `Option`/`Result`).
  Guessing `.Ok`/`.Some` patterns cost two check cycles.
- **Error types:** unit enums (`fail .BadPattern`) work; comparing a
  `Result` with `==` requires `Eq` on the success type — assert
  `.is_err()` instead. `try { f()? }` (block form) yields the
  `Result`; bare `try f()` is rejected.
- **Recursive enums hold children directly** (no `Box` needed).
- **Patch tools reintroduce `let mut`** and can apply a shifted edit
  (block_anchor). Always re-check after patches.
- **Default CPU target on Apple Silicon is `apple-m1`**, not native —
  `BLOOD_CPU=native` made no difference here, but worth knowing.
- **`blood profile` sample attribution often yields 0 samples** on
  short runs; static findings (spills/traps) are still useful.

## Design traps (found by differential testing, not by reading)

- **rg/bgrep omit the filename for single-file searches and omit line
  numbers when piped.** Any harness comparing raw output "finds"
  false diffs everywhere. Normalize by stripping an optional `path:`
  and optional `:N:` separately, and compare multisets, not sets
  (duplicate lines collapse in a set and hide misses).
- **`--files <path>` dropped the path** (first positional went into
  the pattern slot) and looked spuriously fast (1.8 ms "on the tree"
  = listing the current directory). Positional parsing is
  mode-dependent; test every mode × positional combination, from a
  neutral cwd.
- **`line_matches` fell through to `return true`** when no start
  matched — three test failures were actually bad test data
  (`f.n` vs "fn x", `worker_1` vs `[a-z_]`), one was this bug.
  Check the engine before blaming it.
- **Literal-prefix jump:** the prefix must exclude a byte followed by
  a quantifier (`ab*c` has prefix `a`, not `ab`) or quantified bytes
  are wrongly required contiguously.
- **`[a-z]{10,100}` was 11 s** before fast-pathing: enumerating one
  end-set per repetition count is O(n²). Single-byte atoms need a
  one-pass run scan; a lone atomic repeat at the root needs a run
  scan per line, not a trial at every start.
- **Forward-only line tracking:** the first version of the
  boundary-advance loop set `end` to the newline it just crossed,
  lagging one line behind `scan`, and `end` was initialized to EOF
  instead of the first newline. Both silently corrupted output
  (wrong line numbers, merged rows) — the tests caught them only
  because fixtures included skipped lines and a final line without
  a newline.
- **Parallel search needs care:** `par_map_dynamic` workers return
  `(found, output)` buffers and the parent writes in order (else
  output is nondeterministic). `main` must
  `provide { std.tasks.Tasks = std.tasks.PoolTasks }`. Chunk 64 beat
  chunk 8 for `-c` (86 ms vs 146 ms); the machine shows high
  run-to-run variance, so medians of >= 7 and interleaved runs matter.

## What mattered most (in hindsight)

- **Design beats language**: bgrep's plan-once + precomputed
  rare-pair probe + sink streaming is the same algorithm `std.bytes.find`
  already implements; the wins came from streaming forward-only and
  parallel file search, not from Blood-specific tricks.
- **Measure against answer keys** (rg + bgrep), not vendor numbers.
  Several second-hand claims did not reproduce here: bgrep startup
  is *faster* than rg's, not 4× slower; the 2.37× ripgrep headline
  does not reproduce on this machine.
- **Plain-word single-file searches remain the weak spot** (veingrep
  ~41 ms vs bgrep ~16 ms on a 53 MB log): per-hit `find` call cost
  dominates when every line matches. A 128-byte block prefilter with
  a precomputed probe (bgrep's `LitScanProbe`) is the known fix and
  was not attempted.
- **`.gitignore` semantics**: last matching rule wins, deeper files
  override shallower ones, basename patterns match at any depth,
  dir-only patterns prune (negations under a pruned dir do not
  re-include — a documented simplification). Explicitly-named files
  bypass gitignore entirely in all three tools. Parent `.gitignore`
  files above the search root are not loaded (veingrep only loads
  `.gitignore` at or below the search root); `.git/info/exclude` and
  global gitignore files are not read.
- **Binary/UTF-8**: keys detect binary by a NUL in the first 64 KiB
  and skip non-UTF-8 files silently. Explicit single-file Matches
  mode prints `binary file matches (found "\0" byte around offset N)`
  and exits 0; `-l`/`-c` still report binary files; walks skip both
  silently. Veingrep now matches all of this (verified 14/14 in the
  differential harness at `/tmp/diff_test.py`).

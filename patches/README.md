# Patches to Blood's standard library

Patches here modify Blood's `std/` to make veingrep faster. They are
optional: veingrep builds and gives the same results with the installed
0.0.28 toolchain unchanged. To build with 0002 and 0003 applied:

    patches/build.sh BLOOD_CHECKOUT OUTPUT

The checkout needs the `v0.0.28` tag. It is only read; the work happens
in a temporary copy.

## How Blood applies std changes (verified)

- The installed toolchain's `std` is a sealed, precompiled store
  (`~/.blood/toolchains/v0.0.28/std-store/`). There is no `patch`
  verb and no `--std-store` flag in 0.0.28.
- A local `std/` directory in a project breaks loading (prelude
  unbound), and a symlinked workspace member is refused. The
  supported flow is: add a real directory inside a Blood repo
  checkout, then build from the checkout root — the build then uses
  the checkout's `std/` sources instead of the sealed store.
- The repo checkout's `std` has diverged from the 0.0.28 toolchain
  (e.g. `std.sys.Stdio.write_out` takes `[u8]` there). Patches must
  be developed against the matching tag:

      git worktree add /tmp/blood-v0028 v0.0.28
      cp -r <veingrep> /tmp/blood-v0028/apps/veingrep
      cd /tmp/blood-v0028 && git apply <patch>
      blood test std/bytes/ops_tests.blood
      blood check apps/veingrep && blood build veingrep.main -o /tmp/vg-patched --opt=3 --lto=full

## Patches

### 0001-std-bytes-find-with-offsets.patch

Adds `std.bytes.find_with_offsets`, a variant of `std.bytes.find`
that takes pair-probe offsets precomputed once by
`std.bytes.find_pair_offsets` instead of re-deriving them per call.
Implemented by threading an `Option<(u64, u64)>` through
`find_in_slice` / `find_pair_u32` / `find_pair_slice`; no existing
function's behavior changes.

Status: **correct but measured neutral** — std bytes tests pass
(12/12), veingrep parity holds (literal and regex, content and line
numbers), and on the 53.7 MB log the patched build measured 24.0 ms
vs 21.0 ms unpatched for `-F worker` (within run-to-run variance).
Offset selection was never the cost; the SIMD pair scan dominates.
Kept here so the idea isn't re-investigated. Veingrep does not use
it (the shipped toolchain lacks it). Measured again later on a much
faster veingrep, on the Blood repository: still no difference, even for
`let `, which matches 941,000 lines.

### 0002-std-fs-read-into-spare-room.patch

`std.os.read_file` asked `fstat` for the size of every file, only to
size the buffer. Now, when the buffer already has 64 KiB or more to
spare, it reads first and asks only if the file does not fit. That saves
one system call per file when many files are read into one buffer.
Results are the same, and other callers get it too
(`std.sys.Fs.read_into`, `std.os.read_stdin`).

### 0003-std-fs-list-end-flag.patch

Listing a folder always took one more `getdirentries` call to learn that
it was finished. macOS already says so in the last four bytes of the
buffer, so `std.os.list_dir` now reads that flag. An older kernel that
does not set it gets the extra call as before. Other systems are
unchanged. The flag is not in Apple's public headers; it was checked on
macOS 26 (Darwin 25.5) on 825 real folders and one of 5,000 files.

Status of 0002 and 0003: each adds a test, and all 915 `std/sys`,
`std/os` and `std/bytes` tests that run on macOS pass. Together they
save up to 1 ms per folder search, about 1%. More is not available
here: opening files inside macOS takes most of the time.

## Studied and rejected

- `std.simd` — has everything `filter.blood` needs, so no patch.
- `std.bytes.find` / `find_byte` — already SIMD pair-probing
  (`pair_eq32`, `find_byte_one` SWAR). No safe speed headroom.
- `std.bytes.find_non_ascii` — SWAR 256-byte blocks.
- `std.bytes.validate_utf8` — Keiser–Lemire SIMD with ASCII skip.
- `std/slice.blood sort_indexed_core` (used by `std.sys.Fs.list`)
  already carries `@overflow(wrap)`; remaining traps are bounds
  checks, not arithmetic. Skipping the sort in `Fs.list` would
  change its sorted-order contract for every caller.
- `std.rt.pool_*` (parallel runtime) — static-analysis hotspots
  are safety traps in pool infrastructure; patching them risks
  correctness for little gain.
- `std.bytes.Bytes.push_u64` — already a tight digit loop.

The real wins came from application design instead: forward-only
literal scanning, `-l` early exit, parallel single-file chunking
with precomputed base line numbers, and short-circuiting
`is_ignored` when no rules exist.

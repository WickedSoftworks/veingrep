# What to look at next

The earlier list (regex engine, per-file compile, tree walk, `--files`, dense output, parent
`.gitignore`, scripts outside the repo) is done on this branch. Run `bench/parity.py` after any
change, and `bench/bench.py` before claiming a speedup.

## Known differences from ripgrep

- `\d` matches ASCII digits only. `\w` uses Blood's alphanumeric table plus `_` and U+0300-036F, so
  a few unusual characters differ (it accepts `²`, and rejects `‿`).
- UTF-16 is recognised only by its byte-order mark, like ripgrep. There is no `-E ENCODING` option.
- A UTF-16 file is converted whole, on one thread, before it is searched.
- `.ignore`, `.rgignore` and the global gitignore file are not read.
- The binary check looks at the first 64 KiB only.
- File names that are not UTF-8 are untested.
- No context lines (`-A -B -C`), `-m`, `-o`, `-g`, replacement or colour.

## Speed ideas, unmeasured

- Tree searches look limited by opening files. Opening relative to a folder handle
  (`std.os.DirFd.open_file_at`) would shorten each path lookup.
- Files of 8 MiB or more found by a folder walk are searched by one worker. Only files named
  directly are split up.
- Patterns with no required text (`foo|bar`, `-i foo`) scan every byte. A SIMD search for several
  first bytes at once would help on large files.

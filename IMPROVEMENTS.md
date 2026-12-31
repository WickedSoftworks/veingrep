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

## Speed ideas

- Tree searches are limited by opening and reading files. A bare C loop that only opens, reads and
  closes the Blood repository's files takes about 41 ms at best on an M5 Pro, and listing them adds
  about 9, so 54 ms for a search is close to the floor. In that C loop, opening relative to a folder
  handle, mapping files and using separate processes were no faster. Nearly all of that is macOS
  checking permission to open each file: `access` costs about as much as `open`, `stat` a sixth.
- `MAC_READERS` (5) was tuned on one M5 Pro. Try other values on other Macs.
- Files of 8 MiB or more found by a folder walk are searched by one worker. Only files named
  directly are split up.
- `filter.blood` skips most of the data for patterns with no required text. Patterns it judges too
  loose (`[a-z]{5}`, `a|e`, `\w+\s+\w+`) still step through every byte. Its two cutoffs were measured
  on the Blood repository only.

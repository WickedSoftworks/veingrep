# What to look at next

ripgrep's options are all there. Run `bench/options.py` and `bench/parity.py` after any change, and
`bench/bench.py` before claiming a speedup.

## Known differences from ripgrep

The README lists the ones that users may notice. The rest:

- `-P` runs on the PCRE engine in Blood's `regex` package.
- `--sort none` gives a fixed order, ripgrep's changes from run to run.
- `-U --null-data` with `^` or `$` in a binary file can select other lines.
- With `--crlf -C1`, ripgrep ends the line between two files with `\n` when it uses threads. `vg`
  always ends it like the others.
- With `-L`, a link to a folder above the first one is reported as a loop, as in ripgrep 16.
- File names that are not UTF-8 are untested.
- `--sort created` is refused on Windows, because Blood's `stat` leaves out the creation time there.
- `bench/options.py` does not run on Windows.

## Speed ideas

- Tree searches are limited by opening and reading files. A bare C loop that only opens, reads and
  closes the Blood repository's files takes about 41 ms at best on an M5 Pro, and listing them adds
  about 9, so 54 ms for a search is close to the floor. In that C loop, opening relative to a folder
  handle, mapping files and using separate processes were no faster. Nearly all of that is macOS
  checking permission to open each file: `access` costs about as much as `open`, `stat` a sixth.
- `MAC_READERS` (5) was tuned on one M5 Pro. Try other values on other Macs.
- Files of 8 MiB or more found by a folder walk are searched by one worker. Only files named
  directly are split up.
- One large file is searched on one thread with `-A -B -C`, `-m`, `--passthru`, `-P -U`, and `-U -v`.
- Matches and `--json` in a large file are searched in pieces of 128 KiB or more, and each piece is
  written as soon as those before it are. Smaller pieces keep the output in the processor's cache,
  but handing them out costs time: with few or no matches such a search takes about 0.2 ms longer
  than it did with 64 pieces.
- A file in another encoding is converted whole, on one thread, before it is searched.
- `filter.blood` skips most of the data for patterns with no required text. Patterns it judges too
  loose (`[a-z]{5}`, `a|e`, `\w+\s+\w+`) still step through every byte. Its two cutoffs were measured
  on the Blood repository only.

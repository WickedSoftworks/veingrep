# veingrep

A line search tool written in [Blood](https://blood-lang.org). It gives the same results as
ripgrep for the features it has, and is measured against ripgrep and bgrep.

## Usage

```
veingrep [-FivwlcnE] [-e] PATTERN [PATH...]
veingrep --files [PATH...]
```

`veingrep --help` lists the flags. Unknown flags are errors. Without a PATH it reads standard
input. Output is always `path:line:content` (no path for standard input).
Exit codes: 0 = found, 1 = not found, 2 = bad usage, bad pattern, or something could not be read.

Folder searches skip hidden files, symlinks and binary files (a NUL in the first 64 KiB), and,
inside a Git repository, whatever `.gitignore` and `.git/info/exclude` ignore. Rules above the
searched folder count too.

Files that start with a UTF-16 byte-order mark are converted to UTF-8 before searching, and a UTF-8
mark is skipped. Matching lines are always printed as UTF-8.

## Patterns

Literals, `.`, `[...]`, `\d \w \s \D \W \S`, `\b \B`, `^ $`, `* + ? {n,m}`, `|`, `(...)`, `(?:...)`
and `\xHH`. Characters are Unicode, not bytes. No backreferences, lookaround, inline flags,
`\p{...}` or `[[:alpha:]]`: these are errors, never silent mismatches.

## How it works

- `regex.blood`: the pattern becomes a small instruction list, and a table of states is built from
  it only as the input needs it (a lazy DFA). Each byte costs one table step, so no pattern can
  hang. If every matching line must contain some text, that text is found first with SIMD.
- `ignore.blood`: `.gitignore` parsing and matching.
- `main.blood`: arguments, output and files. Folders are listed one level at a time in parallel,
  then searched in batches of 16 files. Files of 8 MiB or more that are named directly are mapped
  and searched in pieces. Output order is repeatable.

## Build and test

```
export PATH="$HOME/.blood/bin:$PATH"
blood check && blood test
blood build veingrep.main -o ./veingrep-bin --opt=3 --lto=full
python3 bench/parity.py ./veingrep-bin /path/to/rg                  # results vs ripgrep
python3 bench/bench.py LOG TREE 15 new=./veingrep-bin rg=/path/to/rg  # interleaved timing
```

## Measured

Apple M5 Pro, median of 15 interleaved runs, warm cache, output to `/dev/null`, milliseconds.
"Before" is the `main` branch. The log is 53.7 MB; the tree is the Blood repository.

| Search | before | now | bgrep 0.1.9 | rg 15.2.0 |
|---|---|---|---|---|
| log, literal `fn ` | 6.3 | 5.1 | 7.7 | 9.4 |
| log, literal `worker` (650k hits) | 13.2 | 10.4 | 13.5 | 52.8 |
| log, `fn worker_[0-9]+` | 6.9 | 5.5 | 9.7 | 9.5 |
| log, `[a-z]{10,100}` | 15.7 | 10.3 | 11.5 | 70.1 |
| log, no match | 5.4 | 4.8 | 5.1 | 8.4 |
| tree, literal `fn ` | 83.9 | 77.8 | 79.6 | 77.9 |
| tree, `-l fn` | 76.3 | 76.6 | 78.8 | 77.7 |
| tree, `-c fn` | 78.6 | 76.9 | 78.6 | 77.7 |
| tree, `fn [a-z_]+\(` | 85.8 | 77.7 | 79.8 | 77.3 |
| tree, `[a-z]{10,100}` | 121.6 | 78.3 | 77.4 | 85.6 |
| tree, `--files` | 22.3 | 12.8 | 12.6 | 14.6 |
| tree, no match | 76.4 | 76.5 | 79.5 | 78.9 |

Tree searches all sit near 77 ms whatever the tool or pattern, which suggests that opening and
reading 8,000 files is the limit there. Treat differences of a few percent as ties.

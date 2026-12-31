# veingrep

A command-line tool that searches files for lines matching a pattern, written in
[Blood](https://blood-lang.org). It covers the everyday part of ripgrep: far fewer options, results
checked against ripgrep, and the fastest times in the searches measured below on an Apple M5 Pro.
The command is `vg`.

## Install

On macOS or Linux:

```
curl -fsSL https://raw.githubusercontent.com/WickedSoftworks/veingrep/main/install.sh | sh
```

On Windows, in PowerShell:

```
irm https://raw.githubusercontent.com/WickedSoftworks/veingrep/main/install.ps1 | iex
```

| System | Works on |
|---|---|
| macOS | Apple silicon, macOS 15 or newer |
| Linux | x86-64 with AVX2, glibc 2.34 or newer (Ubuntu 22.04, Debian 12) |
| Windows | x86-64 with AVX2 |

There are no builds for Intel Macs, or for Linux and Windows on ARM. The scripts check the download
against its checksum, need no administrator rights, and put `vg` in `~/.local/bin`
(`%LOCALAPPDATA%\Programs\vg` on Windows, which is added to your `PATH`). Set `VG_VERSION` or
`VG_INSTALL_DIR` to choose another version or folder. To uninstall, delete that file.

## Usage

```
vg [-FivwlcnE] [-e] PATTERN [PATH...]
vg --files [PATH...]
```

| Option | Meaning |
|---|---|
| `-F` | the pattern is plain text, not a regex |
| `-i` | ignore upper and lower case |
| `-v` | select lines that do not match |
| `-w` | match whole words only |
| `-l` | print only the names of matching files |
| `-c` | print the number of matching lines per file |
| `-e PATTERN` | use a pattern that starts with `-` |
| `--files` | list the files that would be searched |
| `-V` | print the version |

`--help` lists the long names, such as `--ignore-case`. `-n` and `-E` are accepted but change nothing.
Any other option is an error. Without a path,
veingrep reads standard input, and `--files` lists the current folder.

Matches print as `path:line:content`, or `line:content` for standard input. The path and line number
are always there, while ripgrep leaves them out in some cases.

Exit codes: 0 = found, 1 = not found, 2 = bad option, bad pattern, or something could not be read.

## Patterns

Supported: plain characters, `.`, `[...]`, `\d \w \s \D \W \S`, `\b \B`, `^ $`, `* + ? {n,m}`, `|`,
`(...)`, `(?:...)` and `\xHH`. Patterns work on Unicode characters, not bytes.

Not supported: backreferences, lookaround, inline flags such as `(?i)`, `\p{...}` and `[[:alpha:]]`.
These stop with an error instead of giving wrong results.

## Which files are searched

- Folder searches skip hidden files, symlinks and binary files (a zero byte in the first 64 KiB).
- Inside a Git repository they also follow `.gitignore` and `.git/info/exclude`, including rules
  from folders above the one being searched.
- A binary file that you name directly is searched, but only reported as matching.
- UTF-16 files that start with a byte-order mark are converted, and matches print as UTF-8.
- On Windows, paths print with `/`, and files are hidden only if their name starts with a dot.

## Accuracy

Last run on 2026-12-30 against ripgrep 15.2.0:

| Check | Matches ripgrep |
|---|---|
| Targeted cases (`bench/parity.py`) | 73 of 73 |
| Random patterns (`bench/parity.py`, three runs of 500) | 1,500 of 1,500 |
| Muse's result checks (`diff_test.py`) | 14 of 14 |

These compare the selected lines and exit codes, not the exact text of messages. Known differences:

- `\d` matches only 0-9, and `\w` differs for a few unusual characters.
- `.ignore`, `.rgignore` and the global gitignore file are not read.
- There are no context lines, match limits, file filters, replacements or colour.

[IMPROVEMENTS.md](IMPROVEMENTS.md) has the full list.

## Speed

Median of 7 runs in milliseconds, on an Apple M5 Pro with files already in memory and output thrown
away. "Log" is one generated 53.7 MB file. "Tree" is the Blood repository, about 8,000 files. "Muse"
is commit `c8b34ca`, written by the Muse Glimmer model. The fastest time in each row is bold.

| Search | Muse | veingrep | bgrep 0.1.9 | ripgrep 15.2.0 |
|---|---|---|---|---|
| log, plain text `fn ` | 6.5 | **4.8** | 6.2 | 7.9 |
| log, plain text `worker` (every line) | 13.2 | **9.9** | 11.4 | 26.9 |
| log, `fn worker_[0-9]+` | 7.3 | **5.7** | 8.7 | 8.4 |
| log, `[a-z]{10,100}` (no matches) | 15.8 | **5.6** | 11.7 | 70.8 |
| tree, plain text `fn ` | 83.7 | **56.6** | 80.3 | 76.5 |
| tree, `-l fn` | 76.3 | **52.6** | 79.4 | 76.5 |
| tree, `-c fn` | 79.2 | **54.4** | 79.6 | 76.3 |
| tree, `fn [a-z_]+\(` | 85.3 | **57.4** | 80.5 | 76.3 |
| tree, `[a-z]{10,100}` | 121.6 | **61.6** | 77.2 | 83.0 |
| tree, `--files` | 21.9 | **8.5** | 12.6 | 14.2 |

- Treat gaps of a few percent as ties.
- The "Muse" column is from an earlier run the same day.
- Most of a tree search goes on opening and reading files, not on matching. veingrep is ahead there
  mainly because it reads with fewer threads (see below). That number was tuned on this one Mac.
  Other computers are untested.
- Case-insensitive searches and alternatives such as `TODO|FIXME` are not in this table. They
  usually take about as long as plain text.
- Startup is about 2 ms.
- Searching large UTF-16 files has not been timed.

[bench/MUSE_BENCHMARKS.md](bench/MUSE_BENCHMARKS.md) has every search, the raw output and the
caveats.

## How it works

- `regex.blood` turns a pattern into a table of states, built only as the input needs it (a lazy
  DFA). It never backtracks, so patterns like `(a+)+b` cannot make it hang. When every match must
  contain some fixed text, it looks for that text first. Otherwise, and if the filter below does not
  help either, it scans four parts of the data in step, which keeps the processor busy while it
  waits for table lookups.
- `filter.blood` handles patterns without fixed text, such as `-i error`, `TODO|FIXME` or
  `[a-z]{10,100}`. It works out which bytes can stand at the start of a match and tests 64 places at
  a time.
- `ignore.blood` reads and applies `.gitignore` rules.
- `main.blood` handles options, files and output. Folders are listed and searched in parallel. On
  macOS at most five threads open files at once, because more of them slow each other down inside
  the system. A file of 8 MiB or more that you name directly is split up and searched in parallel
  too. Output order stays the same between runs.

## Build and test

```
export PATH="$HOME/.blood/bin:$PATH"
blood check && blood test
blood build veingrep.main -o ./vg --opt=3 --lto=full
```

This uses the ordinary Blood library. [patches/](patches/README.md) has two small changes to that
library that make folder searches about 1% faster. To build with them, give the path to a clone of
Blood that has the `v0.0.28` tag (it is only read):

```
patches/build.sh /path/to/blood ./vg
```

Compare with ripgrep, using the path to your own copy:

```
python3 bench/parity.py ./vg /path/to/rg
python3 bench/bench.py LOGFILE FOLDER 15 vg=./vg rg=/path/to/rg
```

Muse's benchmark scripts and the test log are not in this repository. Muse's development notes, with
corrections, are in [CONFUSION_LOG.md](CONFUSION_LOG.md).

## Releases

GitHub builds and publishes these ([release.yml](.github/workflows/release.yml)). `X.Y.Z` is the
version in `package.blood`, which `VERSION` in `main.blood` must match.

| Push | Published as |
|---|---|
| a commit to `main` | `vX.Y.Z-dev.N`, a prerelease, automatically |
| a tag `vX.Y.Z-rc.N` | a release candidate, also marked as a prerelease |
| a tag `vX.Y.Z` | the full release |

```
git tag v0.1.0-rc.1 && git push origin v0.1.0-rc.1
```

- Each one has a macOS, a Linux and a Windows build, plus `SHA256SUMS.txt`. Nothing is published
  unless the tests, `bench/parity.py` and the install script pass on all three. Pull requests run the
  same checks without publishing.
- After a full release, raise the version before the next push to `main`.
- Changes to only documents, `bench/` or `patches/` do not publish anything. The "Run workflow"
  button on GitHub's Actions page makes a prerelease at any time.
- To build the same archive yourself: `.github/build.sh 0.1.0-rc.1 macos-arm64 dist`
- The builds use the ordinary Blood library, without `patches/`.

Versions follow [semver](https://semver.org). Before 1.0, a change that breaks how `vg` is used raises
the middle number, and anything else raises the last.

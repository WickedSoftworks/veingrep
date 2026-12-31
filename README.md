# veingrep

A command-line tool that searches files for lines matching a pattern, written in
[Blood](https://blood-lang.org). It has the features and options of
[ripgrep](https://github.com/BurntSushi/ripgrep) 15.2, gives the same results
apart from the differences listed below, and is as fast or faster in every search measured here on
an Apple M5 Pro. The command is `vg`.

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
vg [OPTIONS] PATTERN [PATH...]
vg [OPTIONS] -e PATTERN... [-f FILE...] [PATH...]
vg --files [OPTIONS] [PATH...]
```

`vg -h` lists the options in short, `vg --help` in full. They have ripgrep's names and meanings:

| What | Options |
|---|---|
| Search a folder, following `.gitignore`, `.ignore` and `.rgignore` | on its own; `-u`, `-uu`, `-uuu`, `--hidden`, `--no-ignore...` to search more |
| Only some files | `-t py`, `-T js`, `--type-add`, `-g '*.toml'`, `--iglob`, `--max-depth`, `--max-filesize` |
| Patterns | `-F`, `-i`, `-S`, `-w`, `-x`, `-v`, `-e`, `-f` |
| Matches across lines | `-U`, `--multiline-dotall` |
| Lookaround and backreferences | `-P`, or `--engine auto` to use them only when needed |
| What to print | `-A -B -C`, `--passthru`, `-o`, `-r`, `-c`, `--count-matches`, `-l`, `--files-without-match`, `-m`, `-q` |
| How to print it | `--color`, `--colors`, `--heading`, `--column`, `--vimgrep`, `--json`, `--hyperlink-format`, `-M`, `--trim`, `--stats` |
| Order | `--sort`, `--sortr` |
| Other encodings | `-E shift_jis` and every other name that browsers know; UTF-16 with a byte-order mark is automatic |
| Compressed files | `-z` for gzip and zstd; bzip2, xz, LZMA, LZ4, Brotli and `.Z` if the program for it is installed |
| Any other format | `--pre COMMAND` runs a command on each file and searches its output |
| Settings | a file of options named by `VG_CONFIG_PATH` |
| Shell completions and man page | `--generate complete-zsh` (or `-bash`, `-fish`, `-powershell`), `--generate man` |

Exit codes: 0 = found, 1 = not found, 2 = bad option, bad pattern, or something could not be read.

### What is different from ripgrep

- When the output is not a terminal, `vg` still prints the path and line number. `-I` and `-N` turn
  them off. On a terminal the defaults are ripgrep's.
- `-P` uses the engine in Blood's `regex` package, not PCRE2 itself. The two agreed in the
  checks below, but PCRE2 may know syntax that this engine refuses.
- `-z` looks at what is in a file, not at its name. A text file named `x.gz` is searched as text.
- The settings file is `VG_CONFIG_PATH`, not `RIPGREP_CONFIG_PATH`. `VG_THREADS` sets the number of
  threads, like `-j`.
- A character cut off at the very end of a file in an old encoding prints as `�`. ripgrep drops it.
- `--sort created` works on Linux, where ripgrep's own build refuses it. On Windows `vg` refuses it.
- In a binary file, a zero byte ends a line, as in ripgrep on macOS. On Linux, ripgrep counts such
  lines differently unless you give it `--no-mmap`.
- With `-m` and `-A` or `-v`, "bytes searched" in `--stats` can be off by a line.

What ripgrep 16 added is included where its release notes describe it, but has only been compared
with version 15.2.

## Which files are searched

- Folder searches skip hidden files, symlinks and binary files, and follow the ignore files,
  including those in folders above the one being searched. `.gitignore` counts only inside a Git
  repository.
- A binary file has a zero byte in it. When a folder is searched, `vg` stops at that byte. A binary
  file that you name directly is searched, but only reported as matching. `-a` treats it as text.
- Without a path, `vg` searches standard input if something is piped in, and the current folder
  otherwise.
- On Windows, paths print with `/`, and files are hidden only if their name starts with a dot.

## Accuracy

Last run on 2026-12-31 against ripgrep 15.2.0, on macOS:

| Check | Same as ripgrep |
|---|---|
| Options and combinations of them (`bench/options.py`) | 2,856 of 2,856 |
| Every encoding (`bench/options.py`) | 580 of 580 |
| Large files searched in parallel (`bench/options.py`) | 193 of 193 |
| Random patterns with random options (`bench/options.py`, three runs) | 3,183 of 3,200 |
| Older targeted cases and random patterns (`bench/parity.py`) | 73 of 73, 1,000 of 1,000 |

`options.py` compares the output byte for byte, and leaves out four kinds of cases that differ on
purpose or in ways too rare to matter; they are listed in it. The random cases that differ, as far as
they were looked into, come from ripgrep: with `-P -r` it can cut a character such as `é` in half,
and with `-U` it forgets what was before a match.

## Speed

Median of 7 runs in milliseconds, on an Apple M5 Pro with files already in memory and output thrown
away. "Log" is one generated 53.7 MB file. "Tree" is the Blood repository, about 8,000 files. The
fastest time in each row is bold.

| Search | veingrep | ripgrep 15.2.0 | bgrep 0.1.9 |
|---|---|---|---|
| log, plain text `fn ` | **5.3** | 9.3 | 7.5 |
| log, plain text `worker` (every line) | **9.9** | 52.1 | 13.1 |
| log, `fn worker_[0-9]+` | **5.8** | 9.4 | 9.9 |
| log, `[a-z]{10,100}` (no matches) | **5.9** | 71.2 | 11.5 |
| log, no matches | 5.2 | 8.6 | **5.0** |
| log, `-c worker` | **6.6** | 19.5 | 6.8 |
| log, `-v worker` | **6.9** | 18.6 | 7.2 |
| log, `-o worker_[0-9]+` | **15.9** | 89.0 | 36.4 |
| log, `-r X worker` | **23.6** | 79.3 | 27.8 |
| log, `--json worker` | 129.8 | 326.7 | **111.7** |
| log, `-m10 worker` | 2.9 | 3.0 | **2.7** |
| log, `--stats -c worker` | **9.8** | 31.2 | 18.6 |
| log, `-U ok[^\n]*\n` | **41.6** | 77.0 | 394.8 |
| log, `-P worker_(?=1)` | **9.4** | 29.6 | 11.0 |
| log, `-E utf-16le -c x` | **43.3** | 46.0 | 83.0 |
| tree, plain text `fn ` | **56.7** | 76.5 | 80.1 |
| tree, `-l fn` | **53.6** | 76.9 | 78.6 |
| tree, `-c fn` | **56.1** | 77.1 | 78.9 |
| tree, `fn [a-z_]+\(` | **58.2** | 77.2 | 80.2 |
| tree, `[a-z]{10,100}` | **57.1** | 84.9 | 76.8 |
| tree, `--files` | **9.6** | 14.4 | 12.6 |
| tree, no matches | **52.6** | 79.7 | 80.0 |
| tree, `-i needs` | **58.0** | 78.2 | 80.1 |
| tree, `TODO\|FIXME` | **56.7** | 78.4 | 79.7 |
| tree, `-w let` | **65.9** | 78.3 | 79.8 |
| tree, `-C2 TODO` | **52.6** | 78.2 | 79.1 |
| tree, `-o [a-z]+_[a-z]+` | **82.6** | 107.5 | 270.0 |
| tree, `-r X 'fn '` | **63.0** | 77.1 | 79.4 |
| tree, `--json 'fn '` | **64.1** | 77.2 | 79.2 |
| tree, `--color always 'let '` | **75.5** | 79.2 | 78.6 |
| tree, `-tpy import` | **9.6** | 14.6 | 12.3 |
| tree, `-uuu 'fn '` | **61.6** | 76.9 | 81.6 |
| tree, `-U fn [^{]*\n` | **67.2** | 79.5 | 78.4 |
| tree, `-P (?<=pub )fn` | **55.2** | 78.0 | 80.4 |
| tree, `--sort path -l fn` | **55.0** | 153.9 | 83.5 |
| tree, `--stats 'fn '` | **62.9** | 77.7 | 79.0 |
| tree, `-q -v zzzz` | **3.0** | 5.7 | 3.3 |

- Treat gaps of a few percent as ties. `bgrep`'s output was not checked for the rows with options.
- Most of a tree search goes on opening and reading files, not on matching. veingrep is ahead there
  mainly because it reads with fewer threads (see below). That number was tuned on this one Mac.
  Other computers are untested.
- Start-up takes 1.4 ms, against 1.8 for ripgrep.

[bench/MUSE_BENCHMARKS.md](bench/MUSE_BENCHMARKS.md) has older measurements, including the first
version, which the Muse Glimmer model wrote.

## How it works

- `syntax.blood` reads a pattern in ripgrep's syntax, with Unicode classes.
- `regex.blood` turns it into a table of states, built only as the input needs it (a lazy DFA). It
  never backtracks, so patterns like `(a+)+b` cannot make it hang. When every match must contain some
  fixed text, it looks for that text first. Otherwise, and if the filter below does not help either,
  it scans four parts of the data in step, which keeps the processor busy while it waits for table
  lookups. A second table, run backwards, finds where a match starts.
- `filter.blood` handles patterns without fixed text, such as `-i error`, `TODO|FIXME` or
  `[a-z]{10,100}`. It works out which bytes can stand at the start of a match and tests 64 places at
  a time.
- `walk.blood`, `ignore.blood` and `types.blood` list folders in parallel and decide what to skip.
- `run.blood` reads and searches files in parallel. On macOS at most five threads open files at once,
  because more of them slow each other down inside the system. A file of 8 MiB or more that you name
  directly is split up and searched in parallel too, also for matches across lines. Output order
  stays the same between runs.
- `search.blood` and `print.blood` pick the lines and print them. `encoding.blood` converts other
  encodings. `flags.blood` has the options, and `main.blood` puts it all together.
- `encoding_tables.blood` and `type_list.blood` are generated by `tools/make_tables.py`.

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
python3 bench/options.py ./vg /path/to/rg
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
  unless the tests, `bench/parity.py` and the install script pass on all three, and `bench/options.py`
  on macOS and Linux. Pull requests run the same checks without publishing.
- After a full release, raise the version before the next push to `main`.
- Changes to only documents, `bench/` or `patches/` do not publish anything. The "Run workflow"
  button on GitHub's Actions page makes a prerelease at any time.
- To build the same archive yourself: `.github/build.sh 0.1.0-rc.1 macos-arm64 dist`
- The builds use the ordinary Blood library, without `patches/`.

Versions follow [semver](https://semver.org). Before 1.0, a change that breaks how `vg` is used raises
the middle number, and anything else raises the last.

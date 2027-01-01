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
| macOS | Apple silicon and Intel, macOS 15 or newer |
| Linux | x86-64 with AVX2, and ARM64 |
| Windows | x86-64 with AVX2, and ARM64 |

On Linux without glibc 2.34 or newer, such as Alpine and Debian 11, `install.sh` picks a `-musl`
build, which needs no libraries. The scripts check the download against its checksum, need no
administrator rights, and put `vg` in `~/.local/bin` (`%LOCALAPPDATA%\Programs\vg` on Windows, which
is added to your `PATH`). Set `VG_VERSION` or `VG_INSTALL_DIR` to choose another version or folder. To
uninstall, delete that file.

`vg --update` installs the newest release over the version you have. `vg` never looks for one by itself.
To try things earlier, name a channel; `VG_CHANNEL` does the same for the install scripts, and for every
`vg --update` if you keep it set.

| Command | Installs the newest |
|---|---|
| `vg --update` | release, unless what you have is newer |
| `vg --update rc` | release or release candidate |
| `vg --update dev` | build of any kind; every change to `main` makes one |
| `vg --update stable` | release, even if what you have is newer |

The scripts also ask whether `grep` should run `vg` in new terminals. That adds one line to the startup
file of bash, zsh, fish or PowerShell. Scripts still get the real `grep`, except in PowerShell. `vg` takes
ripgrep's options, not grep's: `-r` means replace, for example. Set `VG_ALIAS_GREP` to `yes` or `no` to
not be asked.

They also ask whether `vg` should always use `--fancy` or `--icons` ([below](#nicer-output)). In bash,
zsh and fish that is an alias too. On Windows it is a settings file next to `vg.exe`, which
`VG_CONFIG_PATH` then names; to uninstall, delete both of those too. Set `VG_ALIAS_VG` to `fancy`, `icons` or `no` to not be asked.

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
| Nicer to look at | `--fancy`, `--icons`, `--tree` ([below](#nicer-output)); these are `vg`'s own |
| Order | `--sort`, `--sortr` |
| Other encodings | `-E shift_jis` and every other name that browsers know; UTF-16 with a byte-order mark is automatic |
| Compressed files | `-z` for gzip and zstd; bzip2, xz, LZMA, LZ4, Brotli and `.Z` if the program for it is installed |
| Any other format | `--pre COMMAND` runs a command on each file and searches its output |
| Settings | a file of options named by `VG_CONFIG_PATH` |
| Shell completions and man page | `--generate complete-zsh` (or `-bash`, `-fish`, `-powershell`), `--generate man` |

Exit codes: 0 = found, 1 = not found, 2 = bad option, bad pattern, or something could not be read.

### Nicer output

Three options, after [eza](https://eza.rocks), make the output nicer to look at. They are off unless
you ask for them, and a search without them does no extra work. In folders they take as long as the
same search without them. In one large file with a match on every line they can add a few
milliseconds, as every match is counted.

`--fancy` colors names by file type, says how much was found in each file, lines up the line numbers
and cuts long lines to fit the terminal, around the match (`-M 0` keeps them whole). With several
files, totals come last.

```
$ vg --fancy -C1 'fn push_summary|fn push_binary' search.blood
search.blood  2 matches
   973 │ /// The one-line result of `-l`, `-c` and the like.
   974 │ pub fn push_summary(m: Matcher, path: str, n: u64, mut out: std.bytes.Bytes) {
   975 │     let p: Print = m.print
     ⋮
  1154 │
  1155 │ pub fn push_binary(mut out: std.bytes.Bytes, p: Print, path: str, at: u64, skipped: bool) {
  1156 │     if p.fancy.is_some() { out.push_str("  ") } else if p.path { push_path(mut out, p, path); out.push_str(": ") }
```

`--tree` prints the files as a tree, with the number of matches in each file and folder. With `-l` or
`--files` it prints only the names.

```
$ vg --tree path_separator -g '*.blood'
9  .
1  ├── fancy.blood
2  ├── flags.blood
3  ├── main.blood
3  └── print.blood
```

`--icons` is `--fancy` with an icon before each name, and also works with `--tree`. The terminal has
to use a [Nerd Font](https://www.nerdfonts.com).

Like colors, `--fancy` and `--icons` do nothing when the output goes to a file or another program, so
that gets the same as without them. `--color=always` keeps them on, for example for `less -R`. A
`--tree` stays a tree, without icons.

To have it without typing it each time, make an alias, such as `alias vgf='vg --fancy'`. `--json`,
`--vimgrep` and `-0` are for other programs, so `--fancy` leaves them as they are.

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
| Large files searched in parallel (`bench/options.py`) | 210 of 210 |
| Random patterns with random options (`bench/options.py`, three runs) | 2,092 of 2,100 |
| Older targeted cases and random patterns (`bench/parity.py`) | 73 of 73, 1,000 of 1,000 |

`options.py` compares the output byte for byte, and leaves out four kinds of cases that differ on
purpose or in ways too rare to matter; they are listed in it. The random cases that differ, as far as
they were looked into, come from ripgrep: with `-P -r` it can cut a character such as `é` in half,
and with `-U` it forgets what was before a match.

## Speed

Median of 15 runs in milliseconds, on an Apple M5 Pro with files already in memory and output thrown
away. "Log" is one generated 53.7 MB file. "Tree" is the Blood repository, about 8,000 files. The
fastest time in each row is bold.

| Search | veingrep | ripgrep 15.2.0 | bgrep 0.1.9 |
|---|---|---|---|
| log, plain text `fn ` | **5.4** | 9.1 | 7.2 |
| log, plain text `worker` (every line) | **7.3** | 51.9 | 12.9 |
| log, `fn worker_[0-9]+` | **6.6** | 10.0 | 10.4 |
| log, `[a-z]{10,100}` (no matches) | **6.1** | 72.6 | 11.4 |
| log, no matches | 5.5 | 8.9 | **5.4** |
| log, `-c worker` | **5.7** | 19.6 | 7.0 |
| log, `-v worker` | **5.7** | 19.0 | 7.4 |
| log, `-o worker_[0-9]+` | **13.2** | 90.8 | 37.4 |
| log, `-r X worker` | **18.1** | 81.0 | 28.9 |
| log, `--json worker` | **9.9** | 331.8 | 113.8 |
| log, `-m10 worker` | 2.7 | 3.2 | **2.6** |
| log, `--stats -c worker` | **7.0** | 31.1 | 18.7 |
| log, `-U ok[^\n]*\n` | **42.7** | 77.1 | 394.1 |
| log, `-P worker_(?=1)` | **7.8** | 30.3 | 11.4 |
| log, `-E utf-16le -c x` | **45.8** | 47.1 | 84.3 |
| tree, plain text `fn ` | **57.6** | 77.5 | 79.3 |
| tree, `-l fn` | **52.6** | 78.1 | 78.7 |
| tree, `-c fn` | **55.4** | 77.8 | 78.8 |
| tree, `fn [a-z_]+\(` | **56.2** | 78.0 | 79.7 |
| tree, `[a-z]{10,100}` | **62.8** | 87.5 | 77.2 |
| tree, `--files` | **10.7** | 14.0 | 12.5 |
| tree, no matches | **54.5** | 78.8 | 79.1 |
| tree, `-i needs` | **58.8** | 78.8 | 80.1 |
| tree, `TODO\|FIXME` | **58.8** | 79.2 | 79.7 |
| tree, `-w let` | **67.7** | 80.7 | 80.0 |
| tree, `-C2 TODO` | **54.4** | 79.2 | 79.0 |
| tree, `-o [a-z]+_[a-z]+` | **86.3** | 114.0 | 301.6 |
| tree, `-r X 'fn '` | **66.4** | 80.0 | 80.1 |
| tree, `--json 'fn '` | **66.0** | 78.9 | 79.5 |
| tree, `--color always 'let '` | **64.8** | 76.1 | 79.1 |
| tree, `-tpy import` | **9.6** | 14.4 | 12.5 |
| tree, `-uuu 'fn '` | **62.8** | 79.4 | 82.4 |
| tree, `-U fn [^{]*\n` | **67.5** | 81.6 | 79.7 |
| tree, `-P (?<=pub )fn` | **59.9** | 79.0 | 81.3 |
| tree, `--sort path -l fn` | **55.2** | 157.6 | 83.7 |
| tree, `--stats 'fn '` | **62.4** | 77.9 | 78.7 |
| tree, `-q -v zzzz` | **3.3** | 5.3 | 3.7 |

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
- `search.blood` and `print.blood` pick the lines and print them, with `fancy.blood` for `--fancy`
  and `--tree`. `encoding.blood` converts other encodings. `flags.blood` has the options, and
  `main.blood` puts it all together.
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

- Each one has eight builds, plus `SHA256SUMS.txt`: ARM64 and x86-64 for macOS, Windows, Linux and
  Linux with musl. Nothing is published unless `bench/parity.py` and the install script pass for each
  one on its own kind of machine, and `bench/options.py` on macOS and Linux. The unit tests run on the
  machines that build, which leaves out Intel Macs and Windows on ARM. Pull requests run the same
  checks without publishing.
- After a full release, raise the version before the next push to `main`.
- Changes to only documents, `bench/` or `patches/` do not publish anything. The "Run workflow"
  button on GitHub's Actions page makes a prerelease at any time.
- To build the same archive yourself: `.github/build.sh 0.1.0-rc.1 macos-arm64 dist`
- The builds use the ordinary Blood library, without `patches/`.

Versions follow [semver](https://semver.org). Before 1.0, a change that breaks how `vg` is used raises
the middle number, and anything else raises the last.

## License

`vg` is free software under the [GNU Affero General Public License](LICENSE), version 3 or later. If you
share a program that uses its code, or run a changed version as an online service, you must share the
source code of that program under the same license.

You must also keep this credit, as [NOTICE](NOTICE) explains:

> Based on veingrep by Dylan aka mostwise, https://github.com/WickedSoftworks/veingrep

The files in `patches/` change Blood's standard library and are under its MIT License.

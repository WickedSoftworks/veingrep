# veingrep

A literal-only grep written in [Blood](https://blood-lang.org), built to
learn the language safely and to be measured against the workloads
promoted on blood-lang.org (bgrep vs ripgrep).

## Usage

```
veingrep [-l|--files-with-matches] [-c|--count] [-F] PATTERN [PATH]
veingrep [-E] PATTERN [PATH]        # regex when PATTERN has metacharacters
veingrep --files [PATH]
```

No PATH reads stdin. Exit codes: 0 = match, 1 = no match, 2 = bad usage.
Hidden files/directories (including `.git`) and symlinks are skipped;
binary files (NUL in the first 64 KiB) and non-UTF-8 files are skipped
in walks, like rg and bgrep. An explicitly named binary file prints
`binary file matches (found "\0" byte around offset N)` in Matches
mode. Directory searches honor `.gitignore` files at or below the
search root (basename, anchored, `**`, `*`, `?`, `[...]`, negation,
dir-only); explicitly named files bypass gitignore. Parent
`.gitignore` files above the search root, `.git/info/exclude`, and
global gitignore files are not read.

## Regex

`regex.blood` is a small backtracking engine (recursive-descent parser
into an AST, `match_all` enumerating end positions greedy-first, line
prefix jump via `std.bytes.find`). Supported: literals, `.`, classes
`[...]` with ranges/negation, `\d \w \s` (and negated), escapes, `* + ?`,
`{n} {n,} {n,m}`, alternation `|`, groups `(...)`, anchors `^ $`.
Not supported: backreferences, lookaround, `\b`, lazy quantifiers,
multiline patterns. `-F` forces literal, `-E` forces regex; otherwise
regex is auto-detected from metacharacters. A literal prefix jump is
used when safe (a quantified byte is excluded from the prefix — see
`literal_prefix`).


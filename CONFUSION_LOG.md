# Confusion log — veingrep development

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

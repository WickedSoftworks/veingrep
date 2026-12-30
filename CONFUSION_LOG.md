# Confusion log — veingrep development

For comparing a rewrite (e.g. Claude) against this implementation:
what tripped the model up, what was misleading, and what turned out
to matter. Dates are session-relative; all numbers are Apple M5 Pro,
medians, same machine.

## Language / toolchain traps (Blood 0.0.28)

- **`let mut` does not exist.** Locals are mutable until borrowed;
  `mut` goes only at call sites (`f(mut x)`). Patch tools and
  generators keep reintroducing `let mut` — re-run

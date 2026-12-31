# Design log

**Idea:** `vg` is written in Blood, so its own source code is the body it runs in.

**From lilac.su:** a landscape made of characters behind everything, tabs whose underlines follow
the scroll, text beside working panels, a color picker, one filled button, a footer drawn in
characters. Its scrolling and its footer work the same way here: sections that hold still while the
view travels, panels that swing in and decode, and loose letters that the pointer pushes away.
Behavior only; no text, art or code was taken.

**Rules**
- One effect: the heart and its vessels. Scrolling walks once around it. Everything on top is quiet.
- A panel turns flat when it is used. Commands that people copy never decode.
- Red marks blood, matches and the main button. Vessels returning to the heart are blue.
  Yellow and green are only for kinds of files in `--fancy` output.
- No decorative gradients, no emoji, no invented numbers. Every result shown is recorded from `vg`.
- Funnel Display for headings, Funnel Sans for text, Martian Mono for code.
- Short sentences. The jokes are about blood, and there are few of them.
- The text shows first. The background loads after it and never blocks it.

**Tokens:** the top of `src/style.css`. Each blood sets a hue, a chroma and two lightnesses.

**Turned down:** a centered headline over a small heart (it did not read as a heart); a separate
stylesheet file (it delayed the first paint); running `vg` itself in the search box (it needs a
WebAssembly build of Blood).

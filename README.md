# The vg website

This branch holds only the website. `vg` itself is on `main`. The two share no history, so don't merge them.

One page, built with Vite. No framework. Visitors load two packages: Lenis, which smooths the
scrolling, and Vercel Analytics, which counts visits without cookies.

```sh
bun install
bun run dev       # work on it
bun run build     # write dist/
bun run preview   # look at dist/
```

- `index.html`, `src/style.css` and `src/main.js` are the page and its panels.
- `src/field.js` and `src/veins.js` draw the background: a heart and vessels, lit onto `vg`'s source code with WebGL.
- `src/stage.js` ties that background to the scrolling. `VIEWS` at its top says where each section looks from.
- `src/decode.js` is the text that settles out of random letters. `src/word.js` is the name in the footer.
- With reduced motion, or without WebGL, the page scrolls normally and nothing tilts, decodes or springs.
- `src/search-worker.js` runs the search box. It uses the browser's regex engine, not `vg`'s.
- `src/recorded.js` and `src/source.txt` are written by `record.py`. They hold what `vg` really printed.
  After changing `vg`'s output, run `python3 record.py PATH_TO_VG PATH_TO_ITS_SOURCE`, where the second is a checkout of `main`.
- The timings in `src/main.js` and `index.html` are copied by hand. They come from the searches in `bench/bench.py`
  on `main`, with both versions of ripgrep taking turns in one run, so they differ a little from the README there.

## Hosting

On Vercel, import the repository and set the production branch to `site`. `vercel.json` has the rest,
including the redirects that make `/install.sh` and `/install.ps1` work. So that pushes to other
branches don't start a build, set the Ignored Build Step to `[ "$VERCEL_GIT_COMMIT_REF" != "site" ]`.
Then add the domain `veingrep.wickedsoft.works`. Visits are counted once Analytics is turned on in
the project's dashboard and the site has been deployed again.

To move to another domain, replace `veingrep.wickedsoft.works` in `index.html`,
`public/robots.txt` and `public/sitemap.xml`. The install commands follow the canonical link in
`index.html`.

The fonts are Funnel Display, Funnel Sans and Martian Mono, under the SIL Open Font License
(`public/fonts`). Lenis and Vercel Analytics are under the MIT License
(`public/lenis-license.txt`, `public/vercel-analytics-license.txt`).

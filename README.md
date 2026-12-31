# The vg website

One page, built with Vite. No framework, and no packages in what visitors load.

```sh
bun install
bun run dev       # work on it
bun run build     # write dist/
bun run preview   # look at dist/
```

- `index.html`, `src/style.css` and `src/main.js` are the page and its panels.
- `src/field.js` and `src/veins.js` draw the background: a heart and vessels, lit onto `vg`'s source code with WebGL.
- `src/search-worker.js` runs the search box. It uses the browser's regex engine, not `vg`'s.
- `src/recorded.js` and `src/source.txt` are written by `record.py`. They hold what `vg` really printed.
  After changing `vg`'s output, run `python3 record.py PATH_TO_VG`.
- The timings are copied by hand from the main README into `src/main.js` and `index.html`.

## Hosting

On Vercel, import the repository and set the root directory to `site`. `vercel.json` has the rest,
including the redirects that make `/install.sh` and `/install.ps1` work. Then add the domain
`veingrep.wickedsoft.works`.

To move to another domain, replace `veingrep.wickedsoft.works` in `index.html`,
`public/robots.txt` and `public/sitemap.xml`. The install commands follow the canonical link in
`index.html`.

The fonts are Funnel Display, Funnel Sans and Martian Mono, under the SIL Open Font License
(`public/fonts`).

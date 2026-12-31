import { defineConfig } from "vite";

/** Puts the styles in each page, so the first paint waits for one file only. */
const stylesInPage = {
  name: "styles-in-page",
  enforce: "post",
  generateBundle(_, bundle) {
    const files = Object.values(bundle);
    for (const style of files.filter((file) => file.fileName.endsWith(".css"))) {
      for (const page of files.filter((file) => file.fileName.endsWith(".html"))) {
        page.source = page.source.replace(new RegExp(`<link rel="stylesheet"[^>]*${style.fileName}[^>]*>`), () => `<style>${style.source}</style>`);
        if (page.source.includes(style.fileName)) this.error(`${page.fileName} still links to ${style.fileName}`);
      }
      delete bundle[style.fileName];
    }
  },
};

export default defineConfig({
  build: { target: "es2022", rolldownOptions: { input: ["index.html", "404.html"] } },
  worker: { format: "es" },
  plugins: [stylesInPage],
});

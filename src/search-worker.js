// Runs a pattern over the source and the page's own text. It is a worker so
// that a pattern the browser cannot finish can be stopped from outside.

let source = "";

function find(pattern, text) {
  const ranges = [];
  for (const { index, 0: found } of text.matchAll(pattern)) {
    if (found) ranges.push(index, index + found.length);
  }
  return new Uint32Array(ranges);
}

onmessage = ({ data }) => {
  if (data.source) {
    source = data.source;
    return;
  }
  let pattern;
  try {
    pattern = new RegExp(data.query, "gm");
  } catch (error) {
    postMessage({ id: data.id, error: error.message.replace(/^Invalid regular expression: (\/.*\/\w*: )?/, "") });
    return;
  }
  const start = performance.now();
  const inSource = data.query ? find(pattern, source) : new Uint32Array();
  const inPage = data.query ? find(pattern, data.page) : new Uint32Array();
  postMessage({ id: data.id, inSource, inPage, took: performance.now() - start });
};

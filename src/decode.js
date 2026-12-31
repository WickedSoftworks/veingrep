// Text that settles out of random letters, a character at a time.

const LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";
const settled = new WeakMap();

/** What a text node says once it has settled. */
export const textOf = (node) => settled.get(node) ?? node.data;

/** Decodes every text node inside `elements`, then calls `done`. */
export function decode(elements, done, { duration = 560, stagger = 45 } = {}) {
  const jobs = [];
  elements.forEach((element, i) => {
    const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      if (settled.has(node) || !node.data.trim()) continue;
      settled.set(node, node.data);
      jobs.push({ node, text: node.data, delay: Math.min(i * stagger, 500) });
    }
    // Keeps the row from reflowing while its letters change width.
    if (element.matches(".pick span")) element.style.width = `${element.offsetWidth}px`;
  });
  const start = performance.now();
  requestAnimationFrame(function step(now) {
    let left = 0;
    for (const job of jobs) {
      if (job.ended) continue;
      const known = Math.max(0, (now - start - job.delay) / duration) * job.text.length;
      job.ended = known >= job.text.length;
      job.node.data = job.ended ? job.text : job.text.replace(/[A-Za-z0-9]/g, (letter, at) => (at < known ? letter : LETTERS[Math.floor(Math.random() * 52)]));
      if (job.ended) settled.delete(job.node);
      else left++;
    }
    if (left) return requestAnimationFrame(step);
    for (const element of elements) if (element.matches(".pick span")) element.style.width = "";
    done();
  });
}

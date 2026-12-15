// After `vite build`: write dist/sw.js with the list of built files and a version made from
// their contents, so a new build replaces the old cache and an unchanged one keeps it.
import { createHash } from "node:crypto";
import { readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";

const dist = new URL("../dist/", import.meta.url).pathname;
const walk = (d) => readdirSync(d).flatMap((f) => (statSync(join(d, f)).isDirectory() ? walk(join(d, f)) : [join(d, f)]));
const files = walk(dist).filter((f) => !f.endsWith("sw.js")).sort();
const hash = createHash("sha256");
for (const f of files) hash.update(relative(dist, f)).update(readFileSync(f));
const urls = ["./", ...files.map((f) => `./${relative(dist, f)}`)];
const template = readFileSync(new URL("../sw.template.js", import.meta.url), "utf8");
writeFileSync(join(dist, "sw.js"), template.replace("__VERSION__", hash.digest("hex").slice(0, 12)).replace("__FILES__", JSON.stringify(urls)));
const bytes = files.reduce((n, f) => n + statSync(f).size, 0);
console.log(`sw.js: ${urls.length} files precached, ${(bytes / 1024).toFixed(1)} KB in total`);

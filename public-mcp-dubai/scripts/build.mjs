import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';

process.chdir(fileURLToPath(new URL('..', import.meta.url)));
const manifest = JSON.parse(await readFile('scripts/datasets.json', 'utf8'));
const hash = data => createHash('sha256').update(data).digest('hex');
const inputs = {};
async function record(file) {
  const data = await readFile(file);
  inputs[file] = hash(data);
  return data.toString();
}

// Pin the five audited datasets to the release, including in shallow checkouts.
const datasets = Object.entries(manifest.domains).map(([name, sha]) => {
  const file = '../src/mcp_dubai/biz/_data/' + name + '.json';
  return [file, sha];
});
for (const [file, sha] of datasets) {
  await record(file);
  if (inputs[file] !== sha) throw new Error('Review the updated dataset before release: ' + file);
}
for (const file of ['package.json', 'package-lock.json', 'scripts/datasets.json', 'scripts/build.mjs', 'THIRD-PARTY-LICENSE.txt', 'wrangler.jsonc']) await record(file);

const settings = {bundle: true, format: 'esm', platform: 'browser', target: 'es2022', metafile: true};
const ui = await build({...settings, entryPoints: ['src/ui.js'], write: false, minify: true});
const icon = await record('../brand/icon.svg');
const page = (await record('src/ui.html'))
  .replace('__APP_ICON__', () => icon)
  .replace('__UI_SCRIPT__', () => ui.outputFiles[0].text.replaceAll('</script', '<\\/script'));
await mkdir('dist', {recursive: true});
await writeFile('dist/explorer.html', page);
const worker = await build({...settings, entryPoints: ['src/index.js'], outfile: 'dist/worker.js',
  loader: {'.html': 'text', '.svg': 'text'}});
for (const result of [ui, worker]) {
  const files = Object.keys(result.metafile.inputs);
  const packs = files.filter(file => file.startsWith('../src/'));
  if (packs.length !== datasets.length || !datasets.every(([file]) => packs.includes(file))) {
    throw new Error('Server and explorer must both use the five reviewed datasets.');
  }
  for (const file of files.filter(file => file.startsWith('src/'))) await record(file);
}
const output = hash(await readFile('dist/worker.js'));
const provenance = {sourceCommit: manifest.sourceCommit, version: manifest.version, inputs, output};
await writeFile('dist/provenance.json', JSON.stringify(provenance, null, 2) + '\n');
console.log('Built public reference Worker with MCP-Dubai ' + manifest.version);

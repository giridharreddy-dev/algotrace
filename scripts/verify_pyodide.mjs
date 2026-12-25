import { readdir, readFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { loadPyodide } from '../dist-browser/pyodide/pyodide.mjs';

const distDir = resolve('dist-browser');
const pythonPkgDir = join(distDir, 'python', 'algotrace');
const catalogJson = JSON.parse(await readFile(join(distDir, 'catalog.json'), 'utf8'));
const workerSrc = await readFile(join(distDir, 'engine-worker.mjs'), 'utf8');

const pyodide = await loadPyodide({ indexURL: join(distDir, 'pyodide') + '/' });
pyodide.FS.mkdirTree('/app/algotrace');

const pyFiles = (await readdir(pythonPkgDir)).filter(f => f.endsWith('.py'));
for (const file of pyFiles) {
  if (!workerSrc.includes(`'${file}'`) && !workerSrc.includes(`"${file}"`)) {
    throw new Error(`engine-worker.mjs does not load bundled module '${file}'.`);
  }
  const content = await readFile(join(pythonPkgDir, file), 'utf8');
  pyodide.FS.writeFile(`/app/algotrace/${file}`, content);
}

const summaryJson = await pyodide.runPythonAsync(`
import json, sys
sys.path.insert(0, '/app')
from algotrace.algorithms import CATALOG, run_algorithm

total = len(CATALOG)
failures = []
for key, spec in CATALOG.items():
    values = [1, 2, 3, 4, 5] if spec.sorted_input else [4, 1, 3, 2, 5]
    try:
        out = run_algorithm(key, values=values, target=3, trace_limit=20)
        assert out['events'][0]['kind'] == 'start'
        assert out['events'][-1]['kind'] == 'complete'
        json.dumps(out, allow_nan=False)
    except Exception as exc:
        failures.append(f"{key}: {type(exc).__name__}: {exc}")

json.dumps({"total": total, "failures": failures})
`);

const summary = JSON.parse(summaryJson);
if (summary.total !== Object.keys(catalogJson).length) {
  throw new Error(`Pyodide CATALOG count (${summary.total}) differs from catalog.json (${Object.keys(catalogJson).length}).`);
}
if (summary.failures.length) {
  throw new Error(`Pyodide execution failures:\n${summary.failures.join('\n')}`);
}
console.log(`Pyodide WASM verified all ${summary.total} algorithms (${pyFiles.length} modules).`);

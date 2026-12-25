import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {existsSync} from 'node:fs';
import {resolve} from 'node:path';

import {buildPrediction, gradePrediction} from '../algotrace/web/learning.mjs';
import {
  CATEGORY_ORDER,
  buildCategoryCounts,
  computeGraphLayout,
  renderGraph,
  renderTable,
  renderStructure,
  validateStructuredInputs,
} from '../algotrace/web/renderers.mjs';

function makeFakeDoc() {
  class FakeClassList {
    constructor(el) { this.el = el; }
    add(...tokens) {
      const set = new Set((this.el.className || '').split(/\s+/).filter(Boolean));
      tokens.forEach(t => set.add(t));
      this.el.className = [...set].join(' ');
    }
    contains(token) {
      return (this.el.className || '').split(/\s+/).includes(token);
    }
  }
  class FakeNode {
    constructor(tag, ns = null) {
      this.tagName = tag;
      this.ns = ns;
      this.children = [];
      this.attributes = {};
      this.style = {};
      this._text = '';
      this.classList = new FakeClassList(this);
    }
    set className(val) { this.attributes.class = val; }
    get className() { return this.attributes.class || ''; }
    set textContent(val) { this._text = String(val); this.children = []; }
    get textContent() {
      return this.children.length ? this.children.map(c => c.textContent).join('') : this._text;
    }
    setAttribute(k, v) { this.attributes[k] = String(v); }
    append(...nodes) { this.children.push(...nodes); }
    replaceChildren(...nodes) { this.children = [...nodes]; }
    findAll(pred) {
      const out = [];
      if (pred(this)) out.push(this);
      for (const c of this.children) {
        if (c instanceof FakeNode) out.push(...c.findAll(pred));
      }
      return out;
    }
  }
  return {
    createElement: tag => new FakeNode(tag),
    createElementNS: (ns, tag) => new FakeNode(tag, ns),
  };
}

test('category counts preserve canonical syllabus order', () => {
  const catalog = {
    bubble: {category: 'sort'},
    quick: {category: 'sort'},
    bfs_graph: {category: 'graph_tsp'},
    rsa: {category: 'crypto_math'},
  };
  const summary = buildCategoryCounts(catalog);
  assert.deepEqual(summary, [
    {id: 'sort', label: 'Sorting', count: 2},
    {id: 'graph_tsp', label: 'Graphs & TSP', count: 1},
    {id: 'crypto_math', label: 'Cryptography & Number Theory', count: 1},
  ]);
  assert.equal(CATEGORY_ORDER.length, 13);
});

test('renderGraph draws directed weighted SVG edges, arrow markers, and node states', () => {
  const doc = makeFakeDoc();
  const root = doc.createElement('div');
  renderGraph(root, {
    nodes: ['S', 'A', 'G'],
    edges: [{u: 'S', v: 'A', weight: 4}, {u: 'A', v: 'G', weight: 2}],
    directed: true,
    weighted: true,
    active_nodes: ['A'],
    active_edges: [['S', 'A']],
    visited_nodes: ['S'],
    frontier_nodes: ['G'],
    colors: {S: 0},
  }, doc);

  const svgs = root.findAll(n => n.tagName === 'svg');
  assert.equal(svgs.length, 1);
  const lines = root.findAll(n => n.tagName === 'line');
  assert.equal(lines.length, 2);
  assert.ok(lines[0].className.includes('active'));
  assert.equal(lines[0].attributes['marker-end'], 'url(#algotrace-arrow-active)');
  const weights = root.findAll(n => (n.className || '').includes('graph-weight'));
  assert.deepEqual(weights.map(w => w.textContent), ['4', '2']);
  const activeGroups = root.findAll(n => (n.className || '').includes('graph-node') && n.className.includes('active'));
  assert.equal(activeGroups.length, 1);
});

test('renderGraph handles empty graph gracefully and computeGraphLayout scales coordinates', () => {
  const doc = makeFakeDoc();
  const root = doc.createElement('div');
  renderGraph(root, {nodes: [], edges: []}, doc);
  assert.match(root.textContent, /Empty graph/);

  const coords = computeGraphLayout(['A', 'B'], {A: [0, 0], B: [10, 10]});
  assert.ok(coords.A.x < coords.B.x);
  assert.ok(coords.A.y < coords.B.y);
});

test('renderTable renders headers, row_labels, formatted numbers, and active_cells', () => {
  const doc = makeFakeDoc();
  const root = doc.createElement('div');
  renderTable(root, {
    headers: ['w=0', 'w=1', 'w=2'],
    row_labels: ['i=0', 'i=1'],
    rows: [[0, 0, 0], [0, 1.5, 4]],
    active_cells: [[1, 2]],
  }, doc);

  const activeCells = root.findAll(n => n.tagName === 'td' && n.className.includes('active-cell'));
  assert.equal(activeCells.length, 1);
  assert.equal(activeCells[0].textContent, '4');
  const rowHeaders = root.findAll(n => n.tagName === 'th' && n.className.includes('row-header'));
  assert.deepEqual(rowHeaders.map(h => h.textContent), ['i=0', 'i=1']);
});

test('renderStructure supports linked lists, stacks, hanoi pegs, boards, and geometry points', () => {
  const doc = makeFakeDoc();
  const root = doc.createElement('div');

  renderStructure(root, {
    struct_type: 'linked_list',
    items: [10, 20, 30],
    pointers: {head: 0, curr: 1, tail: 2},
    active_indices: [1],
  }, doc);
  assert.equal(root.findAll(n => n.className.includes('struct-arrow')).length, 2);
  assert.equal(root.findAll(n => n.className.includes('struct-node') && n.className.includes('active')).length, 1);

  renderStructure(root, {
    struct_type: 'hanoi',
    items: [{name: 'Source', discs: [3, 2]}, {name: 'Aux', discs: []}, {name: 'Target', discs: [1]}],
    active_indices: [2],
  }, doc);
  assert.equal(root.findAll(n => n.className.includes('hanoi-disc')).length, 3);

  renderStructure(root, {
    struct_type: 'board',
    items: [['Q', '.'], ['.', '.']],
    active_indices: [0],
  }, doc);
  assert.equal(root.findAll(n => n.className.includes('board-cell')).length, 4);

  renderStructure(root, {
    struct_type: 'points',
    items: [[0, 0], [5, 0], [2, 4]],
    hull: [[0, 0], [5, 0], [2, 4]],
    bounds: {minX: 0, maxX: 5, minY: 0, maxY: 4},
    active_indices: [2],
  }, doc);
  assert.equal(root.findAll(n => n.tagName === 'path').length, 1);
  assert.equal(root.findAll(n => n.tagName === 'circle').length, 3);
});

test('validateStructuredInputs enforces client bounds and JSON correctness', () => {
  const g = validateStructuredInputs('graph', {graphText: '{"nodes":["A","B"],"edges":[["A","B",1]]}'});
  assert.equal(g.graph.nodes.length, 2);
  assert.throws(() => validateStructuredInputs('graph', {graphText: '{bad'}), /Graph JSON is invalid/);
  assert.throws(() => validateStructuredInputs('text_pair', {text: 'x'.repeat(129), pattern: 'a'}), /128/);
  const ds = validateStructuredInputs('dataset', {datasetText: '[[1,2],[3,4]]', paramsText: '{"k":2}'});
  assert.equal(ds.dataset.length, 2);
  assert.equal(ds.params.k, 2);
});

function findPythonWithAlgotrace() {
  const candidates = [
    process.env.PYTHON,
    resolve('.venv/Scripts/python.exe'),
    resolve('.venv/bin/python'),
    'python3',
    'python',
    'py',
  ].filter(Boolean);
  for (const cmd of candidates) {
    if ((cmd.includes('/') || cmd.includes('\\')) && !existsSync(cmd)) continue;
    const probe = spawnSync(cmd, ['-c', 'import algotrace.algorithms'], {encoding: 'utf8'});
    if (probe.status === 0) return cmd;
  }
  return null;
}

const SVG_GEOM_ATTRS = ['viewBox', 'x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'r', 'd'];

test('all 401 catalog algorithms render cleanly across all 5 visualizers and prediction mode', () => {
  const pythonCmd = findPythonWithAlgotrace();
  assert.ok(pythonCmd, 'A Python interpreter with algotrace importable is required for catalog renderer tests.');

  const script = `
import json
from algotrace.algorithms import CATALOG, run_algorithm

for key, spec in CATALOG.items():
    mode = "grid" if spec.category == "ai" and spec.input_mode == "array" else spec.input_mode
    defaults = spec.defaults or {}
    if mode == "array":
        vals = list(defaults["values"]) if "values" in defaults else ([1, 2, 3, 4, 5] if spec.sorted_input else [4, 1, 3, 2, 5])
    else:
        vals = []
    targ = spec.parameter_default if (spec.category == "search" or spec.parameter) else None
    run = run_algorithm(key, values=vals, target=targ, trace_limit=500)
    print(json.dumps({
        "key": key,
        "spec": {
            "category": spec.category,
            "view": spec.view,
            "input_mode": spec.input_mode,
            "defaults": defaults,
        },
        "run": run,
    }, allow_nan=False))
`.trim();

  const proc = spawnSync(pythonCmd, ['-c', script], {
    encoding: 'utf8',
    maxBuffer: 128 * 1024 * 1024,
  });
  assert.equal(proc.status, 0, `Python catalog export failed: ${proc.stderr}`);

  const lines = proc.stdout.trim().split(/\r?\n/).filter(Boolean);
  assert.equal(lines.length, 401, `Expected 401 algorithms, got ${lines.length}`);

  const doc = makeFakeDoc();
  const root = doc.createElement('div');
  const viewCounts = {array: 0, grid: 0, graph: 0, table: 0, structure: 0};
  let renderedEvents = 0;
  let predictionChecks = 0;

  for (const line of lines) {
    const {key, spec, run} = JSON.parse(line);
    const inputMode = spec.category === 'ai' && (spec.input_mode || 'array') === 'array' ? 'grid' : (spec.input_mode || 'array');
    const view = spec.category === 'ai' && (spec.view || 'array') === 'array' ? 'grid' : (spec.view || 'array');
    assert.ok(view in viewCounts, `${key} has unknown effective view ${view}`);
    viewCounts[view] += 1;

    if (inputMode === 'graph' && spec.defaults?.graph) {
      validateStructuredInputs('graph', {graphText: JSON.stringify(spec.defaults.graph)});
    } else if (inputMode === 'text_pair') {
      validateStructuredInputs('text_pair', {text: spec.defaults?.text ?? '', pattern: spec.defaults?.pattern ?? ''});
    } else if (inputMode === 'dataset') {
      validateStructuredInputs('dataset', {
        datasetText: JSON.stringify(spec.defaults?.dataset ?? []),
        paramsText: JSON.stringify(spec.defaults?.params ?? {}),
      });
    } else if (inputMode === 'params') {
      validateStructuredInputs('params', {paramsText: JSON.stringify(spec.defaults?.params ?? {})});
    }

    assert.ok(Array.isArray(run.events) && run.events.length >= 2, `${key} emitted fewer than 2 events`);
    for (let idx = 0; idx < run.events.length; idx++) {
      const ev = run.events[idx];
      renderedEvents += 1;

      if (view === 'graph') {
        renderGraph(root, ev.state, doc);
        assert.ok(root.children.length > 0, `${key}[${idx}] renderGraph produced empty output`);
        for (const node of root.findAll(() => true)) {
          for (const attr of SVG_GEOM_ATTRS) {
            if (node.attributes[attr] !== undefined) {
              assert.doesNotMatch(
                node.attributes[attr],
                /\b(?:NaN|undefined|Infinity)\b/,
                `${key}[${idx}] invalid SVG ${attr}=${node.attributes[attr]}`,
              );
            }
          }
        }
      } else if (view === 'table') {
        renderTable(root, ev.state, doc);
        assert.ok(root.children.length > 0, `${key}[${idx}] renderTable produced empty output`);
        const tds = root.findAll(n => n.tagName === 'td');
        for (const td of tds) {
          assert.notEqual(td.textContent, 'NaN', `${key}[${idx}] emitted raw NaN cell`);
          assert.notEqual(td.textContent, 'undefined', `${key}[${idx}] emitted undefined cell`);
        }
      } else if (view === 'structure') {
        renderStructure(root, ev.state, doc);
        assert.ok(root.children.length > 0, `${key}[${idx}] renderStructure produced empty output`);
        for (const node of root.findAll(() => true)) {
          if (node.style.width !== undefined) {
            assert.doesNotMatch(String(node.style.width), /\b(?:NaN|undefined|Infinity)\b/, `${key}[${idx}] bad width ${node.style.width}`);
          }
          for (const attr of SVG_GEOM_ATTRS) {
            if (node.attributes[attr] !== undefined) {
              assert.doesNotMatch(
                node.attributes[attr],
                /\b(?:NaN|undefined|Infinity)\b/,
                `${key}[${idx}] invalid structure SVG ${attr}=${node.attributes[attr]}`,
              );
            }
          }
        }
      } else if (view === 'grid') {
        assert.ok(run.grid && run.grid.rows > 0 && run.grid.cols > 0, `${key} invalid grid dimensions`);
        const [sr, sc] = run.grid.start;
        const [gr, gc] = run.grid.goal;
        assert.ok(sr >= 0 && sr < run.grid.rows && sc >= 0 && sc < run.grid.cols, `${key} invalid start`);
        assert.ok(gr >= 0 && gr < run.grid.rows && gc >= 0 && gc < run.grid.cols, `${key} invalid goal`);
      } else {
        assert.ok(Array.isArray(ev.array), `${key}[${idx}] array view missing array`);
        const min = ev.array.length ? Math.min(...ev.array) : 0;
        const span = ev.array.length ? (Math.max(...ev.array) - min || 1) : 1;
        for (const v of ev.array) {
          assert.ok(Number.isFinite(v), `${key}[${idx}] non-finite bar value ${v}`);
          const pct = 22 + 78 * (v - min) / span;
          assert.ok(Number.isFinite(pct) && pct >= 22 && pct <= 100, `${key}[${idx}] invalid bar height ${pct}`);
        }
      }

      if (idx > 0) {
        const pred = buildPrediction(run, idx);
        if (pred) {
          predictionChecks += 1;
          assert.ok(Array.isArray(pred.choices) && pred.choices.length >= 2, `${key}[${idx}] prediction choices < 2`);
          assert.equal(new Set(pred.choices).size, pred.choices.length, `${key}[${idx}] duplicate prediction choices`);
          assert.ok(pred.choices.includes(pred.answer), `${key}[${idx}] answer ${pred.answer} missing from choices`);
          const graded = gradePrediction(pred, pred.answer);
          assert.equal(graded.correct, true, `${key}[${idx}] grading correct answer failed`);
        }
      }
    }
  }

  for (const [view, count] of Object.entries(viewCounts)) {
    assert.ok(count > 0, `Expected at least one algorithm for view ${view}`);
  }
  assert.ok(renderedEvents > 4000, `Expected >4000 rendered events across catalog, got ${renderedEvents}`);
  assert.ok(predictionChecks > 100, `Expected >100 generated prediction prompts, got ${predictionChecks}`);
});

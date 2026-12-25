import test from 'node:test';
import assert from 'node:assert/strict';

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

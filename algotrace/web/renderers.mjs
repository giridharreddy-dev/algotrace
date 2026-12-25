'use strict';

export const VIEW_KINDS = ['array', 'grid', 'graph', 'table', 'structure'];

export const CATEGORY_ORDER = [
  ['sort', 'Sorting'],
  ['search', 'Searching'],
  ['array', 'Arrays'],
  ['list_stack_queue', 'Linked Lists, Stacks & Queues'],
  ['tree_heap', 'Trees & Heaps'],
  ['graph_tsp', 'Graphs & TSP'],
  ['design', 'Design Techniques'],
  ['ai', 'AI Search & Logic'],
  ['ml', 'Machine Learning'],
  ['crypto_math', 'Cryptography & Number Theory'],
  ['network', 'Computer Networks'],
  ['string', 'String Matching'],
  ['os_geometry', 'OS, Geometry & Systems'],
];

export const GRAPH_PRESETS = {
  weighted_dag: {
    nodes: ['A', 'B', 'C', 'D', 'E', 'F'],
    edges: [['A', 'B', 4], ['A', 'C', 2], ['B', 'D', 5], ['C', 'B', 1], ['C', 'D', 8], ['C', 'E', 10], ['D', 'E', 2], ['D', 'F', 6], ['E', 'F', 3]],
    directed: true,
    start: 'A',
    goal: 'F',
  },
  undirected_mst: {
    nodes: ['A', 'B', 'C', 'D', 'E'],
    edges: [['A', 'B', 2], ['A', 'C', 3], ['B', 'C', 1], ['B', 'D', 4], ['C', 'E', 5], ['D', 'E', 2]],
    directed: false,
    start: 'A',
    goal: 'E',
  },
  flow_network: {
    nodes: ['S', 'A', 'B', 'C', 'D', 'T'],
    edges: [['S', 'A', 10], ['S', 'B', 8], ['A', 'C', 7], ['A', 'B', 2], ['B', 'D', 9], ['C', 'T', 10], ['D', 'C', 4], ['D', 'T', 10]],
    directed: true,
    start: 'S',
    goal: 'T',
  },
};

export function buildCategoryCounts(catalog) {
  const counts = new Map();
  for (const spec of Object.values(catalog || {})) {
    counts.set(spec.category, (counts.get(spec.category) || 0) + 1);
  }
  return CATEGORY_ORDER
    .filter(([id]) => counts.has(id))
    .map(([id, label]) => ({id, label, count: counts.get(id)}));
}

export function validateStructuredInputs(mode, raw) {
  if (mode === 'graph') {
    let parsed;
    try {
      parsed = typeof raw.graphText === 'string' ? JSON.parse(raw.graphText || '{}') : raw.graph;
    } catch {
      throw new Error('Graph JSON is invalid. Expected {"nodes":[...],"edges":[...]}.');
    }
    if (!parsed || !Array.isArray(parsed.nodes) || parsed.nodes.length > 16) {
      throw new Error('Graph JSON must contain a "nodes" array with at most 16 vertices.');
    }
    if (!Array.isArray(parsed.edges) || parsed.edges.length > 64) {
      throw new Error('Graph JSON must contain an "edges" array with at most 64 edges.');
    }
    return {graph: parsed};
  }

  if (mode === 'text_pair') {
    const text = String(raw.text ?? '');
    const pattern = String(raw.pattern ?? '');
    if (text.length > 128 || pattern.length > 128) {
      throw new Error('Text and pattern/key must each be at most 128 characters.');
    }
    return {text, pattern};
  }

  if (mode === 'dataset') {
    let parsed;
    try {
      parsed = typeof raw.datasetText === 'string' ? JSON.parse(raw.datasetText || '[]') : raw.dataset;
    } catch {
      throw new Error('Dataset JSON is invalid. Expected a JSON array of records or rows.');
    }
    if (!Array.isArray(parsed) || parsed.length > 48) {
      throw new Error('Dataset must be a JSON array with at most 48 rows.');
    }
    return {dataset: parsed, params: parseOptionalParams(raw.paramsText)};
  }

  if (mode === 'params') {
    return {params: parseOptionalParams(raw.paramsText)};
  }

  return {};
}

function parseOptionalParams(paramsText) {
  if (paramsText == null || !String(paramsText).trim()) return {};
  let parsed;
  try {
    parsed = typeof paramsText === 'string' ? JSON.parse(paramsText) : paramsText;
  } catch {
    throw new Error('Parameters JSON is invalid. Expected a JSON object.');
  }
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    throw new Error('Parameters must be a JSON object.');
  }
  return parsed;
}

export function computeGraphLayout(nodes, positions = null, width = 640, height = 320) {
  const ids = (nodes || []).map(node => (typeof node === 'object' ? String(node.id) : String(node)));
  const coords = {};
  if (!ids.length) return coords;

  if (positions && typeof positions === 'object' && ids.every(id => Array.isArray(positions[id]) && positions[id].length === 2)) {
    const xs = ids.map(id => Number(positions[id][0]));
    const ys = ids.map(id => Number(positions[id][1]));
    const minX = Math.min(...xs), maxX = Math.max(...xs);
    const minY = Math.min(...ys), maxY = Math.max(...ys);
    const spanX = maxX - minX || 1, spanY = maxY - minY || 1;
    ids.forEach((id, i) => {
      coords[id] = {
        x: Math.round(70 + ((xs[i] - minX) / spanX) * (width - 140)),
        y: Math.round(50 + ((ys[i] - minY) / spanY) * (height - 100)),
      };
    });
    return coords;
  }

  const cx = width / 2, cy = height / 2;
  const rx = Math.min(width * 0.36, 220), ry = Math.min(height * 0.36, 115);
  ids.forEach((id, idx) => {
    if (ids.length === 1) {
      coords[id] = {x: cx, y: cy};
    } else {
      const angle = -Math.PI / 2 + (2 * Math.PI * idx) / ids.length;
      coords[id] = {
        x: Math.round(cx + rx * Math.cos(angle)),
        y: Math.round(cy + ry * Math.sin(angle)),
      };
    }
  });
  return coords;
}

function el(doc, tag, className = '', text = null) {
  const node = doc.createElement(tag);
  if (className) node.className = className;
  if (text !== null) node.textContent = String(text);
  return node;
}

function svgEl(doc, tag, attrs = {}) {
  const node = doc.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== undefined && v !== null) node.setAttribute(k, String(v));
  }
  return node;
}

const COLOR_PALETTE = ['#2563eb', '#059669', '#d97706', '#dc2626', '#7c3aed', '#0891b2', '#db2777'];

export function renderGraph(container, state, doc = globalThis.document) {
  container.replaceChildren();
  const nodes = state?.nodes || [];
  if (!nodes.length) {
    container.append(el(doc, 'div', 'empty-chart', 'Empty graph · add vertices to trace traversal'));
    return;
  }

  const width = 640, height = 320;
  const coords = computeGraphLayout(nodes, state?.positions || null, width, height);
  const svg = svgEl(doc, 'svg', {
    viewBox: `0 0 ${width} ${height}`,
    class: 'graph-svg',
    role: 'img',
    'aria-label': `Graph with ${nodes.length} vertices`,
  });

  const directed = Boolean(state?.directed);
  if (directed) {
    const defs = svgEl(doc, 'defs');
    const marker = svgEl(doc, 'marker', {
      id: 'algotrace-arrow',
      viewBox: '0 0 10 10',
      refX: '9',
      refY: '5',
      markerWidth: '6',
      markerHeight: '6',
      orient: 'auto-start-reverse',
    });
    marker.append(svgEl(doc, 'path', {d: 'M 0 1 L 10 5 L 0 9 z', fill: '#64748b'}));
    const activeMarker = svgEl(doc, 'marker', {
      id: 'algotrace-arrow-active',
      viewBox: '0 0 10 10',
      refX: '9',
      refY: '5',
      markerWidth: '6',
      markerHeight: '6',
      orient: 'auto-start-reverse',
    });
    activeMarker.append(svgEl(doc, 'path', {d: 'M 0 1 L 10 5 L 0 9 z', fill: '#2563eb'}));
    defs.append(marker, activeMarker);
    svg.append(defs);
  }

  const activeEdges = new Set();
  for (const edge of state?.active_edges || []) {
    if (Array.isArray(edge) && edge.length >= 2) {
      activeEdges.add(`${edge[0]}->${edge[1]}`);
      if (!directed) activeEdges.add(`${edge[1]}->${edge[0]}`);
    }
  }

  const nodeRadius = 21;
  for (const edge of state?.edges || []) {
    const u = String(edge.u ?? edge.from ?? edge[0]);
    const v = String(edge.v ?? edge.to ?? edge[1]);
    const p1 = coords[u], p2 = coords[v];
    if (!p1 || !p2) continue;
    const isActive = activeEdges.has(`${u}->${v}`);
    const dx = p2.x - p1.x, dy = p2.y - p1.y;
    const dist = Math.hypot(dx, dy) || 1;
    const ux = dx / dist, uy = dy / dist;
    const x1 = p1.x + ux * nodeRadius, y1 = p1.y + uy * nodeRadius;
    const x2 = p2.x - ux * (directed ? nodeRadius + 5 : nodeRadius), y2 = p2.y - uy * (directed ? nodeRadius + 5 : nodeRadius);
    const lineAttrs = {
      x1: Math.round(x1),
      y1: Math.round(y1),
      x2: Math.round(x2),
      y2: Math.round(y2),
      class: `graph-edge${isActive ? ' active' : ''}`,
    };
    if (directed) lineAttrs['marker-end'] = isActive ? 'url(#algotrace-arrow-active)' : 'url(#algotrace-arrow)';
    svg.append(svgEl(doc, 'line', lineAttrs));

    if (state?.weighted || edge.label !== undefined) {
      const mx = Math.round((p1.x + p2.x) / 2 - uy * 11);
      const my = Math.round((p1.y + p2.y) / 2 + ux * 11);
      const label = svgEl(doc, 'text', {x: mx, y: my, class: `graph-weight${isActive ? ' active' : ''}`});
      label.textContent = String(edge.label ?? edge.weight ?? '');
      svg.append(label);
    }
  }

  const activeNodes = new Set((state?.active_nodes || []).map(String));
  const visitedNodes = new Set((state?.visited_nodes || []).map(String));
  const frontierNodes = new Set((state?.frontier_nodes || []).map(String));
  const colors = state?.colors || {};

  for (const rawNode of nodes) {
    const id = typeof rawNode === 'object' ? String(rawNode.id) : String(rawNode);
    const labelText = typeof rawNode === 'object' ? String(rawNode.label ?? id) : id;
    const pt = coords[id];
    if (!pt) continue;
    const classes = ['graph-node'];
    if (visitedNodes.has(id)) classes.push('visited');
    if (frontierNodes.has(id)) classes.push('frontier');
    if (activeNodes.has(id)) classes.push('active');
    const g = svgEl(doc, 'g', {class: classes.join(' ')});
    const circleAttrs = {cx: pt.x, cy: pt.y, r: nodeRadius};
    if (colors[id] !== undefined) {
      const colorVal = colors[id];
      circleAttrs.fill = typeof colorVal === 'number' ? COLOR_PALETTE[Math.abs(colorVal) % COLOR_PALETTE.length] : String(colorVal);
    }
    g.append(svgEl(doc, 'circle', circleAttrs));
    const txt = svgEl(doc, 'text', {x: pt.x, y: pt.y + 4, class: 'graph-node-label'});
    txt.textContent = labelText.slice(0, 6);
    g.append(txt);
    svg.append(g);
  }

  container.append(svg);
}

function formatCellValue(cell) {
  if (cell === null || cell === undefined) return '—';
  if (typeof cell === 'number') return Number.isInteger(cell) ? String(cell) : cell.toFixed(4).replace(/\.?0+$/, '');
  if (typeof cell === 'object') return JSON.stringify(cell);
  return String(cell);
}

export function renderTable(container, state, doc = globalThis.document) {
  container.replaceChildren();
  const headers = state?.headers || [];
  const rows = state?.rows || [];
  if (!headers.length && !rows.length) {
    container.append(el(doc, 'div', 'empty-chart', 'No table rows emitted yet.'));
    return;
  }

  const activeSet = new Set((state?.active_cells || []).map(([r, c]) => `${r},${c}`));
  const table = el(doc, 'table', 'trace-table');
  const rowLabels = state?.row_labels || null;

  if (headers.length) {
    const thead = el(doc, 'thead');
    const headRow = el(doc, 'tr');
    if (rowLabels) headRow.append(el(doc, 'th', 'row-corner', '#'));
    for (const header of headers) {
      headRow.append(el(doc, 'th', '', String(header)));
    }
    thead.append(headRow);
    table.append(thead);
  }

  const tbody = el(doc, 'tbody');
  rows.forEach((row, r) => {
    const tr = el(doc, 'tr');
    if (rowLabels) {
      tr.append(el(doc, 'th', 'row-header', String(rowLabels[r] ?? r)));
    }
    const cells = Array.isArray(row) ? row : [row];
    cells.forEach((val, c) => {
      const cls = activeSet.has(`${r},${c}`) ? 'active-cell' : '';
      tr.append(el(doc, 'td', cls, formatCellValue(val)));
    });
    tbody.append(tr);
  });
  table.append(tbody);
  container.append(table);
}

export function renderStructure(container, state, doc = globalThis.document) {
  container.replaceChildren();
  const structType = state?.struct_type || 'generic';
  const items = state?.items || [];
  const pointers = state?.pointers || {};
  const active = new Set(state?.active_indices || []);

  if (!items.length && !Object.keys(pointers).length) {
    container.append(el(doc, 'div', 'empty-chart', `Empty ${structType.replaceAll('_', ' ')} structure.`));
    return;
  }

  const wrapper = el(doc, 'div', `structure-stage struct-${structType}`);

  // Pointer badges grouped by item index or standalone summary
  const ptrByIndex = new Map();
  const extraPointers = [];
  for (const [name, target] of Object.entries(pointers)) {
    if (Number.isInteger(target) && target >= 0 && target < items.length) {
      const list = ptrByIndex.get(target) || [];
      list.push(name);
      ptrByIndex.set(target, list);
    } else {
      extraPointers.push(`${name}: ${typeof target === 'object' ? JSON.stringify(target) : target}`);
    }
  }

  if (structType === 'points' && state?.bounds) {
    wrapper.append(renderGeometrySvg(items, state, doc));
  } else if (structType === 'board') {
    const grid = el(doc, 'div', 'board-grid');
    const cols = Array.isArray(items[0]) ? items[0].length : 1;
    grid.style.gridTemplateColumns = `repeat(${cols}, minmax(28px, 38px))`;
    items.forEach((row, r) => {
      (Array.isArray(row) ? row : [row]).forEach((cell, c) => {
        const cls = active.has(r) ? 'board-cell active' : 'board-cell';
        grid.append(el(doc, 'div', cls, String(cell)));
      });
    });
    wrapper.append(grid);
  } else if (structType === 'hanoi') {
    const pegs = el(doc, 'div', 'hanoi-pegs');
    items.forEach((peg, idx) => {
      const col = el(doc, 'div', `hanoi-peg${active.has(idx) ? ' active' : ''}`);
      col.append(el(doc, 'div', 'peg-title', peg.name || `Peg ${idx}`));
      const stack = el(doc, 'div', 'peg-discs');
      for (const disc of [...(peg.discs || [])].reverse()) {
        const discEl = el(doc, 'div', 'hanoi-disc', String(disc));
        discEl.style.width = `${Math.min(100, 34 + Number(disc) * 14)}%`;
        stack.append(discEl);
      }
      col.append(stack);
      pegs.append(col);
    });
    wrapper.append(pegs);
  } else {
    const lane = el(doc, 'div', `structure-lane${structType === 'stack' ? ' stack-vertical' : ''}`);
    items.forEach((item, idx) => {
      const node = el(doc, 'div', `struct-node${active.has(idx) ? ' active' : ''}`);
      const badges = ptrByIndex.get(idx);
      if (badges?.length) {
        node.append(el(doc, 'span', 'ptr-badge', badges.join(' · ')));
      }
      const valueText = typeof item === 'object' && item !== null ? (item.label ?? item.key ?? item.val ?? JSON.stringify(item)) : String(item);
      node.append(el(doc, 'strong', 'struct-val', valueText));
      node.append(el(doc, 'small', 'struct-idx', `[${idx}]`));
      lane.append(node);
      if (idx < items.length - 1 && structType.includes('linked')) {
        const arrow = structType.includes('doubly') ? '⇄' : '→';
        lane.append(el(doc, 'span', 'struct-arrow', arrow));
      }
    });
    if (structType === 'circular_linked_list' && items.length > 0) {
      lane.append(el(doc, 'span', 'struct-arrow', '↺ head'));
    }
    wrapper.append(lane);
  }

  if (extraPointers.length) {
    wrapper.append(el(doc, 'div', 'extra-pointers', extraPointers.join('  |  ')));
  }

  container.append(wrapper);
}

function renderGeometrySvg(points, state, doc) {
  const width = 640, height = 280;
  const svg = svgEl(doc, 'svg', {viewBox: `0 0 ${width} ${height}`, class: 'graph-svg', role: 'img', 'aria-label': '2D Geometry plane'});
  const bounds = state.bounds || {minX: 0, maxX: 10, minY: 0, maxY: 10};
  const spanX = bounds.maxX - bounds.minX || 1, spanY = bounds.maxY - bounds.minY || 1;
  const mapX = x => Math.round(45 + ((x - bounds.minX) / spanX) * (width - 90));
  const mapY = y => Math.round(height - 35 - ((y - bounds.minY) / spanY) * (height - 70));

  const hull = state.hull || [];
  if (hull.length >= 2) {
    const d = hull.map((pt, i) => `${i === 0 ? 'M' : 'L'} ${mapX(pt[0])} ${mapY(pt[1])}`).join(' ') + (hull.length >= 3 ? ' Z' : '');
    svg.append(svgEl(doc, 'path', {d, class: 'geometry-hull'}));
  }
  const active = new Set(state.active_indices || []);
  points.forEach((pt, idx) => {
    const x = mapX(pt[0] ?? pt.x ?? 0), y = mapY(pt[1] ?? pt.y ?? 0);
    svg.append(svgEl(doc, 'circle', {cx: x, cy: y, r: active.has(idx) ? 7 : 5, class: `geometry-point${active.has(idx) ? ' active' : ''}`}));
  });
  return svg;
}

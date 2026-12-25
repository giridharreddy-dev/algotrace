'use strict';
import {makePreset, makeGridPreset, buildPrediction, gradePrediction, pairAt} from './learning.mjs';
import {
  CATEGORY_ORDER,
  GRAPH_PRESETS,
  buildCategoryCounts,
  renderGraph,
  renderTable,
  renderStructure,
  validateStructuredInputs,
} from './renderers.mjs';
const $ = id => document.getElementById(id);
let catalog = {}, run = null, position = 0, timer = null, busy = false;
let currentAlgorithm = null, activeRunController = null;
let gridState = makeGridPreset('trap'), gridTool = 'wall';
const familyLabels = Object.fromEntries(CATEGORY_ORDER);
const RENDER_ONLY_STATE_KEYS = new Set([
  'view', 'grid', 'scores', 'nodes', 'edges', 'directed', 'weighted', 'positions',
  'active_nodes', 'active_edges', 'visited_nodes', 'frontier_nodes', 'colors',
  'headers', 'rows', 'row_labels', 'active_cells',
  'struct_type', 'items', 'pointers', 'active_indices', 'bounds', 'hull',
]);
function effectiveInputMode(spec) {
  if (!spec) return 'array';
  return spec.category === 'ai' && (spec.input_mode || 'array') === 'array' ? 'grid' : (spec.input_mode || 'array');
}
function effectiveView(spec) {
  if (!spec) return 'array';
  return spec.category === 'ai' && (spec.view || 'array') === 'array' ? 'grid' : (spec.view || 'array');
}
const NOTE_KEY = 'algotrace.notes.v1';
let pendingPrediction = null, practiceAnswers = new Map();
let practiceScore = {answered:0,correct:0,skipped:0};
let dualRuns = null, dualTick = 0, dualTimer = null;
function showError(id, message) { $(id).textContent = message; $(id).hidden = !message; }
function parseValues() {
  const raw = $('values').value.trim();
  if (!raw) return [];
  const parts = raw.split(',').map(value => value.trim());
  if (parts.length > 128 || parts.some(value => !/^[+-]?\d+$/.test(value))) throw new Error('Use up to 128 comma-separated integers. Remove empty entries and decimals.');
  const values = parts.map(Number);
  if (values.some(value => !Number.isSafeInteger(value) || Math.abs(value) > 1000000)) throw new Error('Each number must be between -1000000 and 1000000.');
  return values;
}
async function request(path, payload, options = {}) {
  const controller = new AbortController();
  const timeoutMs = Number.isFinite(options?.timeoutMs) && options.timeoutMs > 0 ? options.timeoutMs : 30000;
  let timedOut = false;
  const externalSignal = options?.signal;
  const onExternalAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) controller.abort();
    else externalSignal.addEventListener('abort', onExternalAbort, {once: true});
  }
  const timerId = setTimeout(() => { timedOut = true; controller.abort(); }, timeoutMs);
  try {
    const response = await fetch(`.${path}`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload),
      signal: controller.signal,
    });
    const text = await response.text();
    let data = {};
    try { data = text ? JSON.parse(text) : {}; } catch { data = {error: text || `The request failed (HTTP ${response.status}).`}; }
    if (!response.ok) throw new Error(data.error || `The request could not be completed (HTTP ${response.status}).`);
    return data;
  } catch (error) {
    if (error?.name === 'AbortError' && timedOut) {
      throw new Error('Request timed out after 30 seconds. Try smaller inputs or cancel.');
    }
    throw error;
  } finally {
    clearTimeout(timerId);
    if (externalSignal) externalSignal.removeEventListener('abort', onExternalAbort);
  }
}
function stop() { if (timer !== null) clearInterval(timer); timer = null; $('play').textContent = 'Play trace ▷'; }
function chart(values, active = [], window = null, rootId = 'chart', scale = null) {
  const root = $(rootId); root.replaceChildren();
  if (!values.length) { root.setAttribute('aria-label','Empty array'); const empty = document.createElement('span'); empty.className = 'empty-chart'; empty.textContent = 'Empty input · zero values to inspect'; root.append(empty); return; }
  const minimum = scale ? scale.minimum : Math.min(...values), span = (scale ? scale.maximum : Math.max(...values)) - minimum || 1;
  values.forEach((value, index) => {
    const slot = document.createElement('div'); slot.className = 'bar-slot' + (values.length > 16 ? ' compact' : '');
    const bar = document.createElement('div'); bar.className = 'bar';
    if (active.includes(index)) bar.classList.add('active');
    if (window && (index < window[0] || index > window[1])) bar.classList.add('outside');
    bar.style.height = `${22 + 78 * (value - minimum) / span}%`;
    bar.textContent = value; bar.title = `Index ${index}, value ${value}. Height scaled to the current value range.`;
    const label = document.createElement('span'); label.className = 'bar-index'; label.textContent = index;
    slot.append(bar, label); root.append(slot);
  });
  root.setAttribute('aria-label', `Array: ${values.join(', ')}. Active indices: ${active.length ? active.join(', ') : 'none'}.`);
}
function renderGrid(grid, state = null) {
  const root = $('grid-view');
  root.replaceChildren();
  root.style.gridTemplateColumns = `repeat(${grid.cols}, minmax(26px, 1fr))`;
  const openSet = new Set((state?.open || []).map(([r, c]) => `${r},${c}`));
  const closedSet = new Set((state?.closed || []).map(([r, c]) => `${r},${c}`));
  const pathSet = new Set((state?.path || []).map(([r, c]) => `${r},${c}`));
  const currentKey = state?.current ? `${state.current[0]},${state.current[1]}` : null;
  const startKey = `${grid.start[0]},${grid.start[1]}`, goalKey = `${grid.goal[0]},${grid.goal[1]}`;
  const scores = state?.scores || {};
  for (let r = 0; r < grid.rows; r++) {
    for (let c = 0; c < grid.cols; c++) {
      const key = `${r},${c}`, val = grid.cells[r][c];
      const cell = document.createElement('button');
      cell.type = 'button';
      cell.className = 'grid-cell';
      cell.dataset.row = r; cell.dataset.col = c;
      if (val === -1) cell.classList.add('wall');
      else if (val > 1) cell.classList.add('weighted');
      if (closedSet.has(key)) cell.classList.add('closed');
      if (openSet.has(key)) cell.classList.add('open');
      if (pathSet.has(key)) cell.classList.add('in-path');
      if (currentKey === key) cell.classList.add(state?.status === 'stuck' ? 'stuck' : 'current');
      if (key === startKey) cell.classList.add('start');
      if (key === goalKey) cell.classList.add('goal');
      const mainLabel = key === startKey ? 'S' : key === goalKey ? 'G' : val === -1 ? '#' : val > 1 ? String(val) : '';
      const score = scores[key];
      cell.textContent = mainLabel;
      if (score && key !== startKey && key !== goalKey && val !== -1) {
        const sub = document.createElement('small');
        sub.textContent = `f${score[2]}`;
        cell.append(sub);
      }
      const roleDesc = key === startKey ? 'Start' : key === goalKey ? 'Goal' : val === -1 ? 'Wall' : val > 1 ? `Cost ${val}` : 'Open (cost 1)';
      const scoreDesc = score ? ` · g=${score[0]}, h=${score[1]}, f=${score[2]}` : '';
      cell.title = `(${r}, ${c}) · ${roleDesc}${scoreDesc}`;
      cell.setAttribute('aria-label', cell.title);
      cell.addEventListener('click', () => editGridCell(r, c));
      root.append(cell);
    }
  }
}
function editGridCell(r, c) {
  if (busy) return;
  const isStart = gridState.start[0] === r && gridState.start[1] === c;
  const isGoal = gridState.goal[0] === r && gridState.goal[1] === c;
  if (gridTool === 'start') {
    if (!isGoal) { gridState.start = [r, c]; if (gridState.cells[r][c] === -1) gridState.cells[r][c] = 0; }
  } else if (gridTool === 'goal') {
    if (!isStart) { gridState.goal = [r, c]; if (gridState.cells[r][c] === -1) gridState.cells[r][c] = 0; }
  } else if (gridTool === 'wall') {
    if (!isStart && !isGoal) gridState.cells[r][c] = gridState.cells[r][c] === -1 ? 0 : -1;
  } else if (gridTool === 'weight') {
    if (!isStart && !isGoal) gridState.cells[r][c] = gridState.cells[r][c] === 6 ? 0 : 6;
  }
  clearRun();
  renderGrid(gridState);
  $('message').textContent = 'Grid updated. Run an AI search experiment to inspect this map.';
}
function formatWorkingValue(key, value) {
  if (key === 'scores' && value && typeof value === 'object') return `${Object.keys(value).length} scored cell(s)`;
  const raw = JSON.stringify(value);
  return raw && raw.length > 300 ? `${raw.slice(0, 297)}…` : raw;
}
function setStatLabels(view) {
  const byView = {
    grid: ['COMPARISONS', 'FRONTIER', 'EXPANDED', 'PATH COST'],
    graph: ['COMPARISONS', 'VISITED', 'FRONTIER', 'NODES'],
    table: ['COMPARISONS', 'SWAPS', 'TABLE WRITES', 'ROWS'],
    structure: ['COMPARISONS', 'SWAPS', 'WRITES', 'ITEMS'],
    array: ['COMPARISONS', 'SWAPS', 'ARRAY WRITES', 'INPUT SIZE'],
  };
  const labels = byView[view] || byView.array;
  labels.forEach((label, idx) => $(`stat-label-${idx}`).textContent = label);
}
function setViewVisibility(view) {
  $('chart').hidden = $('chart-legend').hidden = view !== 'array';
  $('grid-view').hidden = $('grid-legend').hidden = view !== 'grid';
  $('graph-view').hidden = view !== 'graph';
  $('table-view').hidden = view !== 'table';
  $('structure-view').hidden = view !== 'structure';
}
function setInputVisibility(mode) {
  $('array-controls').hidden = mode !== 'array';
  $('grid-controls').hidden = mode !== 'grid';
  $('graph-controls').hidden = mode !== 'graph';
  $('text-controls').hidden = mode !== 'text_pair';
  $('dataset-controls').hidden = mode !== 'dataset';
  $('params-controls').hidden = mode !== 'params' && mode !== 'dataset';
}
function render() {
  if (!run) return;
  const event = run.events[position];
  const spec = catalog[run.algorithm];
  const view = effectiveView(spec || {category: run.category, view: run.view});
  setViewVisibility(view);
  setStatLabels(view);
  if (view === 'grid') {
    renderGrid(run.grid, event.state);
    $('comparisons').textContent = event.counts.comparisons;
    $('swaps').textContent = (event.state?.open || []).length;
    $('writes').textContent = event.state?.expanded ?? 0;
    $('size').textContent = event.state?.cost ?? '—';
  } else if (view === 'graph') {
    renderGraph($('graph-view'), event.state);
    $('comparisons').textContent = event.counts.comparisons;
    $('swaps').textContent = (event.state?.visited_nodes || []).length;
    $('writes').textContent = (event.state?.frontier_nodes || []).length;
    $('size').textContent = (event.state?.nodes || []).length;
  } else if (view === 'table') {
    renderTable($('table-view'), event.state);
    ['comparisons', 'swaps', 'writes'].forEach(key => $(key).textContent = event.counts[key]);
    $('size').textContent = (event.state?.rows || []).length;
  } else if (view === 'structure') {
    renderStructure($('structure-view'), event.state);
    ['comparisons', 'swaps', 'writes'].forEach(key => $(key).textContent = event.counts[key]);
    $('size').textContent = (event.state?.items || []).length;
  } else {
    chart(event.array, event.active, event.window);
    ['comparisons','swaps','writes'].forEach(key => $(key).textContent = event.counts[key]);
    $('size').textContent = run.input.length;
  }
  $('step-range').value = position;
  $('step-label').textContent = `STEP ${position + 1} / ${run.events.length} · ${event.kind.toUpperCase()} · WHY & WHAT HAPPENS`;
  $('message').textContent = event.message;
  $('status').textContent = event.kind === 'complete' ? 'Experiment complete' : 'Exploring the trace';
  const stateEntries = Object.entries(event.state || {}).filter(([key]) => !RENDER_ONLY_STATE_KEYS.has(key));
  $('working-state').hidden = !stateEntries.length;
  $('state-values').replaceChildren(...stateEntries.flatMap(([key,value]) => { const dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = key.replaceAll('_',' '); dd.textContent = formatWorkingValue(key, value); return [dt,dd]; }));
  refreshSingleControls();
  renderPrediction();
  document.querySelectorAll('#pseudocode li').forEach((line, index) => line.classList.toggle('current', index + 1 === event.line));
  if (event.kind !== 'complete') {
    $('result').textContent = 'Pause before stepping. Can you predict the next decision?';
  } else if (view === 'grid' && run.result && typeof run.result === 'object' && 'found' in run.result) {
    const res = run.result;
    $('result').textContent = res.found
      ? `Path found: ${res.steps} step(s), cost ${res.cost}, expanded ${res.expanded} node(s).`
      : res.reason === 'local_minimum'
        ? `Stopped at local minimum (${res.stuck_at[0]}, ${res.stuck_at[1]}) after ${res.expanded} expanded node(s).`
        : `No path to goal (${res.expanded} node(s) explored).`;
  } else {
    $('result').textContent = run.category === 'sort' && Array.isArray(run.result) ? `Sorted: [${run.result.join(', ')}]` : run.category === 'search' && typeof run.result === 'number' ? (run.result === -1 ? 'Result: target not found' : `Result: match at index ${run.result}`) : `Result: ${JSON.stringify(run.result)}`;
  }
}

function refreshSingleControls() {
  const blocked = busy || !!pendingPrediction, missing = !run;
  $('step-range').disabled = missing || blocked || $('prediction-mode').checked;
  $('play').disabled = missing || blocked;
  $('previous').disabled = $('reset').disabled = missing || blocked || position === 0;
  $('next').disabled = missing || blocked || position === run.events.length - 1;
  $('export-run').disabled = missing || busy;
  $('restart-practice').disabled = missing || busy;
}

function renderPrediction() {
  $('practice-score').textContent = `First answers: ${practiceScore.correct} / ${practiceScore.answered} · skipped: ${practiceScore.skipped}`;
  $('prediction-panel').hidden = !pendingPrediction;
  if (!pendingPrediction) return;
  const pending = pendingPrediction;
  $('prediction-question').textContent = pending.question;
  $('prediction-answers').replaceChildren(...pending.choices.map(choice => {
    const button = document.createElement('button'); button.textContent = choice;
    button.disabled = pending.answered || busy;
    button.classList.toggle('chosen', pending.choice === choice);
    button.addEventListener('click', () => answerPrediction(choice));
    return button;
  }));
  $('prediction-feedback').textContent = pending.feedback || 'Make your first prediction, or skip without earning a correct answer.';
  $('prediction-feedback').classList.toggle('incorrect',pending.answered && !pending.correct);
  $('prediction-continue').hidden = !pending.answered;
  $('prediction-skip').hidden = pending.answered;
  $('prediction-continue').disabled = $('prediction-skip').disabled = busy;
}

function answerPrediction(choice) {
  if (busy || !pendingPrediction || pendingPrediction.answered) return;
  const grade = gradePrediction(pendingPrediction,choice);
  practiceScore.answered++;
  if (grade.correct) practiceScore.correct++;
  Object.assign(pendingPrediction,{answered:true,choice,correct:grade.correct,feedback:grade.explanation});
  practiceAnswers.set(pendingPrediction.index,{type:'answer',choice,correct:grade.correct});
  renderPrediction(); refreshSingleControls();
  $('prediction-continue').focus();
}

function revealPrediction(skip = false) {
  if (!pendingPrediction) return;
  if (skip && !pendingPrediction.answered) {
    practiceScore.skipped++;
    practiceAnswers.set(pendingPrediction.index,{type:'skip'});
  } else if (!pendingPrediction.answered) return;
  position = pendingPrediction.index; pendingPrediction = null;
  render();
  ($('next').disabled ? $('play') : $('next')).focus();
}

function advanceSingle() {
  if (!run || busy || pendingPrediction || position >= run.events.length - 1) { stop(); return; }
  const next = position + 1;
  if ($('prediction-mode').checked && !practiceAnswers.has(next)) {
    const prediction = buildPrediction(run,next);
    if (prediction) { stop(); pendingPrediction = {...prediction,explanation:`${prediction.explanation} ${catalog[run.algorithm].note}`,answered:false}; renderPrediction(); refreshSingleControls(); $('prediction-question').focus(); return; }
  }
  position = next; render();
  if (position === run.events.length - 1) stop();
}

function resetPractice() {
  pendingPrediction = null; practiceAnswers = new Map(); practiceScore = {answered:0,correct:0,skipped:0};
  renderPrediction();
}

function applyPreset() {
  try {
    const sizeText = $('preset-size').value.trim(), seedText = $('preset-seed').value.trim();
    if (!sizeText || !seedText) throw new Error('Enter both a size and a seed.');
    $('values').value = makePreset($('preset-kind').value,Number(sizeText),Number(seedText)).join(', ');
    inputChanged();
  } catch (error) { showError('error',error.message); }
}

function stopDual() {
  if (dualTimer !== null) clearInterval(dualTimer);
  dualTimer = null; $('dual-play').textContent = 'Play both ▷';
}

function refreshDualControls() {
  const blocked = busy || !dualRuns;
  ['dual-range','dual-play'].forEach(id => $(id).disabled = blocked);
  $('dual-reset').disabled = $('dual-previous').disabled = blocked || dualTick === 0;
  $('dual-next').disabled = blocked || dualTick === Math.max(dualRuns.left.events.length,dualRuns.right.events.length) - 1;
}

function clearDual() {
  stopDual(); dualRuns = null; dualTick = 0;
  $('dual-range').value = $('dual-range').max = 0; $('dual-tick').textContent = 'Tick 0 / 0';
  $('dual-input').textContent = 'Build a comparison to snapshot the current input.';
  let values; try { values = parseValues(); } catch { values = []; }
  for (const side of ['left','right']) {
    $(`dual-${side}-title`).textContent = side === 'left' ? 'Left trace' : 'Right trace';
    $(`dual-${side}-status`).textContent = 'Not built';
    $(`dual-${side}-message`).textContent = 'Choose two sorts and build the comparison.';
    $(`dual-${side}-counts`).textContent = 'Comparisons 0 · Swaps 0 · Writes 0';
    $(`dual-${side}-result`).textContent = ''; $(`dual-${side}-warning`).hidden = true;
    chart(values,[],null,`dual-${side}-chart`);
  }
  refreshDualControls(); showError('dual-error','');
}

function renderDual() {
  if (!dualRuns) return;
  const frame = pairAt(dualRuns.left,dualRuns.right,dualTick);
  dualTick = frame.tick; $('dual-range').value = dualTick;
  $('dual-tick').textContent = `Tick ${dualTick + 1} / ${frame.maximum + 1}`;
  const values = dualRuns.left.input;
  const scale = values.length ? {minimum:Math.min(...values),maximum:Math.max(...values)} : null;
  for (const side of ['left','right']) {
    const event = frame[side], result = dualRuns[side], done = frame[`${side}Done`];
    $(`dual-${side}-title`).textContent = result.title;
    $(`dual-${side}-status`).textContent = done ? 'Complete · holding' : `Event ${Math.min(dualTick+1,result.events.length)} / ${result.events.length}`;
    chart(event.array,event.active,event.window,`dual-${side}-chart`,scale);
    $(`dual-${side}-message`).textContent = event.message;
    $(`dual-${side}-counts`).textContent = `Comparisons ${event.counts.comparisons} · Swaps ${event.counts.swaps} · Writes ${event.counts.writes}`;
    $(`dual-${side}-result`).textContent = done ? `Sorted: [${result.result.join(', ')}]` : '';
    $(`dual-${side}-warning`).hidden = !result.omitted_events;
    $(`dual-${side}-warning`).textContent = `Trace capped: ${result.omitted_events} events omitted; completion jumps to the final state.`;
  }
  refreshDualControls();
}

function populateDualSelects() {
  for (const side of ['left','right']) {
    $(`dual-${side}`).replaceChildren(...Object.entries(catalog).filter(([,spec])=>spec.category==='sort' && effectiveView(spec)==='array').map(([key,spec])=>{
      const option=document.createElement('option'); option.value=key; option.textContent=spec.title; return option;
    }));
    $(`dual-${side}`).value = side === 'left' ? 'bubble' : 'merge';
  }
}
function populateCategories() {
  const prev = $('category').value;
  const allOpt = document.createElement('option');
  allOpt.value = 'all';
  allOpt.textContent = `All algorithms · ${Object.keys(catalog).length}`;
  const options = [allOpt, ...buildCategoryCounts(catalog).map(entry => {
    const opt = document.createElement('option');
    opt.value = entry.id;
    opt.textContent = `${entry.label} · ${entry.count}`;
    return opt;
  })];
  $('category').replaceChildren(...options);
  if ([...$('category').options].some(o => o.value === prev)) $('category').value = prev;
}
function filterAlgorithms() {
  const category = $('category').value, query = $('algorithm-filter').value.trim().toLowerCase();
  const previous = $('algorithm').value;
  const matches = Object.entries(catalog).filter(([key,spec]) => (category === 'all' || spec.category === category) && `${spec.title} ${key} ${(spec.tags || []).join(' ')}`.toLowerCase().includes(query));
  const groups = [];
  CATEGORY_ORDER.map(([id]) => id).forEach(cat => {
    const entries = matches.filter(([,spec]) => spec.category === cat);
    if (!entries.length) return;
    const group = document.createElement('optgroup'); group.label = familyLabels[cat] || cat;
    entries.forEach(([key,spec]) => { const option = document.createElement('option'); option.value = key; option.textContent = spec.title; group.append(option); });
    groups.push(group);
  });
  $('algorithm').replaceChildren(...groups);
  $('filter-count').textContent = `${matches.length} of ${Object.keys(catalog).length} algorithms`;
  $('algorithm').disabled = !matches.length;
  $('run-button').disabled = !matches.length;
  if (!matches.length) { clearRun(); $('trace-title').textContent = 'No algorithms found'; $('algorithm-note').textContent = 'Try another name or choose All algorithms.'; $('pseudocode').replaceChildren(); $('complexity').replaceChildren(); $('target-group').hidden = true; $('disclaimer-banner').hidden = true; $('algo-meta').hidden = true; currentAlgorithm = null; return; }
  if (matches.some(([key]) => key === previous)) $('algorithm').value = previous;
  else $('algorithm').value = matches.some(([key]) => key === 'bubble') ? 'bubble' : matches[0][0];
  setupAlgorithm();
}
function setupAlgorithm() {
  stop(); run = null; position = 0;
  const spec = catalog[$('algorithm').value]; if (!spec) return;
  const inputMode = effectiveInputMode(spec);
  const view = effectiveView(spec);
  const changed = currentAlgorithm !== $('algorithm').value;
  currentAlgorithm = $('algorithm').value;
  setInputVisibility(inputMode);
  setViewVisibility(view);
  setStatLabels(view);
  $('target-group').hidden = inputMode !== 'array' || (spec.category !== 'search' && !spec.parameter);
  $('target-label').textContent = spec.parameter || 'Target value';
  if (changed && inputMode === 'array') $('target').value = spec.parameter_default;

  $('disclaimer-banner').textContent = spec.educational_disclaimer || '';
  $('disclaimer-banner').hidden = !spec.educational_disclaimer;
  const chips = [
    ...(spec.prerequisites || []).map(text => ({text: `Prereq: ${text}`, cls: 'prereq-chip'})),
    ...(spec.tags || []).map(text => ({text, cls: 'tag-chip'})),
  ];
  $('algo-meta').replaceChildren(...chips.map(item => { const span = document.createElement('span'); span.className = item.cls; span.textContent = item.text; return span; }));
  $('algo-meta').hidden = !chips.length;

  const defaults = spec.defaults || {};
  if (changed) {
    if (defaults.values && inputMode === 'array') $('values').value = defaults.values.join(', ');
    if (inputMode === 'graph') {
      const defGraph = defaults.graph || GRAPH_PRESETS.weighted_dag;
      $('graph-preset').value = 'algorithm_default';
      $('graph-input').value = JSON.stringify(defGraph, null, 2);
    }
    if (inputMode === 'text_pair') {
      $('text-input').value = defaults.text ?? '';
      $('pattern-input').value = defaults.pattern ?? '';
    }
    if (inputMode === 'dataset') {
      $('dataset-input').value = JSON.stringify(defaults.dataset ?? [], null, 2);
      $('params-input').value = JSON.stringify(defaults.params ?? {}, null, 2);
    }
    if (inputMode === 'params') {
      $('params-input').value = JSON.stringify(defaults.params ?? {}, null, 2);
    }
  }

  $('trace-title').textContent = spec.title; $('algorithm-note').textContent = spec.note;
  $('pseudocode').replaceChildren(...spec.pseudocode.map(text => { const li = document.createElement('li'); li.textContent = text; return li; }));
  $('complexity').replaceChildren(...[['Best',spec.best],['Average',spec.average],['Worst',spec.worst],['Extra space',spec.space]].map(([label,value]) => { const div = document.createElement('div'); div.textContent = label; const strong = document.createElement('strong'); strong.textContent = value; div.append(strong); return div; }));
  clearRun(); showError('error','');
  if (view === 'grid') {
    renderGrid(gridState);
    $('comparisons').textContent = '0'; $('swaps').textContent = '0'; $('writes').textContent = '0'; $('size').textContent = '—';
    $('message').textContent = 'Edit walls or pick a map preset, then run the trace.';
  } else if (view === 'graph') {
    let preview = defaults.graph || GRAPH_PRESETS.weighted_dag;
    try { preview = validateStructuredInputs('graph', {graphText: $('graph-input').value}).graph; } catch {}
    const isWeighted = (preview.edges || []).some(e => (Array.isArray(e) && e.length >= 3) || (e && typeof e === 'object' && (e.weight !== undefined || e.label !== undefined)));
    renderGraph($('graph-view'), {nodes: preview.nodes || [], edges: preview.edges || [], directed: Boolean(preview.directed), weighted: isWeighted, positions: preview.positions});
    $('message').textContent = 'Inspect or edit the graph JSON, then run the trace.';
  } else if (view === 'table') {
    $('table-view').replaceChildren();
    const empty = document.createElement('div'); empty.className = 'empty-chart'; empty.textContent = 'Click Run experiment to build and animate the table trace.'; $('table-view').append(empty);
    $('message').textContent = 'Configure inputs and run to inspect step-by-step table updates.';
  } else if (view === 'structure') {
    $('structure-view').replaceChildren();
    const empty = document.createElement('div'); empty.className = 'empty-chart'; empty.textContent = 'Click Run experiment to inspect nodes, pointers, or geometric state.'; $('structure-view').append(empty);
    $('message').textContent = 'Configure inputs and run to step through structural mutations.';
  } else {
    try { const vals = parseValues(); $('size').textContent = vals.length; chart(vals); } catch { $('size').textContent = '—'; chart([]); }
    $('message').textContent = spec.category === 'search' ? 'Where do you expect the target to be? Predict before running.' : spec.category === 'sort' ? 'Which values will be compared first? Predict before running.' : 'What result do you predict? Follow the working state as it changes.';
  }
}
function clearRun() {
  stop(); run = null;
  resetPractice();
  ['step-range','play','previous','next','reset','export-run'].forEach(id => $(id).disabled = true);
  ['comparisons','swaps','writes'].forEach(id => $(id).textContent = '0');
  const spec = catalog[$('algorithm').value];
  if (spec?.category === 'ai') $('size').textContent = '—';
  $('step-range').value = 0; $('step-range').max = 0;
  $('status').textContent = 'Ready to explore'; $('step-label').textContent = 'WHY & WHAT HAPPENS'; $('result').textContent = 'Your result will appear here.'; $('trace-warning').hidden = true;
  $('working-state').hidden = true; $('state-values').replaceChildren();
  document.querySelectorAll('#pseudocode li').forEach(line => line.classList.remove('current'));
  refreshSingleControls();
}
function inputChanged() {
  clearRun(); clearDual(); $('compare-results').replaceChildren(); showError('error',''); showError('compare-error','');
  const view = effectiveView(catalog[$('algorithm').value]);
  const isArrayView = view === 'array';
  try {
    const values = parseValues();
    $('input-count').textContent = `${values.length} values`;
    if (isArrayView) { $('size').textContent = values.length; chart(values); $('message').textContent = 'Input changed. Run a new experiment to inspect this array.'; }
  } catch (error) {
    $('input-count').textContent = 'Check input';
    if (isArrayView) { $('size').textContent = '—'; chart([]); $('message').textContent = error.message; }
  }
}
function setBusy(value) {
  busy = value;
  if (value) { stop(); stopDual(); }
  const cancelBtn = $('cancel-run');
  if (cancelBtn) {
    cancelBtn.hidden = !(value && activeRunController);
    cancelBtn.disabled = !(value && activeRunController);
  }
  ['category','algorithm-filter','algorithm','values','target','run-button','compare','sample-random','sort-input','preset-kind','preset-size','preset-seed','apply-preset','prediction-mode','dual-left','dual-right','dual-run','grid-preset','grid-reset','grid-clear','graph-preset','graph-input','text-input','pattern-input','dataset-input','params-input'].forEach(id => $(id).disabled = value);
  document.querySelectorAll('#grid-tools button').forEach(btn => btn.disabled = value);
  if (!value && !$('algorithm').value) { $('algorithm').disabled = true; $('run-button').disabled = true; }
  if (value) ['step-range','play','previous','next','reset','export-run'].forEach(id => $(id).disabled = true);
  else if (run) render();
  refreshSingleControls(); refreshDualControls();
  renderPrediction();
}
$('run-form').addEventListener('submit', async event => {
  event.preventDefault(); if (busy) return; stop(); showError('error','');
  try {
    const algorithm = $('algorithm').value, spec = catalog[algorithm];
    if (!spec) throw new Error('Choose an algorithm before running.');
    const inputMode = effectiveInputMode(spec);
    let payload;
    if (inputMode === 'grid') {
      payload = {algorithm, values: [], grid: gridState};
    } else if (inputMode === 'array') {
      const values = parseValues();
      const needsParameter = spec.category === 'search' || spec.parameter;
      const target = needsParameter ? Number($('target').value) : null;
      if (needsParameter && (!$('target').value.trim() || !Number.isInteger(target))) throw new Error('Enter an integer parameter.');
      payload = {algorithm, values, target};
    } else {
      const structured = validateStructuredInputs(inputMode, {
        graphText: $('graph-input').value,
        text: $('text-input').value,
        pattern: $('pattern-input').value,
        datasetText: $('dataset-input').value,
        paramsText: $('params-input').value,
      });
      payload = {algorithm, values: [], ...structured};
    }
    activeRunController = new AbortController();
    setBusy(true); $('run-button').textContent = 'Building trace…';
    run = await request('/api/run', payload, {signal: activeRunController.signal}); position = 0; resetPractice();
    $('step-range').max = run.events.length - 1;
    $('trace-warning').hidden = !run.omitted_events;
    $('trace-warning').textContent = `Trace capped: ${run.omitted_events} intermediate events omitted. The final frame jumps to completion; all operation counts are still complete.`;
  } catch (error) {
    clearRun();
    if (error?.name === 'AbortError') {
      $('status').textContent = 'Run cancelled';
      $('message').textContent = 'Trace generation cancelled by user.';
      showError('error', 'Execution cancelled by user.');
    } else {
      $('status').textContent = 'Input or execution error';
      showError('error', error.message);
    }
  } finally {
    activeRunController = null;
    $('run-button').textContent = 'Run experiment ↗';
    setBusy(false);
  }
});
if ($('cancel-run')) {
  $('cancel-run').addEventListener('click', () => {
    if (activeRunController) {
      $('cancel-run').disabled = true;
      $('status').textContent = 'Cancelling…';
      activeRunController.abort();
    }
  });
}
$('graph-preset').addEventListener('change', () => {
  const key = $('graph-preset').value;
  const spec = catalog[$('algorithm').value];
  const g = key === 'algorithm_default' ? (spec?.defaults?.graph || GRAPH_PRESETS.weighted_dag) : GRAPH_PRESETS[key];
  $('graph-input').value = JSON.stringify(g, null, 2);
  clearRun(); showError('error', '');
  const isWeighted = (g.edges || []).some(e => (Array.isArray(e) && e.length >= 3) || (e && typeof e === 'object' && (e.weight !== undefined || e.label !== undefined)));
  renderGraph($('graph-view'), {nodes: g.nodes || [], edges: g.edges || [], directed: Boolean(g.directed), weighted: isWeighted, positions: g.positions});
});
$('graph-input').addEventListener('input', () => {
  clearRun(); showError('error', '');
  try {
    const g = validateStructuredInputs('graph', {graphText: $('graph-input').value}).graph;
    const isWeighted = (g.edges || []).some(e => (Array.isArray(e) && e.length >= 3) || (e && typeof e === 'object' && (e.weight !== undefined || e.label !== undefined)));
    renderGraph($('graph-view'), {nodes: g.nodes || [], edges: g.edges || [], directed: Boolean(g.directed), weighted: isWeighted, positions: g.positions});
    $('message').textContent = 'Graph JSON updated. Run experiment to inspect.';
  } catch {}
});
['text-input', 'pattern-input', 'dataset-input', 'params-input'].forEach(id => {
  $(id).addEventListener('input', () => {
    clearRun(); showError('error', '');
    $('message').textContent = 'Input updated. Run experiment to inspect.';
  });
});
$('algorithm').addEventListener('change', setupAlgorithm);
$('category').addEventListener('change', filterAlgorithms);
$('algorithm-filter').addEventListener('input', filterAlgorithms);
$('values').addEventListener('input', inputChanged);
$('target').addEventListener('input', inputChanged);
$('apply-preset').addEventListener('click', applyPreset);
$('sort-input').addEventListener('click', () => { try { $('values').value = parseValues().sort((a,b)=>a-b).join(', '); inputChanged(); } catch(error) { showError('error',error.message); } });
$('sample-random').addEventListener('click', () => { const data = new Uint32Array(1); crypto.getRandomValues(data); $('preset-seed').value = data[0]; $('preset-kind').value = 'random'; applyPreset(); });
$('grid-preset').addEventListener('change', () => { gridState = makeGridPreset($('grid-preset').value); clearRun(); renderGrid(gridState); $('message').textContent = 'Preset map loaded. Run an AI search experiment.'; });
$('grid-reset').addEventListener('click', () => { gridState = makeGridPreset($('grid-preset').value); clearRun(); renderGrid(gridState); $('message').textContent = 'Preset map restored.'; });
$('grid-clear').addEventListener('click', () => { gridState.cells = gridState.cells.map(row => row.map(() => 0)); clearRun(); renderGrid(gridState); $('message').textContent = 'Walls and weights cleared.'; });
document.querySelectorAll('#grid-tools button').forEach(button => {
  button.addEventListener('click', () => {
    gridTool = button.dataset.tool;
    document.querySelectorAll('#grid-tools button').forEach(btn => btn.classList.toggle('active', btn === button));
  });
});
$('reset').addEventListener('click', () => { stop(); position = 0; render(); });
$('previous').addEventListener('click', () => { stop(); position = Math.max(0,position-1); render(); });
$('next').addEventListener('click', () => { stop(); advanceSingle(); });
const syncStepRange = () => { stop(); position = Number($('step-range').value); render(); };
$('step-range').addEventListener('input', syncStepRange);
$('step-range').addEventListener('change', syncStepRange);
function start() {
  if (!run) return;
  stopDual();
  if (position === run.events.length - 1) position = 0;
  $('play').textContent = 'Pause trace Ⅱ'; render();
  timer = setInterval(advanceSingle, Number($('speed').value));
}
$('play').addEventListener('click', () => timer !== null ? stop() : start());
$('speed').addEventListener('change', () => { if (timer !== null) { stop(); start(); } });
$('prediction-mode').addEventListener('change', () => { stop(); pendingPrediction=null; renderPrediction(); refreshSingleControls(); });
$('prediction-skip').addEventListener('click', () => revealPrediction(true));
$('prediction-continue').addEventListener('click', () => revealPrediction());
$('restart-practice').addEventListener('click', () => { if (!run) return; stop(); resetPractice(); $('prediction-mode').checked=true; position=0; render(); });

$('dual-left').addEventListener('change', clearDual);
$('dual-right').addEventListener('change', clearDual);
$('dual-run').addEventListener('click', async () => {
  if (busy) return; showError('dual-error','');
  try {
    const values=parseValues(), left=$('dual-left').value, right=$('dual-right').value;
    clearDual(); setBusy(true); $('dual-run').textContent='Building both traces…';
    const [a,b]=await Promise.all([request('/api/run',{algorithm:left,values}).catch(error=>{throw new Error(`Left: ${error.message}`);}),request('/api/run',{algorithm:right,values}).catch(error=>{throw new Error(`Right: ${error.message}`);})]);
    dualRuns={left:a,right:b}; dualTick=0;
    $('dual-range').max=Math.max(a.events.length,b.events.length)-1;
    $('dual-input').textContent=`Shared input: [${values.join(', ')}] · Both charts use the same value scale.`;
    renderDual();
  } catch(error) { showError('dual-error',error.message); }
  finally { $('dual-run').textContent='Build comparison ↗'; setBusy(false); }
});
$('dual-reset').addEventListener('click',()=>{stopDual();dualTick=0;renderDual();});
$('dual-previous').addEventListener('click',()=>{stopDual();dualTick=Math.max(0,dualTick-1);renderDual();});
$('dual-next').addEventListener('click',()=>{stopDual();dualTick++;renderDual();});
$('dual-range').addEventListener('input',()=>{stopDual();dualTick=Number($('dual-range').value);renderDual();});
function startDual() {
  if (!dualRuns) return; stop();
  const maximum=Math.max(dualRuns.left.events.length,dualRuns.right.events.length)-1;
  if (dualTick===maximum) dualTick=0;
  $('dual-play').textContent='Pause both Ⅱ'; renderDual();
  dualTimer=setInterval(()=>{dualTick++;renderDual();if(dualTick>=maximum)stopDual();},Number($('dual-speed').value));
}
$('dual-play').addEventListener('click',()=>dualTimer!==null?stopDual():startDual());
$('dual-speed').addEventListener('change',()=>{if(dualTimer!==null){stopDual();startDual();}});
$('compare').addEventListener('click', async () => {
  if (busy) return; stop(); showError('compare-error','');
  try {
    const values = parseValues(); setBusy(true);
    const data = await request('/api/compare',{values});
    const table = document.createElement('table'); table.className = 'compare-table';
    const head = table.createTHead().insertRow(); ['Algorithm','Key compares','Swaps','Writes'].forEach(text => { const th = document.createElement('th'); th.textContent = text; head.append(th); });
    const body = table.createTBody(), minimum = Math.min(...data.results.filter(result => !result.skipped && result.family === 'comparison').map(result => result.counts.comparisons));
    data.results.forEach(result => {
      const row = body.insertRow();
      if (result.skipped) { row.insertCell().textContent = result.title; const cell = row.insertCell(); cell.colSpan = 3; cell.textContent = `Skipped: ${result.skipped}`; return; }
      if(result.family === 'comparison' && result.counts.comparisons === minimum) row.className = 'winner';
      [result.title + (result.family === 'distribution' ? ' †' : ''),result.counts.comparisons,result.counts.swaps,result.counts.writes].forEach(value => row.insertCell().textContent = value);
    });
    const caption = document.createElement('p'); caption.className = 'compare-caption'; caption.textContent = `Compared on [${values.join(', ')}]. Highlight = fewest key comparisons among comparison-based sorts for this input. † Distribution sorts do additional bucket/count work; they are not ranked by key comparisons. Auxiliary updates are omitted. This is not a universal speed ranking.`;
    $('compare-results').replaceChildren(table,caption);
  } catch(error) { showError('compare-error',error.message); }
  finally { setBusy(false); }
});
function download(filename, content, type) { const url = URL.createObjectURL(new Blob([content],{type})); const link = document.createElement('a'); link.href = url; link.download = filename; link.click(); setTimeout(()=>URL.revokeObjectURL(url),1000); }
$('export-run').addEventListener('click', () => download(`algotrace-${run.algorithm}.json`,JSON.stringify({...run,practice:{...practiceScore,answers:Object.fromEntries(practiceAnswers)}},null,2),'application/json'));
function noteText() {
  const isAI = catalog[$('algorithm').value]?.category === 'ai';
  const inputDesc = isAI ? `${gridState.rows}x${gridState.cols} grid (preset=${$('grid-preset').value}, start=${JSON.stringify(gridState.start)}, goal=${JSON.stringify(gridState.goal)})` : $('values').value;
  const selectedTitle = $('algorithm').selectedOptions[0]?.textContent || 'None selected';
  return `# AlgoTrace learning note\n\nSaved: ${new Date().toISOString()}\nAlgorithm: ${selectedTitle}\nInput: ${inputDesc}\n\n${$('notes').value}\n`;
}
$('save-notes').addEventListener('click', () => { try { localStorage.setItem(NOTE_KEY,JSON.stringify({text:$('notes').value,savedAt:new Date().toISOString()})); $('note-status').textContent = 'Saved in this browser'; } catch { $('note-status').textContent = 'Browser storage unavailable. Download your notes instead.'; } });
$('notes').addEventListener('input', () => $('note-status').textContent = 'Unsaved changes');
$('export-notes').addEventListener('click', () => download('algotrace-notes.md',noteText(),'text/markdown'));
async function initialize() {
  setBusy(true);
  try {
    const response = await fetch('./api/catalog');
    if (!response.ok) throw new Error('The algorithm catalog could not be loaded.');
    catalog = await response.json();
    $('engine-label').textContent = 'Runs on your machine';
    $('engine-sub').textContent = 'Python · Local HTTP server';
    $('catalog-count').textContent = $('rail-count').textContent = Object.keys(catalog).length;
    populateCategories();
    filterAlgorithms();
    populateDualSelects();
  }
  catch(error) { showError('error',`${error.message} Check that the Python server is running, then refresh.`); $('status').textContent = 'Server unavailable'; return; }
  finally { if (Object.keys(catalog).length) setBusy(false); }
  try { const saved = JSON.parse(localStorage.getItem(NOTE_KEY) || 'null'); if(saved && typeof saved.text === 'string') { $('notes').value = saved.text; $('note-status').textContent = 'Restored from this browser'; } } catch { $('note-status').textContent = 'Notes can still be downloaded'; }
  inputChanged(); setupAlgorithm();
}
initialize();

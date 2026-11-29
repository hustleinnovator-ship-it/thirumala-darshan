"""Build a self-contained, interactive HTML report of Tirumala darshan patterns from darshan.csv.

    python make_report.py [darshan.csv] [darshan_report.html]

Charts are drawn in the browser with Chart.js (chart.umd.js, kept next to this
script and embedded in the report), so every chart has its own filters and the
report still works offline.
"""
import json, math, os, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FULLW = dict(Mon="Monday", Tue="Tuesday", Wed="Wednesday", Thu="Thursday", Fri="Friday", Sat="Saturday", Sun="Sunday")
MN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
FULLM = dict(zip(MN, ["January", "February", "March", "April", "May", "June", "July",
                      "August", "September", "October", "November", "December"]))

# Other figures in TTD's posts: (column, title, unit, number format, note)
OTHER = [
    ("tonsures", "Tonsures", "per day", "{:,.0f}", ""),
    ("hundi_cr", "Hundi collection", "₹ crore per day", "₹{:.2f} Cr", ""),
    ("laddu_lakh", "Laddus sold", "lakh per day", "{:.2f} lakh", "In TTD's posts since May 2026."),
    ("annaprasadam_lakh", "Annaprasadam meals served", "lakh per day", "{:.2f} lakh", "In TTD's posts since May 2026."),
    ("compartments_next_day", "Waiting compartments, next morning", "compartments", "{:.0f}",
     "Days when the queue ran outside the compartments have no count."),
    ("wait_hours_next_day", "Sarvadarshanam wait, next morning", "hours", "{:.0f} h",
     "Approximate wait for free darshan without an SSD token, as TTD posted it."),
]

CSS = """
:root{color-scheme:light;--ink:#231c2b;--muted:#6f6676;--rule:#ece6e9;--maroon:#8c1d2f;--deep:#4e1020;--gold:#d9a441;--cream:#f6ede4;--paper:#ffffff}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font-family:Hind,"Segoe UI",system-ui,sans-serif;font-size:16px;line-height:1.55;-webkit-font-smoothing:antialiased}
.wrap{max-width:1100px;margin:0 auto;padding:0 24px}
:focus-visible{outline:2px solid var(--gold);outline-offset:2px}

/* hero */
.hero{background:var(--deep);color:var(--cream);padding:40px 0 34px;position:relative;overflow:hidden}
.hero .te{font-family:"Tiro Telugu",serif;color:var(--gold);font-size:52px;line-height:1.2;margin:0 0 8px}
.hero h1{font-family:"Tiro Telugu",Georgia,serif;font-weight:400;font-size:40px;line-height:1.15;margin:0 0 14px;color:#fff;letter-spacing:-.005em}
.hero .lede{font-size:19px;line-height:1.55;max-width:62ch;margin:0 0 26px;color:var(--cream)}
.hero .lede b{color:#fff;font-weight:600}
.hero .lede .up{color:#9fe0a8}.hero .lede .down{color:#ffb3a8}
.stats{display:grid;grid-template-columns:repeat(3,max-content);gap:0;margin:0 0 30px}
.stat{padding:2px 32px;border-left:1px solid rgba(217,164,65,.45)}
.stat:first-child{border-left:none;padding-left:0}
.stat .v{font-size:34px;font-weight:600;color:#fff;font-variant-numeric:tabular-nums;line-height:1.1}
.stat .l{font-size:14px;color:#d9c7bf}
.heat-head{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap;margin-bottom:10px}
.heat-head h2{font-family:"Tiro Telugu",Georgia,serif;font-weight:400;font-size:22px;color:#fff;margin:0}
.heat-head p{margin:2px 0 0;font-size:14px;color:#d9c7bf}
.hero select{font:inherit;font-size:14px;padding:4px 8px;border-radius:6px;border:1px solid rgba(255,255,255,.3);background:rgba(255,255,255,.08);color:#fff}
.hero select option{color:var(--ink)}
#heat{position:relative}
#heat svg{display:block;width:100%;height:auto}
#heat text{fill:#d9c7bf;font-family:Hind,sans-serif;font-size:11px}
.legend{display:flex;align-items:center;gap:8px;font-size:13px;color:#d9c7bf;margin-top:8px}
.legend i{display:block;width:120px;height:10px;border-radius:2px;background:linear-gradient(90deg,#6e1f2f,#b5532f,#d9a441,#ffe08a)}
@media (prefers-reduced-motion:no-preference){#heat rect.c{animation:rise .5s ease-out both;animation-delay:calc(var(--i) * 9ms)}}
@keyframes rise{from{opacity:0}to{opacity:1}}

/* sections */
main{padding:8px 0 56px}
section{padding:34px 0 30px;border-top:1px solid var(--rule)}
section:first-child{border-top:none}
.head{display:flex;justify-content:space-between;align-items:flex-end;gap:12px 24px;flex-wrap:wrap;margin-bottom:14px}
h2{font-family:"Tiro Telugu",Georgia,serif;font-weight:400;font-size:26px;line-height:1.2;margin:0 0 4px;color:var(--ink)}
.cap{color:var(--muted);font-size:15px;margin:0;max-width:70ch}
.filters{display:flex;flex-wrap:wrap;align-items:center;gap:12px 22px;margin:6px 0 18px;padding:12px 14px;background:#faf5f6;border:1px solid #f0e6e9;border-radius:10px}
.fgroup{display:flex;align-items:center;gap:10px;min-width:0;max-width:100%}
.fgroup > span{font-size:14px;color:var(--muted);flex:none}
.chips{display:flex;gap:6px;min-width:0}
.chips.scroll{overflow-x:auto;scrollbar-width:none;padding:2px 1px}
.chips.scroll::-webkit-scrollbar{display:none}
.chip{font:inherit;font-size:14px;line-height:1.2;padding:6px 13px;border-radius:999px;border:1px solid #e2d4d9;background:#fff;color:var(--ink);cursor:pointer;white-space:nowrap;transition:background .12s,border-color .12s}
.chip:hover:not(:disabled){border-color:var(--maroon)}
.chip[aria-pressed="true"]{background:var(--maroon);border-color:var(--maroon);color:#fff}
.chip:disabled{opacity:.35;cursor:default}
.range{flex:1 1 280px;min-width:240px;max-width:460px}
.range-label{font-size:14.5px;font-weight:600;color:var(--ink);margin-bottom:2px}
.range-box{position:relative;height:26px}
.range-track{position:absolute;left:9px;right:9px;top:11px;height:4px;border-radius:2px;background:#e6d9de}
.range-fill{position:absolute;top:0;height:4px;border-radius:2px;background:var(--maroon)}
.range input{position:absolute;left:0;top:3px;width:100%;height:20px;margin:0;background:none;pointer-events:none;-webkit-appearance:none;appearance:none}
.range input::-webkit-slider-runnable-track{background:none;border:none}
.range input::-webkit-slider-thumb{pointer-events:auto;-webkit-appearance:none;width:18px;height:18px;border-radius:50%;background:#fff;border:2px solid var(--maroon);box-shadow:0 1px 3px rgba(0,0,0,.25);cursor:grab}
.range input::-moz-range-track{background:none;border:none}
.range input::-moz-range-thumb{pointer-events:auto;width:14px;height:14px;border-radius:50%;background:#fff;border:2px solid var(--maroon);box-shadow:0 1px 3px rgba(0,0,0,.25);cursor:grab}
.range input:focus-visible::-webkit-slider-thumb{outline:2px solid var(--gold);outline-offset:2px}
.range-ends{display:flex;justify-content:space-between;font-size:12.5px;color:var(--muted);margin-top:-2px}
.reset{font:inherit;font-size:14px;color:var(--maroon);background:none;border:none;text-decoration:underline;text-underline-offset:3px;cursor:pointer;padding:4px 2px;margin-left:auto}
.reset[hidden]{display:none}
.hero .chip{background:transparent;color:#f6ede4;border-color:rgba(246,237,228,.35)}
.hero .chip:hover:not(:disabled){border-color:var(--gold)}
.hero .chip[aria-pressed="true"]{background:var(--gold);border-color:var(--gold);color:#3c0c18;font-weight:600}
#heat-period{max-width:100%}
.chart{position:relative;height:340px}
.chart.tall{height:380px}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:40px 56px}
.two > div{min-width:0}
table{border-collapse:collapse;width:100%;font-size:15px;font-variant-numeric:tabular-nums}
th{color:var(--muted);font-weight:500;font-size:14px;border-bottom:1.5px solid var(--ink);padding:6px 8px;text-align:left}
td{padding:7px 8px;border-bottom:1px solid var(--rule)}
td.n,th.n{text-align:right}
tr.hl td{color:var(--maroon);font-weight:600}
.up{color:#1f7a37;font-weight:600}.down{color:#b42318;font-weight:600}
.notes{color:var(--muted);font-size:15px;padding-left:18px;max-width:75ch}
footer{color:var(--muted);font-size:14px;padding:18px 0 40px;border-top:1px solid var(--rule)}
@media (max-width:640px){
 .wrap{padding:0 16px}.hero{padding:28px 0 24px}.hero .te{font-size:34px}.hero h1{font-size:30px}.hero .lede{font-size:17px}
 .stats{grid-template-columns:1fr 1fr}.stat{padding:2px 14px}.stat:nth-child(3){border-left:none;padding-left:0;margin-top:12px}.stat .v{font-size:26px}.two{grid-template-columns:1fr}.chart{height:280px}h2{font-size:23px}}
"""

REFRESH_UI = """
<style>
.bar{position:sticky;top:0;z-index:10;background:#3c0c18;color:#f6ede4;border-bottom:1px solid rgba(217,164,65,.35)}
.bar-in{max-width:1100px;margin:0 auto;padding:9px 24px;display:flex;align-items:center;gap:14px}
#status{flex:1;display:flex;align-items:center;gap:10px;min-width:0}
#s-icon{flex:none;width:24px;height:24px;border-radius:50%;display:grid;place-items:center;font-weight:700;color:#3c0c18;background:#d9c7bf;font-size:14px}
#status.running #s-icon{background:#d9a441}
#status.ok #s-icon{background:#9fe0a8}#status.error #s-icon{background:#ffb3a8}
@media (prefers-reduced-motion:no-preference){#status.running #s-icon{animation:spin 1s linear infinite}}
@keyframes spin{to{transform:rotate(360deg)}}
#s-text{min-width:0}
#s-msg{font-weight:600;font-size:15.5px;color:#fff;line-height:1.3}
#s-detail{font-size:14px;color:#d9c7bf;line-height:1.35}
#refresh-btn{flex:none;font:inherit;font-size:15px;font-weight:600;padding:8px 16px;border-radius:6px;border:none;background:#d9a441;color:#3c0c18;cursor:pointer}
#refresh-btn:hover{background:#e8b956}#refresh-btn:disabled{opacity:.5;cursor:default}
</style>
<div class="bar"><div class="bar-in">
  <div id="status"><span id="s-icon">↻</span><div id="s-text"><div id="s-msg">Report ready</div>
  <div id="s-detail">Click Refresh data to check TTD's site for new days.</div></div></div>
  <button id="refresh-btn">Refresh data</button>
</div></div>
<script>
(function () {
const box = document.getElementById('status'), btn = document.getElementById('refresh-btn'),
      sMsg = document.getElementById('s-msg'), sDetail = document.getElementById('s-detail'), sIcon = document.getElementById('s-icon');
const ICON = {running: '↻', ok: '✓', error: '!', idle: '↻'};
let started = false;
function show(kind, text, detail) {
  box.className = kind; sIcon.textContent = ICON[kind] || '↻';
  sMsg.textContent = text; sDetail.textContent = detail || '';
}
async function poll() {
  let s;
  try { s = await (await fetch('/status')).json(); }
  catch (e) { show('error', 'The report server is not running', 'Double-click update_report.bat to start it.'); btn.disabled = true; return; }
  if (s.kind && s.kind !== 'idle') show(s.kind, s.message, s.detail);
  btn.disabled = s.kind === 'running';
  if (s.kind === 'running') { started = true; setTimeout(poll, 1000); }
  else if (started && s.kind === 'ok') location.reload();
}
btn.onclick = async () => { started = true; show('running', 'Starting…'); await fetch('/refresh', {method: 'POST'}); poll(); };
poll();
})();
</script>
"""

# ---- interactive charts (plain JS + Chart.js); DATA and OTHER_META are injected ----
APP_JS = r"""
const BLUE = '#8c1d2f', LIGHT = '#d4a5ad', GREY = '#d9d1d6', INK = '#231c2b', MUTED = '#6f6676', GOLD = '#c8902a', ROSE = '#e6cfd4';
Chart.defaults.font.family = 'Hind, "Segoe UI", system-ui, sans-serif';
Chart.defaults.font.size = 13;
Chart.defaults.color = MUTED;
Chart.defaults.animation = false;

const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const MONF = ['January','February','March','April','May','June','July','August','September','October','November','December'];
const DAYS = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
const nf = (v, d = 0) => v == null || isNaN(v) ? '–' : v.toLocaleString('en-IN', {minimumFractionDigits: d, maximumFractionDigits: d});
const fmtDate = s => { const [y, m, d] = s.split('-'); return `${+d} ${MON[m - 1]} ${y}`; };
const dow = s => (new Date(s + 'T00:00:00Z').getUTCDay() + 6) % 7;   // 0 = Monday
const mean = a => { const v = a.filter(x => x != null && !isNaN(x)); return v.length ? v.reduce((s, x) => s + x, 0) / v.length : null; };

// rows: [{date:'YYYY-MM-DD', pilgrims, tonsures, ...}]
const ROWS = DATA.date.map((d, i) => { const r = {date: d}; for (const k in DATA) if (k !== 'date') r[k] = DATA[k][i]; return r; });
const YEARS = [...new Set(ROWS.map(r => r.date.slice(0, 4)))];
const LAST = ROWS[ROWS.length - 1].date;

const MONTHS = [...new Set(ROWS.map(r => r.date.slice(0, 7)))];
const fmtMonth = m => `${MON[+m.slice(5, 7) - 1]} ${m.slice(0, 4)}`;

function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) k === 'class' ? e.className = v : e.setAttribute(k, v);
  kids.forEach(k => e.append(k));
  return e;
}
function group(label, ...kids) { return el('div', {class: 'fgroup'}, label ? el('span', {}, label) : '', ...kids); }

// a row of pill buttons, one of which is selected
function chips(options, value, onChange, opts = {}) {
  const box = el('div', {class: 'chips' + (opts.scroll ? ' scroll' : ''), role: 'group', 'aria-label': opts.label || ''});
  const set = v => box.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === v));
  options.forEach(([v, t, disabled]) => {
    const b = el('button', {type: 'button', class: 'chip', 'data-v': v}, t);
    if (disabled) b.disabled = true;
    b.onclick = () => { set(v); onChange(v); };
    box.append(b);
  });
  set(value);
  box.select = set;
  if (opts.scroll) requestAnimationFrame(() => { const on = box.querySelector('[aria-pressed="true"]'); if (on) box.scrollLeft = on.offsetLeft - box.clientWidth + on.offsetWidth + 8; });
  return box;
}

// two-handle month slider
function rangeSlider(months, state, onChange) {
  const max = months.length - 1;
  const a = el('input', {type: 'range', min: 0, max, step: 1, 'aria-label': 'First month'});
  const b = el('input', {type: 'range', min: 0, max, step: 1, 'aria-label': 'Last month'});
  const fill = el('div', {class: 'range-fill'});
  const label = el('div', {class: 'range-label'});
  const box = el('div', {class: 'range'}, label, el('div', {class: 'range-box'}, el('div', {class: 'range-track'}, fill), a, b),
                 el('div', {class: 'range-ends'}, el('span', {}, fmtMonth(months[0])), el('span', {}, fmtMonth(months[max]))));
  let frame = 0;
  const paint = () => {
    const i = +a.value, j = +b.value;
    fill.style.left = (i / max * 100) + '%'; fill.style.width = ((j - i) / max * 100) + '%';
    a.style.zIndex = i > max * .85 ? 3 : 1; b.style.zIndex = 2;   // keep the start handle reachable at the far right
    label.textContent = i === j ? fmtMonth(months[i]) : `${fmtMonth(months[i])} to ${fmtMonth(months[j])}`;
  };
  const update = () => {
    state.from = months[+a.value]; state.to = months[+b.value]; paint();
    cancelAnimationFrame(frame); frame = requestAnimationFrame(() => onChange(true));
  };
  a.oninput = () => { if (+a.value > +b.value) a.value = b.value; update(); };
  b.oninput = () => { if (+b.value < +a.value) b.value = a.value; update(); };
  box.set = (from, to) => { a.value = Math.max(0, months.indexOf(from)); b.value = months.indexOf(to) < 0 ? max : months.indexOf(to); paint(); };
  box.set(state.from, state.to);
  return box;
}

const PRESETS = [['3m', '3 months', 3, 'day'], ['1y', '1 year', 12, 'week'], ['3y', '3 years', 36, 'month'], ['all', 'All', 0, 'month']];
const presetView = (p, months) => p[0] === 'all' && months.length <= 14 ? 'day' : p[3];
// date range + daily/weekly/monthly: the filters shared by the time charts
function timeFilters(months, state, redraw) {
  const view = chips([['day', 'Daily'], ['week', 'Weekly'], ['month', 'Monthly']], state.view, v => { state.view = v; redraw(); }, {label: 'Show as'});
  const presets = chips(PRESETS.filter(p => !p[2] || p[2] < months.length).map(p => [p[0], p[1]]), state.preset || '', v => {
    const p = PRESETS.find(x => x[0] === v);
    state.preset = v;
    state.from = p[2] ? months[Math.max(0, months.length - p[2])] : months[0];
    state.to = months[months.length - 1];
    state.view = presetView(p, months); view.select(state.view);
    slider.set(state.from, state.to);
    redraw();
  }, {label: 'Date range'});
  const slider = rangeSlider(months, state, () => { state.preset = ''; presets.select(''); redraw(); });
  return [group('Range', presets), slider, group('Show', view)];
}

// A chart block whose filters live in its own .filters row; Reset brings back the defaults
function chartCard(id, defaults, controls, draw) {
  const card = document.getElementById(id);
  const ctl = card.querySelector('.filters'), canvas = card.querySelector('canvas');
  let state = {...defaults}, chart = null;
  const reset = el('button', {type: 'button', class: 'reset', hidden: ''}, 'Reset');
  const redraw = () => {
    if (chart) chart.destroy();
    chart = draw(canvas, state);
    reset.hidden = JSON.stringify(state) === JSON.stringify(defaults);
  };
  const build = () => ctl.replaceChildren(...controls(state, redraw), reset);
  reset.onclick = () => { state = {...defaults}; build(); redraw(); };
  build(); redraw();
}
const inRange = (rows, s) => rows.filter(r => { const m = r.date.slice(0, 7); return m >= s.from && m <= s.to; });
const yearChips = (years, state, key, redraw, allLabel) =>
  chips([['all', allLabel], ...years.map(y => [y, y])], state[key], v => { state[key] = v; redraw(); }, {scroll: true, label: 'Year'});

// group rows by day / ISO week (Monday) / month and average a field
function aggregate(rows, field, view) {
  if (view === 'day') return rows.filter(r => r[field] != null).map(r => ({key: r.date, label: fmtDate(r.date), v: r[field]}));
  const g = new Map();
  for (const r of rows) {
    if (r[field] == null) continue;
    let key;
    if (view === 'month') key = r.date.slice(0, 7);
    else { const t = Date.parse(r.date + 'T00:00:00Z') - dow(r.date) * 864e5; key = new Date(t).toISOString().slice(0, 10); }
    if (!g.has(key)) g.set(key, []);
    g.get(key).push(r[field]);
  }
  return [...g.keys()].sort().map(k => ({key: k, v: mean(g.get(k)),
    label: view === 'month' ? fmtMonth(k) : 'Week of ' + fmtDate(k)}));
}
const rolling = (vals, n) => vals.map((_, i) => mean(vals.slice(Math.max(0, i - n + 1), i + 1)));

function lineChart(canvas, pts, opts) {
  const vals = pts.map(p => p.v);
  const ds = opts.view === 'day' && pts.length > 20
    ? [{label: 'Each day', data: vals, borderColor: ROSE, borderWidth: 1, pointRadius: 0, tension: 0},
       {label: '7-day average', data: rolling(vals, 7), borderColor: BLUE, borderWidth: 2.2, pointRadius: 0, tension: 0}]
    : [{label: opts.label, data: vals, borderColor: BLUE, backgroundColor: BLUE, borderWidth: 2.2,
        pointRadius: pts.length < 40 ? 3 : 0, tension: 0}];
  return new Chart(canvas, {
    type: 'line',
    data: {labels: pts.map(p => p.label), datasets: ds},
    options: {
      responsive: true, maintainAspectRatio: false, spanGaps: true,
      interaction: {mode: 'index', intersect: false},
      plugins: {legend: {display: ds.length > 1, position: 'bottom', labels: {boxWidth: 14}},
                tooltip: {callbacks: {label: c => ` ${c.dataset.label}: ${opts.fmt(c.parsed.y)}`}}},
      scales: {x: {grid: {display: false}, ticks: {maxTicksLimit: 9, maxRotation: 0, autoSkip: true}},
               y: {beginAtZero: true, grid: {color: '#f0ebee'}, title: {display: !!opts.unit, text: opts.unit},
                   ticks: {callback: v => nf(v, v < 10 && v % 1 ? 1 : 0)}}}
    }
  });
}

// value labels at the end of bars
const barLabels = {
  id: 'barLabels',
  afterDatasetsDraw(chart, _, o) {
    if (!o || !o.fmt) return;
    const {ctx} = chart, meta = chart.getDatasetMeta(0), horiz = chart.options.indexAxis === 'y';
    ctx.save(); ctx.font = '500 13px Hind, "Segoe UI", sans-serif'; ctx.fillStyle = INK;
    meta.data.forEach((bar, i) => {
      const v = chart.data.datasets[0].data[i]; if (v == null) return;
      const t = o.fmt(v);
      if (horiz) { ctx.textBaseline = 'middle'; ctx.textAlign = v >= 0 ? 'left' : 'right'; ctx.fillText(t, bar.x + (v >= 0 ? 6 : -6), bar.y); }
      else { ctx.textBaseline = 'bottom'; ctx.textAlign = 'center'; ctx.fillText(t, bar.x, bar.y - 4); }
    });
    ctx.restore();
  }
};

// 0. Hero heatmap: one square per day, darker = fewer pilgrims, gold = more
(function heatmap() {
  const box = document.getElementById('heat');
  let period = 'last';
  const byDate = new Map(ROWS.map(r => [r.date, r.pilgrims]));
  const lastY = LAST.slice(0, 4);
  const opts = [['last', 'Last 12 months'], ...[...YEARS].reverse().filter(y => y >= '2021').map(y => [y, y === lastY ? y + ' so far' : y])];
  document.getElementById('heat-period').replaceWith(chips(opts, 'last', v => { period = v; draw(); }, {scroll: true, label: 'Period'}));
  const stops = ['#6e1f2f', '#b5532f', '#d9a441', '#ffe08a'];
  const ramp = d3ramp(stops);
  let first = true;
  function draw() {
    const end = period === 'last' || period === lastY ? LAST : period + '-12-31';
    const startD = period === 'last' ? new Date(Date.parse(LAST) - 364 * 864e5).toISOString().slice(0, 10) : period + '-01-01';
    const t0 = Date.parse(startD) - dow(startD) * 864e5, t1 = Date.parse(end);
    const days = [];
    for (let t = t0; t <= t1; t += 864e5) { const d = new Date(t).toISOString().slice(0, 10); days.push({d, v: d < startD ? undefined : byDate.get(d)}); }
    const vals = days.map(x => x.v).filter(v => v != null).sort((a, b) => a - b);
    const lo = vals[Math.floor(vals.length * .05)], hi = vals[Math.floor(vals.length * .95)];
    const weeks = Math.ceil(days.length / 7);
    const W = box.clientWidth || 900, left = 34, top = 18;
    const cell = Math.max(4, Math.min(18, Math.floor((W - left) / weeks) - 2)), gap = cell > 8 ? 3 : 1;
    const width = left + weeks * (cell + gap), height = top + 7 * (cell + gap);
    const NS = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', `0 0 ${width} ${height}`); svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'Calendar of daily pilgrims; lighter and gold squares are busier days');
    svg.style.maxWidth = width + 'px';
    const txt = (x, y, s, anchor = 'start') => { const t = document.createElementNS(NS, 'text'); t.setAttribute('x', x); t.setAttribute('y', y); t.setAttribute('text-anchor', anchor); t.textContent = s; svg.append(t); };
    ['Mon', '', 'Wed', '', 'Fri', '', 'Sun'].forEach((s, i) => s && txt(0, top + i * (cell + gap) + cell * .8, s));
    let lastMonth = '', lastCol = -9;
    days.forEach((x, i) => {
      const col = Math.floor(i / 7), row = i % 7;
      const m = x.d.slice(5, 7);
      if (row === 0 && m !== lastMonth) { if (col - lastCol >= 3) { txt(left + col * (cell + gap), 11, MON[+m - 1]); lastCol = col; } lastMonth = m; }
      if (x.v === undefined && x.d < startD) return;
      const r = document.createElementNS(NS, 'rect');
      r.setAttribute('x', left + col * (cell + gap)); r.setAttribute('y', top + row * (cell + gap));
      r.setAttribute('width', cell); r.setAttribute('height', cell); r.setAttribute('rx', Math.min(3, cell / 4));
      if (x.v == null) { r.setAttribute('fill', 'none'); r.setAttribute('stroke', 'rgba(255,255,255,.15)'); }
      else r.setAttribute('fill', ramp(Math.max(0, Math.min(1, (x.v - lo) / (hi - lo)))));
      r.setAttribute('class', 'c'); if (first) r.style.setProperty('--i', col);
      r.dataset.d = x.d;
      svg.append(r);
    });
    first = false;
    const tip = document.createElement('div');
    tip.style.cssText = 'position:absolute;pointer-events:none;background:#fff;color:#231c2b;border-radius:6px;padding:6px 10px;font-size:14px;box-shadow:0 4px 14px rgba(0,0,0,.25);display:none;white-space:nowrap';
    svg.addEventListener('pointermove', e => {
      const d = e.target.dataset && e.target.dataset.d;
      if (!d) { tip.style.display = 'none'; return; }
      const v = byDate.get(d);
      tip.textContent = `${DAYS[dow(d)].slice(0, 3)}, ${fmtDate(d)}: ${v == null ? 'no post' : nf(v) + ' pilgrims'}`;
      const b = box.getBoundingClientRect();
      tip.style.display = 'block';
      tip.style.left = Math.min(e.clientX - b.left + 12, b.width - tip.offsetWidth) + 'px';
      tip.style.top = (e.clientY - b.top - 38) + 'px';
    });
    svg.addEventListener('pointerleave', () => tip.style.display = 'none');
    box.replaceChildren(svg, tip);
    document.getElementById('heat-lo').textContent = nf(lo);
    document.getElementById('heat-hi').textContent = nf(hi);
  }
  function d3ramp(cs) {
    const rgb = cs.map(c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)));
    return t => { const x = t * (rgb.length - 1), i = Math.min(rgb.length - 2, Math.floor(x)), f = x - i;
      return 'rgb(' + rgb[i].map((c, k) => Math.round(c + (rgb[i + 1][k] - c) * f)).join(',') + ')'; };
  }
  draw();
  let w = box.clientWidth; window.addEventListener('resize', () => { if (Math.abs(box.clientWidth - w) > 30) { w = box.clientWidth; draw(); } });
})();


// 1. Pilgrim trend
chartCard('c-trend', {from: MONTHS[0], to: MONTHS[MONTHS.length - 1], view: 'month', preset: 'all'},
  (s, redraw) => timeFilters(MONTHS, s, redraw),
  (cv, s) => lineChart(cv, aggregate(inRange(ROWS, s), 'pilgrims', s.view),
                       {view: s.view, label: 'Pilgrims per day', unit: 'pilgrims per day', fmt: v => nf(v)}));

// 2. Daily pilgrims for a chosen year and month
chartCard('c-daily', {year: LAST.slice(0, 4), month: 'all'}, (s, redraw) => {
  let monthChips;
  const monthOpts = () => [['all', 'Whole year'], ...MON.map((m, i) => { const k = String(i + 1).padStart(2, '0'); return [k, m, !MONTHS.includes(s.year + '-' + k)]; })];
  const years = chips([...YEARS].reverse().map(y => [y, y]), s.year, v => {
    s.year = v; if (s.month !== 'all' && !MONTHS.includes(v + '-' + s.month)) s.month = 'all';
    const fresh = chips(monthOpts(), s.month, m => { s.month = m; redraw(); }, {scroll: true, label: 'Month'});
    monthChips.replaceWith(fresh); monthChips = fresh; redraw();
  }, {scroll: true, label: 'Year'});
  monthChips = chips(monthOpts(), s.month, m => { s.month = m; redraw(); }, {scroll: true, label: 'Month'});
  return [group('Year', years), group('Month', monthChips)];
}, (cv, s) => {
  const rows = ROWS.filter(r => r.date.startsWith(s.year) && (s.month === 'all' || r.date.slice(5, 7) === s.month));
  return lineChart(cv, aggregate(rows, 'pilgrims', 'day'), {view: 'day', label: 'Pilgrims', unit: 'pilgrims', fmt: v => nf(v)});
});

// 3. Weekday pattern: each day vs the mean of the 29 days around it (from April 2022)
const POST = ROWS.filter(r => r.date >= '2022-04-01' && r.pilgrims != null);
POST.forEach((r, i) => { r.ratio = r.pilgrims / mean(POST.slice(Math.max(0, i - 14), i + 15).map(x => x.pilgrims)); });
const postYears = [...new Set(POST.map(r => r.date.slice(0, 4)))];
chartCard('c-weekday', {period: 'all'}, (s, redraw) => [group('Period', yearChips(postYears, s, 'period', redraw, 'Since Apr 2022'))], (cv, s) => {
  const rows = POST.filter(r => s.period === 'all' || r.date.startsWith(s.period));
  const pct = DAYS.map((_, d) => { const m = mean(rows.filter(r => dow(r.date) === d).map(r => r.ratio)); return m == null ? null : (m - 1) * 100; });
  const avg = DAYS.map((_, d) => mean(rows.filter(r => dow(r.date) === d).map(r => r.pilgrims)));
  const lim = Math.max(...pct.map(v => Math.abs(v || 0))) + 5;
  return new Chart(cv, {
    type: 'bar', plugins: [barLabels],
    data: {labels: DAYS, datasets: [{data: pct, backgroundColor: pct.map(v => v >= 0 ? BLUE : GREY), borderRadius: 3, barPercentage: .7}]},
    options: {indexAxis: 'y', responsive: true, maintainAspectRatio: false,
      plugins: {legend: {display: false}, barLabels: {fmt: v => (v > 0 ? '+' : '') + v.toFixed(1) + '%'},
                tooltip: {callbacks: {label: c => ` ${(c.raw > 0 ? '+' : '') + c.raw.toFixed(1)}% vs the weeks around it, ${nf(avg[c.dataIndex])} pilgrims on average`}}},
      scales: {x: {min: -lim, max: lim, grid: {color: c => c.tick.value === 0 ? '#9ca3af' : 'transparent'}, ticks: {display: false}},
               y: {grid: {display: false}, ticks: {color: INK, font: {size: 14}}}}}
  });
});

// 4. Month of the year
const yearDays = y => ROWS.filter(r => r.date.startsWith(y)).length;
const fullYears = YEARS.filter(y => y >= '2023' && yearDays(y) >= 350);
chartCard('c-season', {period: 'all'}, (s, redraw) =>
  [group('Year', yearChips(YEARS, s, 'period', redraw, `${fullYears[0]}–${fullYears[fullYears.length - 1]} average`))], (cv, s) => {
  const rows = ROWS.filter(r => s.period === 'all' ? fullYears.includes(r.date.slice(0, 4)) : r.date.startsWith(s.period));
  const vals = MON.map((_, i) => mean(rows.filter(r => +r.date.slice(5, 7) === i + 1).map(r => r.pilgrims)));
  const top = [...vals].filter(v => v != null).sort((a, b) => b - a).slice(0, 2);
  const lo = Math.min(...vals.filter(v => v != null));
  return new Chart(cv, {
    type: 'bar', plugins: [barLabels],
    data: {labels: MON, datasets: [{data: vals, backgroundColor: vals.map(v => top.includes(v) ? GOLD : LIGHT), borderRadius: 3, barPercentage: .7}]},
    options: {responsive: true, maintainAspectRatio: false,
      plugins: {legend: {display: false}, barLabels: {fmt: v => (v / 1000).toFixed(1) + 'k'},
                tooltip: {callbacks: {title: c => MONF[c[0].dataIndex], label: c => ` ${nf(c.raw)} pilgrims a day on average`}}},
      scales: {x: {grid: {display: false}}, y: {min: Math.floor(lo * .9 / 5000) * 5000, grid: {color: '#f0ebee'}, ticks: {callback: v => nf(v)}}}}
  });
});

// 5. Busiest and quietest days
function topTable(id, dir) {
  const card = document.getElementById(id), tbody = card.querySelector('tbody'), ctl = card.querySelector('.filters');
  const state = {period: 'all'};
  const draw = () => {
    const rows = POST.filter(r => state.period === 'all' || r.date.startsWith(state.period))
      .sort((a, b) => dir * (b.pilgrims - a.pilgrims)).slice(0, 10);
    tbody.replaceChildren(...rows.map(r => el('tr', {}, el('td', {}, fmtDate(r.date)), el('td', {}, DAYS[dow(r.date)]), el('td', {class: 'n'}, nf(r.pilgrims)))));
  };
  ctl.append(group('Period', yearChips(postYears, state, 'period', draw, 'Since Apr 2022')));
  draw();
}
topTable('t-busy', 1);
topTable('t-quiet', -1);

// 6. Other figures
for (const m of OTHER_META) {
  const pts = ROWS.filter(r => r[m.col] != null);
  if (pts.length < 20) continue;
  const months = MONTHS.filter(x => x >= pts[0].date.slice(0, 7));
  const short = months.length <= 14;
  chartCard('c-' + m.col, {from: months[0], to: months[months.length - 1], view: short ? 'day' : 'month', preset: 'all'},
    (s, redraw) => timeFilters(months, s, redraw),
    (cv, s) => lineChart(cv, aggregate(inRange(ROWS, s), m.col, s.view),
                         {view: s.view, label: m.title, unit: m.unit, fmt: v => nf(v, m.dec)}));
}
"""


def block(id_, title, cap, tall=False, tag="section"):
    return (f'<{tag} id="{id_}"><div class="head"><div><h2>{title}</h2><p class="cap">{cap}</p></div></div>'
            f'<div class="filters"></div><div class="chart{" tall" if tall else ""}"><canvas></canvas></div></{tag}>')


def table_block(id_, title, cap):
    return (f'<div id="{id_}"><div class="head"><div><h2>{title}</h2><p class="cap">{cap}</p></div></div>'
            f'<div class="filters"></div><table><thead><tr><th>Date</th><th>Day</th><th class="n">Pilgrims</th></tr></thead>'
            f'<tbody></tbody></table></div>')


def font_css():
    """Embed the fonts kept in ./fonts so the report looks the same offline."""
    import base64
    faces = [("Tiro Telugu", 400, "tiro-telugu-latin-400-normal.woff2", "U+0000-00FF,U+2000-206F,U+20B9"),
             ("Tiro Telugu", 400, "tiro-telugu-telugu-400-normal.woff2", "U+0C00-0C7F,U+200C-200D,U+25CC"),
             ("Hind", 400, "hind-latin-400-normal.woff2", None), ("Hind", 500, "hind-latin-500-normal.woff2", None),
             ("Hind", 600, "hind-latin-600-normal.woff2", None)]
    out = []
    for fam, wt, fn, rng in faces:
        path = os.path.join(HERE, "fonts", fn)
        if not os.path.exists(path):
            continue
        b64 = base64.b64encode(open(path, "rb").read()).decode()
        out.append(f"@font-face{{font-family:'{fam}';font-weight:{wt};font-style:normal;font-display:swap;"
                   f"src:url(data:font/woff2;base64,{b64}) format('woff2'){';unicode-range:' + rng if rng else ''}}}")
    return "\n".join(out)


def clean(d):
    """Hide obvious typos in the other figures."""
    d = d.copy()
    if "tonsures" in d:
        share = d["tonsures"] / d["pilgrims"]
        d.loc[(share < .05) | (share > .9), "tonsures"] = None
    if "hundi_cr" in d:
        d.loc[d["hundi_cr"] < .15, "hundi_cr"] = None
    return d


def other_section(d):
    metrics = [m for m in OTHER if m[0] in d and d[m[0]].notna().sum() >= 20]
    if not metrics:
        return "", []
    last = d.index.max()
    win = d[d.index > last - pd.Timedelta(days=30)]
    yago = d[(d.index > last - pd.DateOffset(years=1) - pd.Timedelta(days=30)) & (d.index <= last - pd.DateOffset(years=1))]
    rows, cards, meta = [], [], []
    for col, title, unit, fmt, note in metrics:
        s = d[col].dropna()
        latest = fmt.format(s.iloc[-1]) + ("" if s.index[-1] == last else f" ({s.index[-1]:%d %b})")
        a, b = win[col].mean(), yago[col].mean()
        chg = f"{(a / b - 1) * 100:+.1f}%" if pd.notna(a) and pd.notna(b) and b else "–"
        rows.append(f"<tr><td>{title}</td><td class='n'>{latest}</td><td class='n'>{fmt.format(a) if pd.notna(a) else '–'}</td>"
                    f"<td class='n'>{fmt.format(b) if pd.notna(b) else '–'}</td><td class='n'>{chg}</td><td class='n'>{s.index[0]:%b %Y}</td></tr>")
        cards.append(block("c-" + col, title, note or "Average per day for the period you pick."))
        meta.append({"col": col, "title": title, "unit": unit, "dec": 2 if "lakh" in unit or "crore" in unit else 0})
    html = f"""
<section id="other"><div class="head"><div><h2>Beyond the darshan count</h2>
<p class="cap">The rest of each day's TTD post. Compartments and wait time describe the next morning.</p></div></div>
<table><tr><th>Figure</th><th class="n">Latest day</th><th class="n">Last 30 days</th><th class="n">Same 30 days a year earlier</th><th class="n">Change</th><th class="n">Data since</th></tr>
{''.join(rows)}</table></section>
{''.join(cards)}"""
    return html, meta


def build(src="darshan.csv", out="darshan_report.html", served=False):
    d = clean(pd.read_csv(src, parse_dates=["date"]).sort_values("date").set_index("date"))
    p = d["pilgrims"]
    f = lambda v: f"{v:,.0f}"

    last = p.index.max(); ly = last.year
    cur = p[p.index.year == ly].mean()
    prev = p[(p.index.year == ly - 1) & (p.index <= last - pd.DateOffset(years=1))].mean()
    chg = (cur / prev - 1) * 100
    chg_html = f'<span class="{"up" if chg > 0 else "down"}">{chg:+.1f}%</span>'
    rec_d, rec_v = p.idxmax(), p.max()

    post = p[p.index >= "2022-04-01"]
    idx = post / post.rolling(29, center=True, min_periods=15).mean()
    pct = (idx.groupby(idx.index.dayofweek).mean() - 1) * 100
    pct.index = list(FULLW.values())
    full_years = [y for y, n in p.groupby(p.index.year).size().items() if y >= 2023 and n >= 350]
    seas = p[p.index.year.isin(full_years)]
    season = seas.groupby(seas.index.month).mean(); season.index = MN
    peak = " and ".join(FULLM[m] for m in season.sort_values(ascending=False).index[:2])
    yearly = p.groupby(p.index.year).agg(["mean", "count", "max"])
    hl = ' class="hl"'
    yrows = "".join(f"<tr{hl if y == ly else ''}><td>{y}{' (part)' if r['count'] < 360 else ''}</td><td class='n'>{f(r['mean'])}</td>"
                    f"<td class='n'>{int(r['count'])}</td><td class='n'>{f(r['max'])}</td></tr>" for y, r in yearly.iterrows())

    other_html, other_meta = other_section(d)

    # data for the browser: column arrays, empty cells as null
    cols = ["pilgrims"] + [m["col"] for m in other_meta]
    data = {"date": [x.strftime("%Y-%m-%d") for x in d.index]}
    for c in cols:
        data[c] = [None if (v is None or (isinstance(v, float) and math.isnan(v))) else (int(v) if float(v).is_integer() else round(float(v), 3))
                   for v in d[c].tolist()]
    with open(os.path.join(HERE, "chart.umd.js"), encoding="utf-8") as fh:
        chartjs = fh.read()

    stats = (f'<div class="stat"><div class="v">{f(p.iloc[-1])}</div><div class="l">latest day, {last:%a %d %b}</div></div>'
             f'<div class="stat"><div class="v">{f(cur)}</div><div class="l">daily average, {ly}</div></div>'
             f'<div class="stat"><div class="v">{f(rec_v)}</div><div class="l">record, {rec_d:%a %d %b %Y}</div></div>')
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Tirumala darshan, day by day</title>
<style>{font_css()}
{CSS}</style></head><body>
<!--TOOLBAR-->
<header class="hero"><div class="wrap">
<p class="te" lang="te">ఓం నమో వేంకటేశాయ</p>
<h1>Darshan at Tirumala, day by day</h1>
<p class="lede">In {ly} so far, <b>{f(cur)}</b> pilgrims a day have had darshan, {chg_html} on the same dates in {ly - 1}.
{pct.idxmax()}s are the busiest days and {pct.idxmin()}s the quietest. {peak} are the peak months.</p>
<div class="stats">{stats}</div>
<div class="heat-head"><div><h2>Every day, at a glance</h2><p>Each square is a day. Gold means a crowded day; dark red, a quiet one.</p></div>
<div id="heat-period"></div></div>
<div id="heat"></div>
<div class="legend"><span id="heat-lo"></span><i></i><span id="heat-hi"></span><span>pilgrims</span></div>
</div></header>

<main><div class="wrap">
{block("c-trend", "Pilgrims over time", "Covid limits in 2020–21, then a steady rise since 2022. The daily view adds a 7-day average.", tall=True)}
{block("c-daily", "One year, day by day", "Light line: each day. Dark line: 7-day average.")}
<section><div class="two">
{block("c-weekday", "Day of the week", "How each weekday compares with the four weeks around it.", tag="div")}
{block("c-season", "Month of the year", "Average pilgrims per day. Gold: the two busiest months.", tag="div")}
</div></section>
<section><div class="two">
{table_block("t-busy", "Busiest days", "Mostly summer-holiday weekends.")}
{table_block("t-quiet", "Quietest days", "Mostly eclipse days, when the temple closes for hours, and Cyclone Michaung in December 2023.")}
</div></section>
<section id="years"><div class="head"><div><h2>Year by year</h2><p class="cap">2020 starts at the July reopening.</p></div></div>
<table><tr><th>Year</th><th class="n">Average per day</th><th class="n">Days reported</th><th class="n">Busiest day</th></tr>{yrows}</table></section>
{other_html}
<section id="notes"><h2>About the data</h2>
<ul class="notes"><li>Every figure comes from TTD's daily “Total pilgrims who had darshan” posts on news.tirumala.org.</li>
<li>Posts before July 2020 are left out: their titles don't give the year and many count only 3am to 6pm.</li>
<li>Obvious typos, such as 874,346 pilgrims, are dropped. A few days have no post.</li>
<li>The weekday pattern and the busiest and quietest days start in April 2022, after Covid limits ended.</li></ul></section>
</div></main>
<footer><div class="wrap">Built from {len(p):,} daily posts, {p.index.min():%d %b %Y} to {last:%d %b %Y}. An independent summary of figures TTD publishes on
<a href="https://news.tirumala.org/category/darshan/" style="color:inherit">news.tirumala.org</a>; not an official TTD site.</div></footer>
<script>{chartjs}</script>
<script>const DATA = {json.dumps(data, separators=(",", ":"))};
const OTHER_META = {json.dumps(other_meta, ensure_ascii=False)};
{APP_JS}</script>
</body></html>"""
    html = html.replace("<!--TOOLBAR-->", REFRESH_UI if served else "")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


if __name__ == "__main__":
    print("wrote", build(sys.argv[1] if len(sys.argv) > 1 else "darshan.csv",
                         sys.argv[2] if len(sys.argv) > 2 else "darshan_report.html"))

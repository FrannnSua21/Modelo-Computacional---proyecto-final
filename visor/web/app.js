import { Relief, scales, stops, unpack } from './map.js';
import { showNetwork } from './network.js';
const $ = (s) => document.querySelector(s),
  $$ = (s) => [...document.querySelectorAll(s)];
const icons = {
  prev: 'M17 5l-8 7 8 7M5 5v14',
  next: 'M7 5l8 7-8 7M19 5v14',
  cloud: 'M7 19h11a4 4 0 0 0 .8-7.91A7 7 0 0 0 5.2 9.5 4.9 4.9 0 0 0 7 19Z',
  search: 'M17 17l4 4M18 10.5A7.5 7.5 0 1 1 3 10.5a7.5 7.5 0 1 1 15 0Z',
  refresh: 'M20 11a8 8 0 1 0-1.5 6M20 4v7h-7',
  camera: 'M3 7h4l2-3h6l2 3h4v13H3ZM16 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0',
  help: 'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M9 9a3 3 0 1 1 4 3c-1 .5-1 1-1 2m0 3v.1',
  pan: 'M12 2v20M2 12h20M9 5l3-3 3 3M9 19l3 3 3-3M5 9l-3 3 3 3m14-6 3 3-3 3',
  orbit: 'M5 16c-6-2-3-9 7-9s14 7 4 9H9m4-4-4 4 4 4M12 3v5',
  home: 'M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
  full: 'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
  plus: 'M5 12h14M12 5v14',
  minus: 'M5 12h14',
  play: 'M6 3l14 9-14 9Z',
  pause: 'M7 5h2v14H7zm8 0h2v14h-2z',
  compare: 'M3 7h17l-4-4M21 17H4l4 4',
  download: 'M12 3v12M7 10l5 5 5-5M4 16v5h16v-5',
  down: 'M6 9l6 6 6-6',
  close: 'M5 5l14 14M5 19 19 5',
  tune: 'M3 6h4m4 0h10M3 12h10m4 0h4M3 18h4m4 0h10M7 4h4v4H7zm6 6h4v4h-4zM7 16h4v4H7z',
  network:
    'M6 6h12L6 18h12ZM8 6a2 2 0 1 1-4 0 2 2 0 0 1 4 0M20 6a2 2 0 1 1-4 0 2 2 0 0 1 4 0M8 18a2 2 0 1 1-4 0 2 2 0 0 1 4 0M20 18a2 2 0 1 1-4 0 2 2 0 0 1 4 0',
};
const icon = (name) =>
  '<svg viewBox="0 0 24 24" fill="' +
  (['play', 'pause'].includes(name) ? 'currentColor' : 'none') +
  '" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round" stroke-linecap="round"><path d="' +
  icons[name] +
  '"/></svg>';
$$('[data-icon]').forEach((b) => {
  b.innerHTML = icon(b.dataset.icon);
  if (b.title) b.setAttribute('aria-label', b.title);
});
const months = [
  '12 meses',
  'Enero',
  'Febrero',
  'Marzo',
  'Abril',
  'Mayo',
  'Junio',
  'Julio',
  'Agosto',
  'Septiembre',
  'Octubre',
  'Noviembre',
  'Diciembre',
  'Año natural',
  'Mes a mes',
];
$('#period').innerHTML = months.map((m, i) => '<option value="' + i + '">' + m + '</option>').join('');
let map,
  data,
  frame = 24,
  scope = 'country',
  city = 20,
  period = -1,
  layer = 0,
  reference = null,
  choosing = false,
  playing = false,
  offline = false;
let trace,
  projection,
  grid,
  meshKey,
  version = 0,
  sequence = 0,
  markerBoxes = [],
  pointBoxes = [],
  timer,
  toastTimer,
  hoverFrame;
const meshCache = new Map(),
  gridCache = new Map();
const historic = () => period >= 0;
const region = () => data.places[city].region;
const area = () => (scope === 'country' ? 25 : scope === 'region' ? region() : city);
const label = () =>
  scope === 'country' ? 'Perú' : (scope === 'city' ? data.cities : data.regions)[area()];
const last = () => (historic() ? data.years.length - 1 : 24);
const fix = (n, d = 1) => Number(n).toFixed(d).replace('.', ',').replace('-', '−');
const signed = (n, d) => (n > 0 ? '+' : '') + fix(n, d);
const temp = (n) => fix(n) + '°';
const hour = (i) => new Date(Date.parse(data.date + 'Z') + (i - 24) * 3600000);
const time = (i) => hour(i).toISOString().slice(11, 16);
const date = (i) =>
  hour(i).toLocaleDateString('es-PE', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  });
const liveSeries = () => (scope === 'city' ? data.live : data.liveAreas).map((row) => row[area()]);
const valueSeries = () => (scope === 'city' ? data.values : data.areas).map((row) => row[area()]);
const normalAt = (field, i) => (period === 14 ? data[field][i % 12] : data[field]);
const change = (j) =>
  projection
    ? projection.diffs[j]
    : data.values[frame][j] - (historic() ? normalAt('normal', frame)[j] : data.live[frame][j]);
const readingAt = (j) => (projection ? projection.values[j] : data.values[frame][j]);
const monthLabel = (i) =>
  new Date(Date.UTC(1981, i, 1)).toLocaleDateString('es-PE', {
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  });
const formatAt = (i) => (historic() ? monthLabel(i) : time(i));
const endIndex = () => (historic() ? data.frames[frame] : frame);
const targetDate = () =>
  historic() ? monthLabel(endIndex() + 1) : date(frame + 1) + ' · ' + time(frame + 1);
const playbackMs = () => (period === 14 ? 530 : historic() ? 900 : 1100) / Number($('#speed').value);
function thermal(v) {
  if (v < 3) return 'Muy frío';
  if (v < 11) return 'Frío';
  if (v < 20) return 'Templado';
  if (v < 28) return 'Cálido';
  return 'Caluroso';
}
function tint(v) {
  const u = Math.max(0, Math.min(6, (v + 6) / 7)),
    k = Math.min(5, Math.floor(u));
  return 'color-mix(in srgb,' + scales[0][k] + ' ' + 100 * (1 - u + k) + '%,' + scales[0][k + 1] + ')';
}
const forecasts = new Map();
async function getProjection(p, i, v) {
  return cached(forecasts, 6, [p, i, v].join(), async () => {
    const buf = await get('/projection?period=' + p + '&i=' + i);
    const size = new DataView(buf).getUint32(0, true);
    const meta = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, size)));
    return { ...meta, grid: new Int16Array(buf, 4 + size) };
  });
}
function notice(text) {
  const n = $('#notice');
  n.textContent = text;
  n.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (n.hidden = true), 3300);
}
async function get(url, json = false) {
  const res = await fetch(url);
  if (!res.ok) throw Error('No se pudo leer ' + url + '. Comprueba la ventana de run.bat.');
  return json ? res.json() : res.arrayBuffer();
}
function cached(cache, n, key, request) {
  if (!cache.has(key)) {
    if (cache.size >= n) cache.delete(cache.keys().next().value);
    cache.set(
      key,
      request().catch((e) => {
        cache.delete(key);
        throw e;
      }),
    );
  }
  return cache.get(key);
}
function getGrid(p, i, v) {
  return cached(
    gridCache,
    16,
    [p, i, v].join(),
    async () => new Int16Array(await get('/grid?period=' + p + '&i=' + i)),
  );
}
async function load(opts = {}) {
  const id = ++sequence;
  const p = opts.period ?? period,
    s = opts.scope ?? scope,
    j = opts.city ?? city;
  const target = s === 'country' ? 0 : s === 'region' ? data.places[j].region : j;
  const key = s === 'country' ? s : s + target;
  if (key !== meshKey && data) {
    $('#loading').textContent = 'Cargando relieve…';
    $('#loading').hidden = false;
  }
  try {
    const d = !data || period !== p || opts.force ? await get('/series?period=' + p, true) : data;
    if (id !== sequence) return;
    const end = d.values.length - 1;
    const i = Math.max(0, Math.min(end, opts.frame ?? (p !== period ? (p === -1 ? 24 : end) : frame)));
    const predictive = (opts.forecast ?? (projection && p === period)) && (p === -1 || d.frames[i] >= 11);
    const args = 'scope=' + s + '&city=' + target;
    const [terrain, field, model, pred] = await Promise.all([
      cached(meshCache, 3, key, async () => unpack(await get('/mesh?' + args))),
      predictive || s === 'city' ? null : getGrid(p, i, d.version),
      get('/trace?' + args + '&period=' + p + '&i=' + i, true),
      predictive ? getProjection(p, i, d.version) : null,
    ]);
    if (id !== sequence) return;
    if (!predictive && s !== 'city' && field.length / 2 < (s === 'country' ? terrain.info.vertices : 1))
      throw Error('Malla incompleta');
    if (key !== meshKey) {
      map.mesh(terrain, s, target);
      meshKey = key;
    }
    data = d;
    scope = s;
    city = j;
    period = p;
    frame = i;
    trace = model;
    projection = pred;
    grid = pred?.grid ?? field;
    version = d.version;
    map.history = historic();
    map.update(grid, readingAt(j), change(j), playing && i > 0 ? playbackMs() * 0.68 : 0);
    $('#loading').hidden = true;
    render();
    if (playing && i < last() && (projection || scope !== 'city'))
      (projection ? getProjection : getGrid)(period, i + 1, version).catch(() => {});
  } catch (e) {
    if (id !== sequence) return;
    stop();
    if (data) {
      $('#loading').hidden = true;
      notice(e.message);
    } else throw e;
  }
}
function stop() {
  playing = false;
  clearTimeout(scrub);
  clearTimeout(timer);
  $('#play').innerHTML = icon('play');
  $('#play').setAttribute('aria-label', 'Reproducir');
}
async function play() {
  if (!playing) return;
  const first = projection && historic() ? data.frames.findIndex(k=>k>=11) : 0;
  await load({ frame: frame >= last() ? first : frame + 1 });
  if (playing) {
    if (frame >= last()) stop();
    else timer = setTimeout(play, playbackMs());
  }
}
function step(i) {
  stop();
  return load({ frame: i });
}
function setScope(next, j = city) {
  stop();
  $('#filter').value = '';
  $('#nearby').scrollTop = 0;
  if (next !== 'city' || data.places[j].province !== $('#province').value) $('#province').value = '';
  $('#cities').close();
  $('#settings').hidden = true;
  hover();
  if (reference === j) reference = null;
  load({ scope: next, city: j });
}
function marker(x, y) {
  return markerBoxes.find((b) => x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h);
}
function click(x, y) {
  const m = marker(x, y);
  if (m) {
    setScope('city', m.id);
    return;
  }
  const pt = pointBoxes.find((b) => b.j < data.cities.length && Math.hypot(x - b.x, y - b.y) < 6);
  if (pt) {
    setScope('city', pt.j);
    return;
  }
  const hit = map.pick(x, y);
  if (hit && scope === 'country') setScope('region', hit.region);
}
function hover(x, y) {
  cancelAnimationFrame(hoverFrame);
  const tip = $('#hover');
  tip.hidden = true;
  if (!data || x == null) return;
  hoverFrame = requestAnimationFrame(() => {
    const m = marker(x, y);
    $('#gl').style.cursor = m ? 'pointer' : '';
    if (m) return;
    const point = pointBoxes.find((b) => Math.hypot(b.x - x, b.y - y) < 6);
    if (point && point.j < data.cities.length) $('#gl').style.cursor = 'pointer';
    const hit = point
      ? {
          region: data.siteRegions[point.j],
          alt: data.elev[point.j],
          temp: readingAt(point.j),
          diff: change(point.j),
        }
      : map.pick(x, y);
    if (!hit) return;
    const urban = scope === 'city';
    const name = point
      ? data.cities[point.j] || 'Punto ' + (point.j + 1)
      : urban
        ? hit.land === 1
          ? 'Área edificada'
          : hit.land === -1
            ? 'Agua'
            : 'Terreno'
        : data.regions[hit.region];
    const reading = urban && hit.land !== 1 ? '' : temp(hit.temp) + 'C · ' + thermal(hit.temp) + ' · ';
    tip.innerHTML =
      '<b>' +
      name +
      '</b><br>' +
      reading +
      Math.round(hit.alt) +
      ' m' +
      (reading && layer === 1 ? '<br>' + signed(hit.diff, 2) + ' °C' : '') +
      '<br><small>' +
      (point
        ? projection
          ? 'Transformer'
          : historic()
            ? 'NASA POWER'
            : 'Open-Meteo'
        : urban
          ? 'Entorno de ' + label()
          : 'Estimación · ' + (scope === 'country' ? 'Abrir región' : label())) +
      '</small>';
    tip.hidden = false;
    tip.style.left = Math.max(0, Math.min(map.camera.width - tip.offsetWidth - 8, x + 14)) + 'px';
    tip.style.top = Math.max(0, Math.min(map.camera.height - tip.offsetHeight - 8, y + 16)) + 'px';
  });
}

function paint() {
  if (!data) return;
  const el = $('#labels'),
    ctx = el.getContext('2d'),
    w = map.camera.width,
    h = map.camera.height;
  const ratio = map.canvas.width / w;
  if (el.width !== map.canvas.width || el.height !== map.canvas.height) {
    el.width = map.canvas.width;
    el.height = map.canvas.height;
  }
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.clearRect(0, 0, w, h);
  markerBoxes = [];
  pointBoxes = [];
  const camera = map.camera;
  const q = camera.now;
  $('.compass svg').style.transform =
    'rotate(' + Math.atan2(-Math.sin(q.turn), Math.cos(q.turn) * Math.cos(q.tilt)) + 'rad)';
  const circle = (x, y, r, c) => {
    ctx.beginPath();
    ctx.arc(x, y, r, 0, 2 * Math.PI);
    ctx.fillStyle = c;
    ctx.fill();
  };
  if (scope === 'country' && q.zoom < 2 && w > 620) {
    ctx.font = '11px Segoe UI';
    ctx.fillStyle = '#878581';
    ctx.textAlign = 'center';
    for (const [name, lat, lon] of [
      ['E C U A D O R', -1.65, -78.4],
      ['B R A S I L', -9.7, -66.8],
      ['B O L I V I A', -16.8, -66.9],
      ['P A C Í F I C O', -13, -81],
      ['C O L O M B I A', -0.6, -69.8],
    ]) {
      const [x, y] = map.project([(lon + 75) * 0.985, lat + 9.4, 0]);
      if (y > 80 && y < h - 85 && x > w * 0.05 && x < w - 95) ctx.fillText(name, x, y);
    }
  }
  if (scope === 'city' && city === 20 && $('#tags').checked && layer !== 2) {
    const [x, y] = map.project([3.1, -0.2, 0.1]);
    ctx.fillStyle = '#b7c6d6';
    ctx.textAlign = 'center';
    ctx.font = 'italic 14px Georgia';
    ctx.fillText('Lago Titicaca', x, y);
  }
  const priority = [
    ...new Set([
      scope === 'country' ? 20 : city,
      14,
      15,
      7,
      3,
      19,
      24,
      12,
      20,
      16,
      13,
      5,
      9,
      176,
      167,
      170,
      ...data.cities.keys(),
    ]),
  ];
  const sites = map.info.sites.map((p) => map.project(p));
  const province=$('#province').value;
  const included=j=>map.info.visible[j] && (scope!=='region'||!province||data.places[j]?.province===province);
  if (scope === 'region' || ($('#points').checked && scope !== 'city')) {
    sites.forEach(([x, y], j) => {
      if (included(j) && (j < data.cities.length || $('#points').checked)) {
        pointBoxes.push({ x, y, j });
        circle(x, y, 3.2, '#1b1b19');
        circle(x, y, 2.1, layer === 0 ? tint(readingAt(j)) : '#f1e4d1');
      }
    });
  }
  if (!$('#tags').checked) return;
  ctx.textAlign = 'left';
  ctx.textBaseline = 'middle';
  const limit = q.zoom > 1.35 ? 20 : Math.max(5, Math.min(11, Math.floor(h / 60)));
  for (const j of priority) {
    if (
      !included(j) ||
      markerBoxes.length >= limit * 2 ||
      (scope === 'country' && j >= 25 && q.zoom < 1.6)
    )
      continue;
    let [x, y] = sites[j];
    if (x < 8 || x > w - 5 || y < 57 || y > h - 12) continue;
    const name = data.cities[j],
      reading = [Math.round(readingAt(j)) + '°', signed(change(j)) + '°', Math.round(data.elev[j]) + ' m'][
        layer
      ];
    ctx.font = '600 12px Segoe UI, sans-serif';
    const nw = ctx.measureText(name).width;
    const len = nw + ctx.measureText(reading).width + 26;
    const left = [14, 19, 13, 12, 3, 6, 1, 10, 23].includes(j) || scope === 'city';
    const active = scope !== 'country' && j === city;
    const options = left ? [x - len - 12, x + 12] : [x + 12, x - len - 12];
    const u = options.find(
      (k) =>
        k > 7 &&
        k + len < w - 7 &&
        !(k < 258 && y > h - 115) &&
        !(k + len > w - 74 && y < 365) &&
        !(k < 515 && y < 76) &&
        !(projection && y < 117) &&
        !markerBoxes.some((b) => Math.abs(y - b.cy) < 32 && k < b.x + b.w + 9 && b.x < k + len + 9),
    );
    if (u == null) continue;
    const v = Math.round(y) - 13;
    ctx.strokeStyle = '#e4d9cb';
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(u > x ? u : u + len, y);
    ctx.stroke();
    circle(x, y, 4.5, '#1a1918');
    circle(x, y, 2.9, '#f3ead9');
    ctx.fillStyle = active ? '#eddfcb' : 'rgba(20,20,21,.91)';
    ctx.beginPath();
    ctx.roundRect(u, v, len, 26, 5);
    ctx.fill();
    ctx.fillStyle = active ? '#211f1c' : '#efebe6';
    ctx.fillText(name, u + 9, v + 13);
    ctx.fillStyle = active
      ? '#703f2b'
      : layer === 2
        ? '#e3d0b9'
        : (layer === 0 ? readingAt(j) > 20 : change(j) > 0)
          ? '#e5aa82'
          : '#adcae2';
    ctx.fillText(reading, u + nw + 17, v + 13);
    markerBoxes.push(
      { x: u, y: v, w: len, h: 26, id: j, cy: y },
      { x: x - 6, y: y - 6, w: 12, h: 12, id: j, cy: y },
    );
  }
}
function chart(sets, position, ticks = [], mini = false, normal = null) {
  const flat = sets.flat(),
    min = Math.min(...flat, normal ?? Infinity),
    max = Math.max(...flat, normal ?? -Infinity);
  const W = mini ? 90 : 320,
    H = mini ? 30 : 98,
    B = mini ? 28 : 76;
  const x = (i) => (i * W) / (sets[0].length - 1),
    y = (t) => B - ((B - 6) * (t - min)) / Math.max(0.01, max - min);
  const path = (row) =>
    row.map((v, i) => (i ? 'L' : 'M') + x(i).toFixed(1) + ',' + y(v).toFixed(1)).join(' ');
  const body = sets
    .map(
      (row, k) =>
        '<path d="' +
        path(row) +
        '" fill="none" stroke="' +
        (k ? '#95afc4' : '#dca580') +
        '" stroke-width="' +
        (mini ? 1.5 : 2) +
        '" stroke-linejoin="round" />',
    )
    .join('');
  const px = x(position);
  return (
    '<svg viewBox="0 0 ' +
    W +
    ' ' +
    H +
    '" preserveAspectRatio="none">' +
    (mini
      ? ''
      : [6, 41, 76].map((v) => '<path d="M0 ' + v + 'H320" stroke="#333335"/>').join('') +
        (normal == null
          ? ''
          : '<path d="M0 ' + y(normal) + 'H320" stroke="#938878" stroke-dasharray="3 4"/>') +
        '<path d="' +
        path(sets[0]) +
        'V76H0Z" fill="#bb815d" opacity=".1"/>') +
    body +
    (position < 0
      ? ''
      : '<path d="M' +
        px +
        ' 4V' +
        B +
        '" stroke="#ccad90" opacity=".6"/><circle cx="' +
        px +
        '" cy="' +
        y(sets[0][position]) +
        '" r="3.8" fill="#f0d5b7" stroke="#392d24"/>') +
    ticks
      .map(
        ([j, l]) =>
          '<text x="' +
          x(j) +
          '" y="94" text-anchor="' +
          (j === 0 ? 'start' : j === sets[0].length - 1 ? 'end' : 'middle') +
          '" fill="#a6a5a2" font-size="11">' +
          l +
          '</text>',
      )
      .join('') +
    '</svg>'
  );
}
function render() {
  const years = historic(),
    max = last(),
    i = frame,
    cityView = scope === 'city';
  const vals = valueSeries(),
    value = projection ? (cityView ? projection.values : projection.areas)[area()] : vals[i],
    live = liveSeries();
  const normals = years ? normalAt(cityView ? 'normal' : 'areaNormal', i) : null;
  const normal = normals ? normals[area()] : null;
  const delta = projection
    ? (cityView ? projection.diffs : projection.areaDiffs)[area()]
    : value - (years ? normal : live[i]);
  $('#location').textContent = label();
  $('#source').textContent = cityView
    ? data.places[city].province +
      ' · ' +
      data.regions[region()] +
      ' · ' +
      Math.round(data.elev[city]) +
      ' m'
    : scope === 'country'
      ? 'Media nacional por superficie'
      : 'Media regional por superficie';
  $('#temperature').innerHTML =
    fix(value) + ' <i>°C</i><small style="color:' + tint(value) + '">' + thermal(value) + '</small>';
  if (projection) $('#source').textContent = 'Transformer · ' + targetDate();
  $('#projected').hidden = !projection;
  $('#projected').textContent = 'Pronóstico · ' + targetDate() + '  ×';
  $('#delta').innerHTML =
    '<span class="' +
    (delta >= 0 ? 'warm' : 'cold') +
    '">' +
    signed(delta, 2) +
    ' °C</span><small>' +
    (years ? 'vs. 1991–2020' : 'en una hora') +
    '</small>';
  const rows = [years ? vals : vals.slice(0, 25)];
  if (reference != null) rows.push(data.values.slice(0, max + 1).map((r) => r[reference]));
  const labels = years
    ? [0, Math.round(max / 3), Math.round((2 * max) / 3), max].map((k) => [k, data.years[k]])
    : [0, 6, 12, 18, 24].map((k) => [k, time(k).slice(0, 2) + ' h']);
  $('#chart').innerHTML = chart(rows, i, labels, false, period === 14 ? null : normal);
  $('#evolution').textContent = years ? 'Evolución térmica' : 'Últimas 24 horas';
  $('#extent').textContent = years ? data.years[0] + ' – ' + data.years[max] : 'Aire a 2 m';
  $('#summary').innerHTML =
    '<span>Mín. <b>' +
    temp(Math.min(...rows[0])) +
    '</b></span><span>Máx. <b>' +
    temp(Math.max(...rows[0])) +
    '</b></span>';
  $('#comparison').hidden = reference == null;
  if (reference != null)
    $('#comparison').innerHTML =
      '<span class="cold">' +
      data.cities[reference] +
      ' · ' +
      temp(readingAt(reference)) +
      '</span> &nbsp; Diferencia ' +
      signed(value - readingAt(reference)) +
      '° &nbsp; <button data-action="compare">Quitar ×</button>';
  $('#climate').hidden = !years;
  if (years) {
    const mean = max / 2,
      trend =
        ((period === 14 ? 120 : 10) * vals.reduce((s, n, k) => s + (k - mean) * n, 0)) /
        vals.reduce((s, n, k) => s + (k - mean) ** 2, 0);
    $('#climate').textContent =
      (period === 14 ? 'Media del mes ' : 'Media 1991–2020 ') +
      fix(normal, 2) +
      ' °C · ' +
      signed(trend, 2) +
      ' °C/década';
  }
  $('#mode .active')?.classList.remove('active');
  $('[data-action="' + (period === 14 ? 'monthly' : years ? 'history' : 'live') + '"]').classList.add(
    'active',
  );
  $$('#scope button').forEach((b) => b.classList.toggle('active', b.dataset.action === scope));
  $('#back').hidden = scope === 'country';
  $('#back').textContent = scope === 'city' ? '← ' + data.regions[region()] : '← Perú';
  $('#back').dataset.action = scope === 'city' ? 'region' : 'country';
  $('#change').textContent = years ? 'Anomalía' : 'Cambio 1 h';
  $('#period').hidden = !years;
  $('#period').value = period;
  $('#slider').max = max;
  $('#slider').value = Math.min(i, max);
  $('#slider').style.background =
    'linear-gradient(to right,#c69977 ' + Math.min(100, (100 * i) / max) + '%,#494748 0)';
  $('#date strong').textContent =
    period === 14 ? data.periods[i] : years ? data.years[i] : time(i) + ' PET';
  $('#date small').textContent = years ? data.caption : date(i);
  $('#trackTitle').textContent =
    period === 14 ? '1981 – 2026' : years ? data.periods[i] : date(0) + ' – ' + date(24);
  const stripKey=[version,period,scope,area()].join();
  if($('#strip').dataset.key!==stripKey){
    $('#strip').dataset.key=stripKey;
    $('#strip').style.background = 'linear-gradient(to right,' + rows[0].map(tint).join(',') + ')';
  }
  $('#slider').setAttribute('aria-valuetext', years ? data.periods[i] : date(i) + ' ' + time(i));
  $('#timeTicks').innerHTML = labels
    .map(([k, t]) => '<span style="left:' + (100 * k) / max + '%">' + t + '</span>')
    .join('');
  $('#latest').textContent = years ? 'Último' : 'Actual';
  $('#credits').textContent =
    (years ? 'NASA POWER · MERRA-2' : 'Open-Meteo · ' + data.coords.length + ' puntos') +
    ' / AWS Terrain Tiles' +
    (cityView
      ? ' / ESA WorldCover 2021 · ' + map.info.km + ' km de lado · Un valor para toda el área edificada.'
      : ' · Estimaciones con ajuste de altitud.');
  legend();
  directory();
  const end = endIndex();
  showNetwork({
    model: trace,
    location: label(),
    monthly: years,
    cutoff: years ? monthLabel(end) : date(i) + ' · ' + time(i),
    dates: Array.from({ length: 13 }, (_, k) => formatAt(end - 11 + k)),
    validation: Array.from({ length: 12 }, (_, k) => formatAt((years ? data.climateEnd : 24) - 11 + k)),
    source: years ? 'NASA POWER' : 'Open-Meteo',
    projected: !!projection,
  });
}
function legend() {
  map.layer = layer;
  $('#cloudToggle').disabled = layer !== 0 || !map.clouds.gl;
  $('#cloudToggle').setAttribute(
    'aria-pressed',
    String(layer === 0 && map.clouds.enabled && map.clouds.density > 0),
  );
  $$('#layer button').forEach((b, j) => b.classList.toggle('active', j === layer));
  $('#legend strong').textContent = [
    'Temperatura',
    historic() ? 'Anomalía 1991–2020' : 'Variación horaria',
    'Altitud',
  ][layer];
  $('#legend small').textContent = layer === 2 ? 'km' : '°C';
  $('#ends').innerHTML = [
    ['Frío', 'Templado', 'Calor'],
    ['Más frío', 'Más cálido'],
    ['Menor altura', 'Mayor altura'],
  ][layer]
    .map((t) => '<span>' + t + '</span>')
    .join('');
  $('#ramp').style.background = 'linear-gradient(to right,' + scales[layer].join(',') + ')';
  $('#ticks').innerHTML = stops[layer]
    .map((v) => '<span>' + (layer === 1 && historic() ? v / 2 : v) + '</span>')
    .join('');
  $('#lineText').textContent = [
    'Isotermas cada 5 °C',
    historic() ? 'Líneas cada 1 °C' : 'Líneas cada 2 °C',
    'Curvas cada 1.000 m',
  ][layer];
  map.invalidate();
}
const normalized = (s) =>
  s
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '');
function match(p, term) {
  return normalized([p.name, p.province, p.district, p.code, data.regions[p.region]].join(' ')).includes(
    term,
  );
}
const sorted = (a, b) => a.name.localeCompare(b.name, 'es');
function cityRow(p, j) {
  return `<button data-city="${j}" class="${scope === 'city' && j === city ? 'current' : ''}">
   <span>${p.name}<small>${p.district !== p.name ? p.district + ' · ' : ''}${p.province} · ${data.regions[p.region]}</small></span>
   <strong style="color:${tint(readingAt(j))}">${temp(readingAt(j))}</strong></button>`;
}
function directory() {
  const term = normalized($('#filter').value),
    country = scope === 'country';
  const box = $('#nearby'),
    prov = $('#province');
  const local = data.places.map((p, j) => ({ ...p, j })).filter((p) => country || p.region === region());
  const provinces = [...new Set(local.map((p) => p.province))].sort((a, b) => a.localeCompare(b, 'es'));
  prov.hidden = country || provinces.length < 2;
  if (!country && prov.dataset.region !== String(region())) {
    prov.innerHTML =
      '<option value="">Todas las provincias</option>' +
      provinces.map((name) => `<option>${name}</option>`).join('');
    prov.dataset.region = String(region());
  }
  const regions = country
    ? data.regions.map((name, j) => ({ name, j })).filter((p) => normalized(p.name).includes(term))
    : [];
  const items =
    country && !term
      ? []
      : local
          .filter((p) => (country || !prov.value || prov.value === p.province) && match(p, term))
          .sort(sorted);
  $('#dirTitle').textContent = country && !term ? '25 regiones' : items.length + ' localidades';
  const areaTemps = projection ? projection.areas : data.areas[frame];
  const counts = data.regions.map((_, i) => data.places.filter((p) => p.region === i).length);
  const order = (a, b) => Number(b.j === 20) - Number(a.j === 20) || sorted(a, b);
  box.innerHTML =
    regions
      .sort(order)
      .map(
        ({ name, j }) => `<button data-region="${j}">
    <span>${name}<small>${counts[j]} ${counts[j] === 1 ? 'localidad' : 'localidades'}</small></span>
    <strong style="color:${tint(areaTemps[j])}">${temp(areaTemps[j])}</strong></button>`,
      )
      .join('') + items.map((p) => cityRow(p, p.j)).join('') ||
    '<p class="muted">Sin resultados para este filtro.</p>';
}
function list() {
  const term = normalized($('#search').value),
    order = Number($('#sort').value),
    regionId = Number($('#regionFilter').value);
  const items = data.places
    .map((p, j) => ({ ...p, j }))
    .filter((p) => (regionId === -1 || p.region === regionId) && match(p, term));
  items.sort((a, b) => (order ? order * (readingAt(a.j) - readingAt(b.j)) : sorted(a, b)));

  $('#listTitle').textContent = choosing ? 'Comparar con…' : items.length + ' localidades';
  $('[data-action=whole]').hidden = choosing || regionId < 0;
  $('#rows').innerHTML =
    items
      .map(
        (p) => `<button data-city="${p.j}"><span>${p.name}
    <small>${p.kind}${p.district !== p.name ? ' · ' + p.district : ''}</small></span><small>${p.province} · ${data.regions[p.region]}</small>
    <strong style="color:${tint(readingAt(p.j))}">${temp(readingAt(p.j))}</strong></button>`,
      )
      .join('') || 'Sin resultados';
}
function openList(compare) {
  stop();
  choosing = compare;
  $('#search').value = '';
  $('#regionFilter').innerHTML =
    '<option value="-1">Todo el Perú</option>' +
    data.regions.map((n, i) => `<option value="${i}">${n}</option>`).join('');
  $('#regionFilter').value = scope === 'country' || compare ? -1 : region();
  list();
  $('#cities').showModal();
  $('#search').focus();
}
function download(url, ext) {
  const a = document.createElement('a');
  a.href = url;
  a.download =
    'Atlas-' +
    label() +
    '-' +
    (historic() ? data.years[frame] : hour(frame).toISOString().slice(0, 13)) +
    '.' +
    ext;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
function save() {
  const c = document.createElement('canvas'),
    gl = map.canvas;
  c.width = gl.width;
  c.height = gl.height;
  const ctx = c.getContext('2d');
  map.draw();
  ctx.drawImage(gl, 0, 0);
  if (map.clouds.visible) ctx.drawImage($('#vapor'), 0, 0);
  ctx.drawImage($('#labels'), 0, 0);
  ctx.fillStyle = '#151516';
  ctx.fillRect(0, 0, c.width, 46);
  ctx.fillStyle = '#edeae5';
  ctx.font = '17px Segoe UI';
  ctx.fillText(
    label() +
      '   /   ' +
      $('#legend strong').textContent +
      '   /   ' +
      (projection
        ? 'Transformer · ' + targetDate()
        : historic()
          ? data.periods[frame]
          : date(frame) + ' ' + time(frame) + ' PET'),
    15,
    29,
  );
  const x = 18,
    y = c.height - 58;
  ctx.fillStyle = '#151516';
  ctx.fillRect(x - 8, y - 10, 254, 63);
  scales[layer].forEach((color, j) => {
    ctx.fillStyle = color;
    ctx.fillRect(x + j * 34, y, 34, 7);
    ctx.fillStyle = '#eee';
    ctx.font = '12px Segoe UI';
    ctx.fillText($('#ticks').children[j].textContent, x + j * 34, y + 23);
  });
  ctx.fillText($('#legend strong').textContent + ' · ' + $('#legend small').textContent, x, y + 42);
  c.toBlob((blob) => download(URL.createObjectURL(blob), 'png'));
}
function csv() {
  const table = projection
    ? [
        [
          'Pronóstico',
          'Localidad',
          'Región',
          'Ubigeo',
          'Temperatura °C',
          historic() ? 'Anomalía °C' : 'Cambio °C',
        ],
        ...data.places.map((p, j) => [
          targetDate(),
          p.name,
          data.regions[p.region],
          p.code,
          readingAt(j),
          change(j),
        ]),
      ]
    : historic()
      ? [
          [
            'Periodo',
            'Perú',
            ...data.regions.map((n) => n + ' (región)'),
            ...data.places.map((p) => p.name + ' (' + p.code + ')'),
          ],
          ...data.periods.map((p, i) => [
            p,
            data.areas[i][25],
            ...data.areas[i].slice(0, 25),
            ...data.values[i].slice(0, data.places.length),
          ]),
        ]
      : [
          [
            'Fecha PET',
            'Fuente',
            'Punto',
            'Latitud',
            'Longitud',
            'Altitud m',
            'Temperatura °C',
            'Cambio 1 h °C',
          ],
          ...data.coords.map(([lat, lon], j) => [
            date(frame) + ' ' + time(frame),
            'Open-Meteo',
            data.cities[j] || j + 1,
            lat,
            lon,
            data.elev[j],
            data.values[frame][j],
            change(j),
          ]),
        ];
  const text = table
    .map((r) => r.map((n) => (typeof n === 'number' ? +n.toFixed(4) : n)).join(';'))
    .join('\r\n');
  download(URL.createObjectURL(new Blob(['\ufeff' + text], { type: 'text/csv' })), 'csv');
}
async function status() {
  const s = await get('/status', true);
  offline = s.offline;
  $('#status').textContent = s.busy ? 'Actualizando…' : s.offline ? 'Sin conexión' : s.source;
  if (version && s.version !== version) await load({ force: true });
  if (s.busy) setTimeout(() => status().catch(() => notice('Servidor local desconectado')), 3000);
}
function action(cmd) {
  const cam = map.camera;
  switch (cmd) {
    case 'live':
    case 'history':
    case 'monthly':
      stop();
      load({
        period: cmd === 'live' ? -1 : cmd === 'monthly' ? 14 : 0,
        forecast: false,
        frame: cmd === 'live' ? 24 : Number.MAX_SAFE_INTEGER,
      });
      break;
    case 'whole':
      setScope('region', Number($('#regionFilter').value));
      break;
    case 'prev':
      step(frame - 1);
      break;
    case 'next':
      step(frame + 1);
      break;
    case 'firstWindow':
      stop();
      load({period:14,frame:11,forecast:false});
      break;
    case 'clouds':
      if (!map.clouds.density) {
        $('#density').value = 68;
        $('#density').oninput();
        map.clouds.enabled = true;
      } else map.clouds.enabled = !map.clouds.enabled;
      legend();
      break;
    case 'expand': {
      const open = document.body.classList.toggle('expanded');
      $('#expand').textContent = open ? 'Reducir ↙' : 'Ampliar ↗';
      $('#method').open = open;
      break;
    }
    case 'city':
    case 'region':
    case 'country':
      setScope(cmd);
      break;
    case 'pan':
    case 'rotate':
      map.rotate = cmd === 'rotate';
      for (const k of ['pan', 'rotate'])
        $('[data-action="' + k + '"]').classList.toggle('active', cmd === k);
      break;
    case 'home':
      cam.reset();
      map.invalidate();
      break;
    case 'north':
      cam.goal.turn = Math.round(cam.goal.turn / (2 * Math.PI)) * 2 * Math.PI;
      map.invalidate();
      break;
    case 'plus':
    case 'minus':
      cam.zoomAt(cam.width / 2, cam.height / 2, cmd === 'plus' ? 1.33 : 1 / 1.33);
      map.invalidate();
      break;
    case 'list':
      openList(false);
      break;
    case 'compare':
      if (reference != null) {
        reference = null;
        render();
      } else openList(true);
      break;
    case 'close':
      $('dialog[open]')?.close();
      break;
    case 'settings':
      $('#settings').hidden = !$('#settings').hidden;
      break;
    case 'full':
      document.body.classList.toggle('full');
      break;
    case 'help':
      $('#help').showModal();
      break;
    case 'play':
      if (playing) stop();
      else {
        playing = true;
        $('#play').innerHTML = icon('pause');
        $('#play').setAttribute('aria-label', 'Pausar');
        play();
      }
      break;
    case 'latest':
      stop();
      load({ frame: last(), forecast: false });
      break;
    case 'forecast':
      stop();
      layer = 0;
      load({ forecast: !projection });
      break;
    case 'csv':
      csv();
      break;
    case 'save':
      save();
      break;
    case 'refresh':
      if (offline) {
        notice('Iniciaste en modo sin conexión.');
        break;
      }
      fetch('/refresh', { method: 'POST' })
        .then(status)
        .catch(() => notice('No se pudo actualizar'));
      break;
  }
}
document.addEventListener('click', (e) => {
  if (!data) return;
  const b = e.target.closest('button');
  if (!e.target.closest('#settings,[data-action=settings]')) $('#settings').hidden = true;
  if (!b) return;
  if (b.dataset.action) action(b.dataset.action);
  if (b.dataset.layer != null) {
    layer = Number(b.dataset.layer);
    legend();
  }
  if (b.dataset.region != null) setScope('region', Number(b.dataset.region));
  if (b.dataset.city != null) {
    const j = Number(b.dataset.city);
    if (choosing && $('#cities').open) {
      reference = j;
      $('#cities').close();
      render();
    } else setScope('city', j);
  }
});
$('#sort').onchange = $('#regionFilter').onchange = $('#search').oninput = list;
$('#filter').oninput = $('#province').onchange = () => {
  if (data) {
    directory();
    map.invalidate();
    $('#nearby').scrollTop = 0;
  }
};
$('#density').oninput = () => {
  map.clouds.density = Number($('#density').value) / 100;
  map.clouds.enabled = map.clouds.density > 0;
  $('#densityText').textContent = $('#density').value + ' %';
  legend();
};
$('#moving').onchange = (e) => {
  map.clouds.moving = e.target.checked;
  map.invalidate();
};
let scrub;
$('#slider').oninput = (e) => {
  if(!data)return;
  stop();
  const i = Number(e.target.value);
  // Evita calcular cientos de mallas intermedias al arrastrar sobre varias décadas.
  ++sequence;
  scrub=setTimeout(()=>step(i),55);
};
const indexAt = (e) => {
  const r=e.currentTarget.getBoundingClientRect();
  return Math.max(0,Math.min(last(),Math.round(last()*(e.clientX-r.left)/r.width)));
};
$('#strip').onclick = e=>{if(data)step(indexAt(e));};
for(const el of [$('#slider'),$('#strip')]){
  el.onpointermove=e=>{
    if(!data)return;
    const i=indexAt(e);
    const preview=$('#seekPreview');
    preview.textContent=(historic()?data.periods[i]:date(i)+' · '+time(i))+'  ·  '+temp(valueSeries()[i])+'C';
    preview.hidden=false;
    preview.style.left='clamp(15%, '+(100*i/last())+'%, 85%)';
  };
  el.onpointerleave=()=>$('#seekPreview').hidden=true;
}
$('#period').onchange = (e) => {
  stop();
  const p = Number(e.target.value);
  const end = endIndex();
  load({
    period: p,
    forecast: false,
    frame: p === 14 ? end : p === 0 ? Math.floor(end / 12) - 1 : Math.floor(end / 12),
  });
};
$('#chart').onclick = (e) => {
  if (!data) return;
  step(indexAt(e));
};
$('#chart').onpointermove = (e) => {
  if (!data) return;
  const idx=indexAt(e);
  $('#chart').title =
    (historic() ? data.periods[idx] : time(idx)) + ' · ' + temp(valueSeries()[idx]) + 'C';
};
$('#relief').oninput = (e) => {
  map.relief = e.target.value / 100;
  $('#reliefText').textContent = e.target.value + ' %';
  map.invalidate();
};
for (const id of ['lines', 'borders', 'tags', 'points'])
  $('#' + id).onchange = (e) => {
    map[id] = e.target.checked;
    map.invalidate();
  };
document.addEventListener('keydown', (e) => {
  if (
    !data ||
    $('dialog[open]') ||
    (e.target.matches('select,input') && e.key !== 'Escape') ||
    (e.target.matches('button') && e.code === 'Space')
  )
    return;
  if (e.code === 'Space') {
    e.preventDefault();
    action('play');
  }
  if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
    e.preventDefault();
    step(frame + (e.key === 'ArrowRight' ? 1 : -1));
  }
  if (['1', '2', '3'].includes(e.key)) {
    layer = Number(e.key) - 1;
    legend();
  }
  if (e.key.toLowerCase() === 'f') action('full');
  if (e.key.toLowerCase() === 'r') action('home');
  if (e.key === 'Escape') {
    document.body.classList.remove('full');
    if (document.body.classList.contains('expanded')) action('expand');
    $('#settings').hidden = true;
  }
});
async function start() {
  map = new Relief($('#gl'), paint, click, hover);
  $('#moving').checked = map.clouds.moving;
  $('#gl').addEventListener('webglcontextrestored', () => location.reload());
  await Promise.all([get('/context').then((buf) => map.context(buf)), load()]);
  await status();
  setInterval(() => status().catch(() => notice('Reabre run.bat para actualizar los datos.')), 60000);
}
start().catch((err) => {
  $('#loading').hidden = false;
  $('#loading').textContent = err.message;
  console.error(err);
});

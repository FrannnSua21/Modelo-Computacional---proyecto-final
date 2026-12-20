// El navegador representa los pesos devueltos por la inferencia para este lugar y fecha.
const $ = (s) => document.querySelector(s);
const num = (v, d = 1) => v.toFixed(d).replace('.', ',').replace('-', '−');
const signed = (v) => (v > 0 ? '+' : '') + num(v, 2);
const degree = (v) => num(v) + ' °C';
const title = (n, name, extra = '') =>
  `<div class="stage"><b>0${n}</b><strong>${name}</strong><small>${extra}</small></div>`;
const compact = (n) => n.toLocaleString('es-PE');
function graph(lines, labels) {
  const all = lines.flat(),
    min = Math.min(...all),
    range = Math.max(0.001, Math.max(...all) - min);
  const y = (v) => (51 - (44 * (v - min)) / range).toFixed(2);
  const curve = (arr) => arr.map((v, i) => (i ? 'L' : 'M') + (14 + 28 * i) + ' ' + y(v)).join(' ');
  return `<div class="profile"><svg viewBox="0 0 336 60" preserveAspectRatio="none" aria-hidden="true">
    ${[8, 30, 52].map((y) => `<path d="M14 ${y}H322" stroke="#373635"/>`).join('')}
    <path fill="#c6926c" opacity=".09" d="${curve(lines[0])}V56H14Z"/>
    ${lines
      .map(
        (arr, k) => `<g stroke="${k ? '#94b6d4' : '#dea47b'}" fill="${k ? '#94b6d4' : '#dea47b'}">
      <path d="${curve(arr)}" fill="none" stroke-width="1.9" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>
      ${arr.map((v, i) => `<circle cx="${14 + 28 * i}" cy="${y(v)}" r="${lines.length === 1 ? '2.6' : '1.5'}"/>`).join('')}</g>`,
      )
      .join('')}
    </svg><div class="axis">${labels.map((label, i) => `<small>${(i % 2 === 0 && i !== 10) || i === 11 ? label : ''}</small>`).join('')}</div></div>`;
}
function attention(weights, k, labels) {
  const max = Math.max(...weights);
  const color = k ? '144,174,202' : '211,149,103';
  return `<div class="headRow"><b>${k ? 'B' : 'A'}</b>${weights
    .map(
      (w, i) =>
        `<button data-token="${i}" style="background:rgba(${color},${0.085 + (0.86 * w) / max})"
      aria-label="Cabeza ${k ? 'B' : 'A'}, ${labels[i]}, peso ${num(w * 100, 2)} %"></button>`,
    )
    .join('')}</div>`;
}
export function showNetwork({
  model: m,
  location,
  monthly,
  dates,
  validation,
  projected,
  source,
  cutoff,
}) {
  const unit = monthly ? 'meses' : 'horas',
    plus = monthly ? 'mes' : 'h';
  $('#networkLocation').textContent =
    location + ' · ' + (monthly ? 'Modelo mensual' : 'Modelo horario') + ' · ' + cutoff;
  $('#method').hidden = !!m.missing;
  if (m.missing) {
    $('#steps').innerHTML =
      `<p>Faltan ${m.missing} meses para completar las primeras 12 entradas. La serie comienza en enero de 1981.</p>
      <button data-action="firstWindow" class="subtle">Ir a diciembre de 1981 →</button>`;
    return;
  }
  const [a, b] = m.heads,
    last = m.history[11],
    base = m.history[monthly ? 0 : 11];
  const peak = (x) => x.indexOf(Math.max(...x));
  const observed = m.observed;
  const result =
    observed == null
      ? 'Sin dato posterior para comparar'
      : `${source} · ${degree(observed)}  &nbsp; Error ${num(Math.abs(observed - m.prediction), 2)} °C`;
  const axis = dates.slice(0,12).map((d) => (monthly ? d.slice(0, 3) : d.slice(0, 2)));
  $('#steps').innerHTML = `
    <section class="stageBox inputBox">
      ${title(1, 'Secuencia de entrada', `12 ${unit} · ${source}`)}
      <div class="row opening"><span>${dates[0]} → ${dates[11]}</span><strong>${degree(last)}</strong></div>
      ${graph([m.history], axis)}
    </section>
    <section class="stageBox focusBox">
      ${title(2, 'Atención', '2 cabezas × 12 pasos')}
      <div class="heads" title="Cada columna corresponde a una entrada. Pasa el puntero para ver sus dos pesos.">${attention(a, 0, dates)}${attention(b, 1, dates)}</div>
      <div id="inspection"></div>
    </section>
    <section class="outputBox">
      ${title(3, 'Pronóstico +1 ' + plus, dates[12])}
      <div class="row projectedValue"><strong>${num(m.prediction)} <i>°C</i></strong>
        <button data-action="forecast" aria-pressed="${projected}">${projected ? 'Volver a datos' : 'Ver en mapa →'}</button></div>
      <div class="math">${num(base, 2)} ${signed(m.prediction - base)} ≈ ${num(m.prediction, 2)} °C <span>· ${monthly ? 'Base interanual' : 'Base horaria'}</span></div>
      <div class="check">${m.training ? '<b>En entrenamiento</b> · ' : ''}${result}</div>
    </section>
    <section class="stageBox validation">
      ${title(4, 'Validación local', `Últimas 12 ${unit}`)}
      <div class="row keys"><span><i></i>Transformer</span><span><i></i>${source}</span><b>MAE ${num(m.mae, 2)} °C</b></div>
      ${graph(
        [m.predictions, m.actual],
        validation.map((d) => (monthly ? d.slice(0, 3) : d.slice(0, 2))),
      )}
      <small>${validation[0]} – ${validation.at(-1)} · Base ${num(m.base, 2)} °C</small>
    </section>`;
  const info = $('#inspection');
  const dots = [...document.querySelectorAll('.inputBox circle')];
  const tip = () =>
    (info.innerHTML = `Peso máximo &nbsp; <b class="warm">A</b> ${dates[peak(a)]} · ${num(Math.max(...a) * 100)} % &nbsp; <b class="cold">B</b> ${dates[peak(b)]} · ${num(Math.max(...b) * 100)} %`);
  const inspect = (e) => {
    const id = e.target.dataset.token;
    if (id == null) return;
    dots.forEach((dot,k)=>dot.classList.toggle('selected',k===Number(id)));
    info.innerHTML = `${dates[id]} · ${degree(m.history[id])} &nbsp; <b class="warm">A</b> ${num(a[id] * 100, 2)} % &nbsp; <b class="cold">B</b> ${num(b[id] * 100, 2)} %`;
    document
      .querySelectorAll('.heads button')
      .forEach((el) => el.classList.toggle('linked', el.dataset.token === id));
  };
  const heads = $('.heads');
  heads.onpointerover = heads.onfocusin = inspect;
  heads.onpointerleave = heads.onfocusout = () => {
    heads.querySelectorAll('.linked').forEach((el) => el.classList.remove('linked'));
    dots.forEach(dot=>dot.classList.remove('selected'));
    tip();
  };
  tip();
  $('#score').textContent = compact(m.parameters) + ' parámetros';
  $('#methodText').innerHTML = `
   <p><b>Entrada de 12 × 8.</b> Para cada paso se codifican temperatura, diferencia con el cierre, seno y coseno del ciclo, posición, altitud, cambio y sesgo. Se normalizan por su media cuadrática.</p>
   <p><b>Dos cabezas.</b> La consulta del último paso se compara con las doce claves. Cada fila muestra los pesos de softmax(QKᵀ / √4). Suman 100 % por fila. El color se intensifica respecto al máximo de cada cabeza. Los pesos no prueban causalidad.</p>
   <p><b>Salida.</b> Se combinan los valores ponderados, una proyección y una capa densa residual con tanh. La red suma la corrección a ${monthly ? 'la temperatura del mismo mes del año anterior' : 'la última hora disponible'}.</p>
   <p><b>Entrenamiento local.</b> ${compact(m.samples)} ventanas posibles en ${compact(m.points)} ${monthly ? 'nodos de NASA POWER de 1981 a 2000' : 'puntos de Open-Meteo anteriores a las últimas 24 horas'}. Adam realiza ${m.steps} actualizaciones de 128 ventanas con pérdida cuadrática.</p>
   <p><b>Evaluación.</b> El error absoluto medio (MAE) se mide a un paso sobre los últimos 12 objetivos reservados. El modelo obtuvo ${num(m.globalMae, 2)} °C en todos los puntos. En ${location} obtuvo ${num(m.mae, 2)} °C frente a ${num(m.base, 2)} °C de la base ${monthly ? 'interanual' : 'de persistencia'}.</p>
   <p>${monthly ? 'La fecha de cierre fija los doce meses de entrada, incluso en la vista anual. Antes de 2001 se indica si el objetivo se usó en entrenamiento. La red no crea el archivo histórico.' : 'Cada pronóstico utiliza los datos anteriores al objetivo.'} Para las superficies se agregan pesos y predicciones por área. Las localidades usan ${monthly ? 'interpolación de cuatro nodos y corrección de altura' : 'su punto de consulta'}.</p>`;
}

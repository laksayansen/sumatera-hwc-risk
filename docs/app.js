{
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const SP = {tiger: ['Tiger', '--tiger'], elephant: ['Elephant', '--elephant'], sun_bear: ['Sun bear', '--bear'], crocodile: ['Crocodile', '--croc']};
const TYPES = {animal_harmed: 'Animal hurt or killed', incursion_response: 'Animal driven off or caught', human_attack: 'Person attacked', livestock: 'Livestock attacked', property_damage: 'Property damaged', crop_damage: 'Crops damaged'};
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const calm = matchMedia('(prefers-reduced-motion:reduce)');
const FULL = [0, 0, 1000, 872], BKL = [395, 580, 262, 228.5];
// Darker means more events or a higher rank.
const COUNT = [[1, '1', '#ffe0b8'], [3, '2 to 3', '#f9b083'], [6, '4 to 6', '#ec6b4b'], [9, '7 to 9', '#c92f33'], [99, '10 or more', '#9a132b']];
const RANK = [[10, 'Top 10', '#9a132b'], [20, '11 to 20', '#c92f33'], [50, '21 to 50', '#ec6b4b'], [100, '51 to 100', '#f9b083'], [151, 'Below 100', '#ffe0b8']];
const pick = (scale, n) => scale.find(s => n <= s[0])[2];
const month = (d, k) => new Date(d + 'T12:00').toLocaleDateString('en-GB', k === 'month' ? {month: 'long', year: 'numeric'} : {day: 'numeric', month: 'long', year: 'numeric'});
const qname = q => ['January to March', 'April to June', 'July to September', 'October to December'][q[5] - 1] + ' ' + q.slice(0, 4);
let D, view = 'e', q = 0, species = '', sel = 0, box = FULL.slice(), zoomed = false;

// Static charts
const bars = (rows, max, f) => rows.map(([n, v, c]) => `<div class="b"><span>${n}</span><i class="${c}" style="width:${v / max * 100}%"></i><b>${f(v)}</b></div>`).join('');
const pct = v => v + '%';
$('caught').innerHTML = [['Watching 10 regencies each quarter', 30, 15, 7], ['Watching 20 regencies each quarter', 53, 42, 13]]
  .map(([t, a, m, r]) => `<div><p>${t}</p>${bars([['Past conflict', a, 'a'], ['Model', m, 'm'], ['Random', r, '']], 60, pct)}</div>`).join('');
$('transfer').innerHTML = '<div>' + bars([['Model, seen', .169, 'm'], ['Past conflict', .148, 'a'], ['Regency size', .125, ''], ['Model, unseen', .119, 'm']], .19, v => v.toFixed(2)) + '</div><p style="font-weight:400">Held out from training, the model did no better than ranking regencies by size.</p>';
$('audit').innerHTML = Array.from({length: 40}, (_, i) => `<i${i > 37 ? ' class="x"' : ''}></i>`).join('');

function animals() {
  const years = Array.from({length: 11}, (_, i) => 2015 + i);
  $('kinds').innerHTML = Object.entries(SP).map(([k, [n, c]]) => {
    const e = D.events.filter(x => x.s === k);
    return `<div class="kind"><div><strong>${e.length}</strong><h3>${n}</h3></div><div class="years">` + years.map(y => {
      const m = e.filter(x => +x.d.slice(0, 4) === y).length;
      return `<div role="img" aria-label="${y}, ${m}" title="${y}: ${m}">${`<i style="background:var(${c})"></i>`.repeat(m)}</div>`;
    }).join('') + '</div></div>';
  }).join('') + `<div class="kind axis"><div></div><div class="years">${years.map(y => `<span>${innerWidth < 760 ? '’' + String(y).slice(2) : y}</span>`).join('')}</div></div>`;
  const t = Object.keys(TYPES).map(k => [TYPES[k], D.events.filter(e => e.t.split('|').includes(k)).length]);
  $('types').innerHTML = t.map(([n, v]) => `<div class="row"><span>${n}</span><div><i style="width:${v / 73 * 82}%"></i><b>${v}</b></div></div>`).join('');
}

const shown = () => D.events.filter(e => !species || e.s === species);
function paint() {
  const ev = view === 'e', n = D.regencies.map(() => 0);
  shown().forEach(e => n[e.r]++);
  document.querySelectorAll('#sum path').forEach(p => {
    // Use the stored index: the selected shape is moved to the end, so page order changes.
    const i = +p.dataset.i, r = D.regencies[i];
    p.style.fill = ev ? (n[i] ? pick(COUNT, n[i]) : css('--none')) : view === 'b' && r.z[q] ? css('--none') : pick(RANK, r[view][q]);
    p.classList.toggle('on', i === sel);
    p.firstChild.textContent = `${r.n}, ${r.p}: ` + (ev ? `${n[i]} event${n[i] === 1 ? '' : 's'}` : view === 'b' && r.z[q] ? 'no known history' : `ranked ${Math.round(r[view][q])} of 151`);
  });
  $('sum').append($('p' + sel));
  $('ql').hidden = ev; $('sl').hidden = !ev;
  document.querySelectorAll('[data-v]').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === view));
  const none = view === 'm' ? '' : `<span><i style="background:var(--none);outline:1px solid var(--line)"></i>${ev ? 'None reported' : 'No known history'}</span>`;
  $('legend').innerHTML = (ev ? COUNT : RANK).map(([, t, c]) => `<span><i style="background:${c}"></i>${t}</span>`).join('') + none;
  if (ev) $('say').textContent = `${shown().length} events. Dots are placed at random inside each regency.`;
  else {
    const hit = D.regencies.filter(r => r.y[q]).sort((a, b) => a[view][q] - b[view][q]);
    $('say').textContent = `${qname(D.quarters[q])}. ` + (hit.length ? 'Regencies that went on to report an event: ' + hit.map(r => `${r.n} (${view === 'b' && r.z[q] ? 'no known history' : 'ranked ' + Math.round(r[view][q])})`).join(', ') + '.' : 'No regency reported an event.') + (view === 'm' ? ' This is a relative ranking, not a probability of conflict.' : ' Regencies are ranked by how often they reported conflict before this quarter.');
  }
  who(); wake();
}
function who() {
  const r = D.regencies[sel], e = D.events.filter(x => x.r === sel).reverse(), last = D.quarters.length - 1, k = view === 'e' ? last : q;
  $('who').innerHTML = `<h3>${esc(r.n)}</h3><p>${esc(r.p)}</p><dl><dt>Reported events</dt><dd>${e.length}</dd><dt>Past-conflict rank</dt><dd>${r.z[k] ? 'No history' : Math.round(r.b[k]) + ' of 151'}</dd><dt>Model rank</dt><dd>${Math.round(r.m[k])} of 151</dd><dt>Ranks are for</dt><dd>${D.quarters[k].replace('Q', ' Q')}</dd></dl>` +
    (e.length ? '<ul>' + e.map(x => `<li><b><span class="dot" style="background:var(${SP[x.s][1]})"></span>${SP[x.s][0]}</b><small>${x.k === 'publication' ? 'Reported ' : ''}${month(x.d, x.k)}</small><small>${x.t.split('|').map(t => TYPES[t]).join(', ')}</small>${x.u.map((u, i) => `<a href="${esc(u)}">Article${x.u.length > 1 ? ' ' + (i + 1) : ''}</a>`).join('')}</li>`).join('') + '</ul>' : '<p>No events reported here from 2015 to 2025. That can mean no conflict, or no coverage.</p>');
  $('who').scrollTop = 0; $('regency').value = sel;
}
function zoomTo(to) {
  const from = box.slice(), t0 = performance.now(), T = calm.matches ? 1 : 700;
  const step = t => {
    const k = Math.min(1, (t - t0) / T), s = k * k * (3 - 2 * k);
    box = from.map((v, i) => v + (to[i] - v) * s);
    $('sum').setAttribute('viewBox', box.join(' ')); wake();
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

// Fireflies: one per event. They drift over the painting, then settle on the map as it scrolls into view.
const cv = $('embers'), cx = cv.getContext('2d');
let P = [], running = false, W = 0, H = 0;
const glow = document.createElement('canvas'); glow.width = glow.height = 48;
{ const g = glow.getContext('2d'), a = g.createRadialGradient(24, 24, 0, 24, 24, 24); a.addColorStop(0, 'rgba(252,255,214,1)'); a.addColorStop(.16, 'rgba(214,240,108,.95)'); a.addColorStop(.4, 'rgba(160,220,90,.2)'); a.addColorStop(1, 'rgba(120,200,90,0)'); g.fillStyle = a; g.fillRect(0, 0, 48, 48); }
function size() { const r = Math.min(devicePixelRatio || 1, 2); W = innerWidth; H = innerHeight; cv.width = W * r; cv.height = H * r; cx.setTransform(r, 0, 0, r, 0, 0); wake(); }
const rnd = i => { const v = Math.sin(i * 127.1 + 11.7) * 43758.5453; return v - Math.floor(v); };
function frame(t) {
  cx.clearRect(0, 0, W, H);
  const hero = $('top').getBoundingClientRect(), m = $('sum').getBoundingClientRect(), s = calm.matches ? 0 : t / 1000;
  const raw = (H * .95 - m.top) / (Math.min(H, m.height) * .75), on = m.bottom > 0;
  const k0 = m.width / box[2], q0 = D && D.quarters[q];
  if (on && D) for (const p of P) {
    const e = p.e, k = calm.matches ? (raw > .5 ? 1 : 0) : Math.max(0, Math.min(1, raw * 1.5 - p.a * .5)), f = k * k * (3 - 2 * k);
    const life = (p.b + s * p.v) % 1;
    const hx = (p.c + .03 * Math.sin(s * .4 + p.a * 40)) * W, hy = hero.top + hero.height * (1.02 - life * 1.04);
    const mx = m.left + (e.x - box[0]) * k0, my = m.top + (e.y - box[1]) * k0;
    const x = hx + (mx - hx) * f, y = hy + (my - hy) * f;
    if (f > .98 && (mx < m.left || mx > m.right || my < m.top || my > m.bottom)) continue;
    const vis = view === 'e' ? !species || e.s === species : e.q === q0;
    const a = (1 - f) * Math.sin(Math.PI * life) + f * (vis ? 1 : 0);
    if (a < .02 || y < -20 || y > H + 20) continue;
    if (f < .97) { const z = 7 + p.d * 24 * (1 - f * .5); cx.globalAlpha = a * (.62 + .38 * Math.sin(s * 1.6 + p.a * 60)); cx.drawImage(glow, x - z / 2, y - z / 2, z, z); }
    else { cx.globalAlpha = a; cx.beginPath(); cx.arc(x, y, W < 640 ? 2 : 2.9, 0, 7); cx.fillStyle = '#ffffff'; cx.fill(); cx.lineWidth = 1.5; cx.strokeStyle = '#06251e'; cx.stroke(); }
  }
  cx.globalAlpha = 1;
  if (on && raw < 1.4 && !calm.matches && !document.hidden) requestAnimationFrame(frame); else running = false;
}
function wake() { if (!running) { running = true; requestAnimationFrame(frame); } }
addEventListener('scroll', wake, {passive: true}); addEventListener('resize', size); document.addEventListener('visibilitychange', wake);

fetch('data.json').then(r => { if (!r.ok) throw r.status; return r.json(); }).then(d => {
  D = d;
  D.events.forEach(e => e.q = e.d.slice(0, 4) + 'Q' + Math.ceil(e.d.slice(5, 7) / 3));
  P = D.events.map((e, i) => ({e, a: rnd(i), b: rnd(i + 500), c: rnd(i + 900), d: rnd(i + 1300) ** 3, v: .012 + rnd(i + 1700) * .02}));
  $('sum').innerHTML = D.regencies.map((r, i) => `<path id="p${i}" data-i="${i}" d="${esc(r.d)}"><title></title></path>`).join('');
  $('quarter').innerHTML = D.quarters.map((x, i) => `<option value="${i}">${qname(x)}</option>`).join('');
  const by = {}; D.regencies.forEach((r, i) => (by[r.p] ||= []).push([r.n, i]));
  $('regency').innerHTML = Object.keys(by).sort().map(p => `<optgroup label="${esc(p)}">${by[p].sort((a, b) => a[0] < b[0] ? -1 : 1).map(([n, i]) => `<option value="${i}">${esc(n)}</option>`).join('')}</optgroup>`).join('');
  sel = D.regencies.findIndex(r => r.n === 'Seluma');
  animals(); size(); paint();
  $('sum').onclick = e => { const p = e.target.closest('path'); if (p) { sel = +p.dataset.i; paint(); } };
  document.querySelectorAll('[data-v]').forEach(b => b.onclick = () => { view = b.dataset.v; paint(); });
  $('quarter').onchange = e => { q = +e.target.value; paint(); };
  $('species').onchange = e => { species = e.target.value; paint(); };
  $('regency').onchange = e => { sel = +e.target.value; paint(); };
  $('zoom').onclick = () => { zoomed = !zoomed; $('zoom').setAttribute('aria-pressed', zoomed); $('zoom').textContent = zoomed ? 'Show all of Sumatra' : 'Zoom to Bengkulu'; zoomTo(zoomed ? BKL : FULL); };
}).catch(() => { $('say').textContent = 'The map data did not load. Refresh the page to try again.'; });
}

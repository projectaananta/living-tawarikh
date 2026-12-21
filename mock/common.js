
// shared helpers for layout mockups
export async function load(){
  const D = await (await fetch(new URL('../timeline-data.json?v=m3', import.meta.url))).json();
  const eras = D.eras.map((er, i) => {
    const name = er.text.headline;
    const evs = D.events.filter(e => e.group === name);
    const cover = evs.find(e => e.tier === 'major' && e.media && e.media.tip) || evs.find(e => e.media && e.media.tip);
    return { i, name, short: name.replace(/\s*\(.*\)/, ''), from: er.start_date.year, to: er.end_date.year, desc: er.description || '', evs, cover };
  });
  return { D, eras };
}
export const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;' }[c]));
export const img = e => (e.media && (e.media.tip || e.media.thumb || e.media.url)) || '';
export const big = e => (e.media && (e.media.url || e.media.tip)) || '';
export const place = e => [e.location && e.location.place, e.display_date].filter(Boolean).join(', ');
// a flat 2D helix: plates along an axis, two strands, depth shaded
export function helix(ctx, o){
  const { x0, y0, len, vertical, amp, freq, phase, hot = -1, hotR = 26, col = [124,192,255], dim = 1 } = o;
  for (let t = 0; t < len; t += 3.4){
    for (let s = 0; s < 2; s++){
      const ph = t * freq + phase + s * Math.PI, sn = Math.sin(ph), z = (Math.cos(ph) + 1) / 2;
      const off = amp * sn, near = hot >= 0 ? Math.max(0, 1 - Math.abs(t - hot) / hotR) : 0;
      const c = near ? [Math.round(col[0] + (255 - col[0]) * near), Math.round(col[1] + (107 - col[1]) * near), Math.round(col[2] + (94 - col[2]) * near)] : col;
      ctx.fillStyle = 'rgba(' + c.join(',') + ',' + ((.18 + .72 * z) * dim).toFixed(3) + ')';
      const w = 2.6, h = (3 + 6 * z) * (1 + near * .6);
      if (vertical) ctx.fillRect(x0 + off - h / 2, y0 + t, h, w); else ctx.fillRect(x0 + t, y0 + off - h / 2, w, h);
    }
  }
}
export function fit(cv){
  const r = cv.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, 2);
  cv.width = r.width * d; cv.height = r.height * d; const ctx = cv.getContext('2d'); ctx.setTransform(d, 0, 0, d, 0, 0); return [ctx, r.width, r.height];
}

export function bigTag(e, cls = 'contain'){
  const m = e.media || {}, chain = [m.url, m.fallback, m.tip].filter(Boolean);
  if (!chain.length) return '';
  return '<img class="' + cls + '" src="' + esc(chain[0]) + '" data-c="' + esc(chain.slice(1).join('|')) + '" alt="" onerror="var c=this.dataset.c.split(\'|\').filter(Boolean);if(c.length){this.src=c.shift();this.dataset.c=c.join(\'|\')}else{this.remove()}">';
}

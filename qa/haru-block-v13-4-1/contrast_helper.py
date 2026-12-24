# -*- coding: utf-8 -*-
"""공통 대비(contrast) 실측 JS — 보이는 텍스트 요소별 전경/배경 색과 WCAG 비율.
배경이 그라디언트(color-mix 포함)면 계산된 모든 색 정지점을 후보로 보아 '가장 나쁜' 대비를 돌려준다."""
AUDIT_JS = r"""() => {
  const parse = s => { const m = String(s).match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(x => parseFloat(x)); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const parseAll = s => {
    const out = [];
    let m; const re = /rgba?\(([^)]+)\)/g;
    while ((m = re.exec(String(s)))) { const p = m[1].split(',').map(x => parseFloat(x)); if (p.length >= 3 && !isNaN(p[0])) out.push({ r: p[0], g: p[1], b: p[2] }); }
    const re2 = /color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)/g;
    while ((m = re2.exec(String(s)))) out.push({ r: Math.round(parseFloat(m[1]) * 255), g: Math.round(parseFloat(m[2]) * 255), b: Math.round(parseFloat(m[3]) * 255) });
    return out;
  };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); const hi = Math.max(l1, l2), lo = Math.min(l1, l2); return (hi + 0.05) / (lo + 0.05); };
  // 요소에서 위로 올라가며 '실제로 보이는' 배경 후보 목록을 구한다
  const bgStopsOf = el => {
    let e = el;
    while (e && e.nodeType === 1) {
      const cs = getComputedStyle(e);
      const c = parse(cs.backgroundColor);
      const stops = [];
      if (cs.backgroundImage && cs.backgroundImage !== 'none') stops.push(...parseAll(cs.backgroundImage));
      if (c && c.a > 0.5) stops.push(c);
      if (stops.length) return stops.map(s => `rgb(${Math.round(s.r)}, ${Math.round(s.g)}, ${Math.round(s.b)})`).length ? stops : stops;
      e = e.parentElement;
    }
    return [{ r: 255, g: 255, b: 255 }];
  };
  const out = [];
  const scope = document.querySelector('#modalRoot.open') ? document.querySelector('#modalRoot') : document.body;
  const els = [...scope.querySelectorAll('*')].filter(e => {
    if (['SCRIPT', 'STYLE', 'SVG', 'PATH', 'CIRCLE', 'LINE', 'DEFS', 'G', 'RECT', 'TEXT'].includes(e.tagName)) return false;
    if (e.closest && e.closest('svg')) return false;
    let t = '';
    for (const n of e.childNodes) if (n.nodeType === 3) t += n.textContent;
    if (!t.trim()) return false;
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.5) return false;
    const r = e.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    if (r.bottom < 0 || r.top > innerHeight) return false;
    if (e.closest('[hidden]')) return false;
    return true;
  });
  for (const e of els) {
    const cs = getComputedStyle(e);
    const fg = parse(cs.color);
    if (!fg || fg.a < 0.5) continue;
    const stops = bgStopsOf(e);
    let worst = null, worstBg = null;
    for (const bg of stops) { const cr = ratio(fg, bg); if (worst === null || cr < worst) { worst = cr; worstBg = bg; } }
    const fs = parseFloat(cs.fontSize);
    const fw = parseInt(cs.fontWeight) || 400;
    const large = fs >= 24 || (fs >= 18.66 && fw >= 700);
    const need = large ? 3.0 : 4.5;
    out.push({ tag: e.tagName.toLowerCase(), id: e.id || '', cls: (e.className && e.className.baseVal !== undefined ? e.className.baseVal : e.className || '').toString().slice(0, 40),
      text: (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 30), fg: cs.color, bg: `rgb(${Math.round(worstBg.r)}, ${Math.round(worstBg.g)}, ${Math.round(worstBg.b)})`,
      cr: Math.round(worst * 100) / 100, fs: Math.round(fs * 10) / 10, need, fail: worst < need, nStops: stops.length });
  }
  return out;
}"""

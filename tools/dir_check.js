(lang) => {
  const ARABIC = /[\u0600-\u06ff]/;
  const ISOLATE = /[⁦⁧⁨]/;
  const TOKEN_SOURCE = String.raw`[\w.+-]+@[\w-]+\.[\w.]+|\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){2,}\b|\+\d[\d\s-]{5,}\d|\b[A-Za-z]+[-_/]?\d[\w\-/.]*|\b\d+(?:[ ]\d+)+\b`;
  const TOKENS = new RegExp(TOKEN_SOURCE, 'g');
  const TOKEN = new RegExp(TOKEN_SOURCE);
  const BLOCK = 'p,h1,h2,h3,h4,h5,h6,label,li,td,th,dd,dt,span,div,a,button,.control-label,.help-box,.form-text';
  const want = lang === 'ar' ? 'rtl' : 'ltr';
  const OFFSCREEN = 9000;
  const fails = [];
  const style = (el) => getComputedStyle(el);
  const offscreen = (el) => {
    const r = el.getBoundingClientRect();
    return r.right < -OFFSCREEN || r.left > window.innerWidth + OFFSCREEN;
  };
  const visible = (el) => el.getClientRects().length > 0 && style(el).visibility !== 'hidden' && !offscreen(el);
  const numericFormatter = (el, inline) => el.tagName === 'DIV' && el.attributes.length === 1
    && inline.replace(/[\s;]/g, '').toLowerCase() === 'text-align:right' && !/\p{L}/u.test(el.textContent);
  const path = (el) => {
    const parts = [];
    for (let n = el; n && n.nodeType === 1 && parts.length < 4; n = n.parentElement) {
      parts.unshift(n.tagName.toLowerCase() + (n.id ? '#' + n.id : '') + (n.classList[0] ? '.' + n.classList[0] : ''));
    }
    return parts.join('>');
  };
  const tokenOnly = (el) => {
    const t = el.textContent.trim();
    return el.tagName === 'BDI' || (t.length > 0 && t.length <= 80 && !ARABIC.test(t) && TOKEN.test(t));
  };
  const html = document.documentElement;
  const body = document.body;
  if ((html.getAttribute('dir') || '').toLowerCase() !== want) fails.push(`html_dir_attr:${html.getAttribute('dir')}|want:${want}`);
  if (style(html).direction !== want) fails.push(`html_direction:${style(html).direction}|want:${want}`);
  if (style(body).direction !== want) fails.push(`body_direction:${style(body).direction}|want:${want}`);
  const root = document.querySelector('.page-container, .layout-main, .web-form, main, #page-container, .container') || body;
  if (style(root).direction !== want) fails.push(`root_direction:${style(root).direction}|want:${want}|at:${path(root)}`);
  const hardDir = [];
  const hardAlign = [];
  for (const el of body.querySelectorAll('[dir], [style]')) {
    if (tokenOnly(el) || !visible(el)) continue;
    const d = (el.getAttribute('dir') || '').toLowerCase();
    const inline = el.getAttribute('style') || '';
    if ((d && d !== 'auto') || /direction\s*:/i.test(inline)) hardDir.push(`${path(el)}|dir:${d || 'style'}`);
    if (/text-align\s*:\s*(left|right)/i.test(inline) && !numericFormatter(el, inline)) hardAlign.push(`${path(el)}|${inline.match(/text-align\s*:\s*\w+/i)[0]}`);
  }
  for (const el of body.querySelectorAll(BLOCK)) {
    if (!visible(el) || el.hasAttribute('dir') || tokenOnly(el) || !el.parentElement) continue;
    if (style(el).direction !== style(el.parentElement).direction && !/direction\s*:/i.test(el.getAttribute('style') || '')) {
      hardDir.push(`${path(el)}|css_direction:${style(el).direction}`);
    }
  }
  if (hardDir.length) fails.push(`hardcoded_dir:${hardDir.length}|${hardDir.slice(0, 5).join(' ; ')}`);
  if (hardAlign.length) fails.push(`hardcoded_align:${hardAlign.length}|${hardAlign.slice(0, 5).join(' ; ')}`);
  let blocks = 0;
  let tokens = 0;
  if (lang === 'ar') {
    const misaligned = [];
    const leaked = [];
    for (const el of body.querySelectorAll(BLOCK)) {
      if (!visible(el)) continue;
      const own = Array.from(el.childNodes).filter((n) => n.nodeType === 3).map((n) => n.nodeValue).join(' ');
      if (!ARABIC.test(own)) continue;
      blocks += 1;
      const s = style(el);
      const align = s.textAlign === 'start' ? (s.direction === 'rtl' ? 'right' : 'left')
        : s.textAlign === 'end' ? (s.direction === 'rtl' ? 'left' : 'right') : s.textAlign;
      if (s.direction !== 'rtl' || align === 'left') misaligned.push(`${path(el)}|dir:${s.direction}|align:${align}|${own.trim().slice(0, 40)}`);
      for (const node of el.childNodes) {
        if (node.nodeType !== 3) continue;
        const text = node.nodeValue;
        for (const token of text.match(TOKENS) || []) {
          tokens += 1;
          const at = text.indexOf(token);
          if (ARABIC.test(text) && !ISOLATE.test(text.slice(Math.max(0, at - 1), at))) leaked.push(`${path(el)}|${token}`);
        }
      }
      for (const child of el.children) {
        const t = child.textContent.trim();
        if (!t || ARABIC.test(t) || !TOKEN.test(t)) continue;
        tokens += 1;
        const cs = style(child);
        const isolated = child.tagName === 'BDI' || (cs.direction === 'ltr' && /isolate|plaintext|embed|override/.test(cs.unicodeBidi));
        if (!isolated) leaked.push(`${path(child)}|${t.slice(0, 40)}`);
      }
    }
    if (misaligned.length) fails.push(`arabic_not_right_aligned:${misaligned.length}|${misaligned.slice(0, 5).join(' ; ')}`);
    if (leaked.length) fails.push(`ltr_token_not_isolated:${leaked.length}|${leaked.slice(0, 5).join(' ; ')}`);
  }
  return { ok: fails.length === 0, fails, blocks, tokens, url: location.href };
}

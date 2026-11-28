/* Render only declarative, source-linked data. Model HTML/JS/SVG is never executed. */
window.StudyVisuals = (() => {
  const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const text = (item, field, language) => item[field + (language === "en" ? "_en" : "_zh")] || "";
  const number = x => Math.abs(x) >= 1e6 || (x !== 0 && Math.abs(x) < .001) ? x.toExponential(2) : Number(x.toPrecision(5)).toString();
  const validNumber = value => typeof value === "number" && Number.isFinite(value) && Math.abs(value) <= 1e12;
  function lines(value, width = 17) {
    const chars = Array.from(String(value)), result = [];
    for (let i = 0; i < chars.length && result.length < 3; i += width) result.push(chars.slice(i, i + width).join(""));
    if (chars.length > width * 3) result[2] = result[2].slice(0, -1) + "…";
    return result;
  }
  function graph(diagram, key, language) {
    const nodes = diagram.nodes || [], edges = diagram.edges || [];
    const ids = new Set(nodes.map(node => node.id));
    if (nodes.length < 2 || nodes.length > 8 || ids.size !== nodes.length || !edges.length || edges.length > 12 || edges.some(edge => !ids.has(edge.from_id) || !ids.has(edge.to_id))) return "";
    const indegrees = new Map(nodes.map(node => [node.id, edges.filter(edge => edge.to_id === node.id).length]));
    const ranks = new Map(nodes.map(node => [node.id, 0])), queue = nodes.filter(node => !indegrees.get(node.id)).map(node => node.id);
    const visited = new Set();
    while (queue.length) {
      const id = queue.shift(); visited.add(id);
      for (const edge of edges.filter(edge => edge.from_id === id)) {
        ranks.set(edge.to_id, Math.max(ranks.get(edge.to_id), ranks.get(id) + 1));
        indegrees.set(edge.to_id, indegrees.get(edge.to_id) - 1);
        if (!indegrees.get(edge.to_id)) queue.push(edge.to_id);
      }
    }
    if (visited.size !== nodes.length) nodes.forEach((node, index) => ranks.set(node.id, Math.floor(index / 2)));
    const levels = [];
    nodes.forEach(node => { const rank = ranks.get(node.id); (levels[rank] ||= []).push(node); });
    const coords = new Map();
    let row = 0;
    levels.forEach(level => {
      for (let start = 0; start < level.length; start += 3) {
        const group = level.slice(start, start + 3);
        group.forEach((node, index) => coords.set(node.id, { x: (index + 1) * 700 / (group.length + 1), y: 65 + row * 125 }));
        row++;
      }
    });
    const marker = "pw-visual-arrow-" + Array.from(String(key)).reduce((hash, c) => (hash * 31 + c.charCodeAt(0)) >>> 0, 0);
    const paths = edges.map(edge => {
      const a = coords.get(edge.from_id), b = coords.get(edge.to_id), down = a.y < b.y;
      let start, end, path;
      if (a.y === b.y) {
        const sign = a.x < b.x ? 1 : -1;
        start = [a.x + sign * 90, a.y]; end = [b.x - sign * 95, b.y];
        path = `M${start}Q${(a.x + b.x) / 2},${a.y - 50} ${end}`;
      } else {
        start = [a.x, a.y + (down ? 35 : -35)]; end = [b.x, b.y + (down ? -41 : 41)];
        const middle = (start[1] + end[1]) / 2;
        path = `M${start}C${a.x},${middle} ${b.x},${middle} ${end}`;
      }
      return `<path d="${path}" marker-end="url(#${marker})" class="pw-visual-edge"><title>${esc(text(nodes.find(n => n.id === edge.from_id), 'label', language))} → ${esc(text(nodes.find(n => n.id === edge.to_id), 'label', language))}: ${esc(text(edge, 'label', language))}</title></path>`;
    }).join("");
    const cards = nodes.map(node => {
      const { x, y } = coords.get(node.id), label = text(node, 'label', language), wrapped = lines(label, language === "en" ? 21 : 11);
      return `<g><title>${esc(label)}</title><rect x="${x - 90}" y="${y - 35}" width="180" height="70" rx="10" class="pw-visual-node"/><text x="${x}" y="${y - (wrapped.length - 1) * 9}" text-anchor="middle">${wrapped.map((line, i) => `<tspan x="${x}" dy="${i ? 18 : 0}">${esc(line)}</tspan>`).join("")}</text></g>`;
    }).join("");
    return `<svg viewBox="0 0 700 ${row * 125 + 5}" role="img" aria-label="${esc(text(diagram, 'title', language))}"><defs><marker id="${marker}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" class="pw-visual-arrow"/></marker></defs>${paths}${cards}</svg><ul class="pw-visual-relationships">${edges.map(edge => `<li>${esc(text(nodes.find(node => node.id === edge.from_id), 'label', language))}<span aria-hidden="true"> → </span>${esc(text(nodes.find(node => node.id === edge.to_id), 'label', language))}${text(edge, 'label', language) ? `：${esc(text(edge, 'label', language))}` : ""}</li>`).join("")}</ul>`;
  }
  function chart(diagram, language) {
    const data = diagram.data || [], kind = diagram.kind;
    if (data.length < 2 || data.length > 24 || data.some(item => !validNumber(item.y) || (kind !== 'bar' && !validNumber(item.x)))) return "";
    const values = kind === 'bar' ? data : [...data].sort((a, b) => a.x - b.x);
    let ymin = Math.min(0, ...values.map(item => item.y)), ymax = Math.max(0, ...values.map(item => item.y));
    if (ymax === ymin) ymax = ymin + 1;
    const xmin = kind === 'bar' ? 0 : Math.min(...values.map(item => item.x)), xmax = kind === 'bar' ? values.length : Math.max(...values.map(item => item.x));
    const px = (value, index) => kind === 'bar' ? 72 + (index + .5) / values.length * 570 : 72 + (value - xmin) / (xmax - xmin || 1) * 570;
    const py = value => 254 - (value - ymin) / (ymax - ymin) * 205;
    const grid = Array.from({ length: 5 }, (_, index) => {
      const value = ymin + (ymax - ymin) * index / 4, y = py(value);
      return `<line x1="72" y1="${y}" x2="642" y2="${y}" class="pw-visual-grid"/><text x="64" y="${y + 4}" text-anchor="end">${number(value)}</text>`;
    }).join("");
    const marks = values.map((item, index) => {
      const x = px(item.x, index), y = py(item.y), label = text(item, 'label', language);
      return (kind === 'bar' ? `<rect x="${x - 180 / values.length}" y="${Math.min(y, py(0))}" width="${360 / values.length}" height="${Math.abs(y - py(0))}" rx="2" class="pw-visual-bar"><title>${esc(label)}: ${number(item.y)}</title></rect>` : `<circle cx="${x}" cy="${y}" r="4" class="pw-visual-dot"><title>${esc(label)}: (${number(item.x)}, ${number(item.y)})</title></circle>`) + (values.length <= 8 ? `<text x="${x}" y="${kind === 'bar' ? 277 : 275}" text-anchor="middle">${esc(kind === 'bar' ? Array.from(label).slice(0, 10).join('') : number(item.x))}</text>` : "");
    }).join("");
    const path = kind === 'line' ? `<path d="${values.map((item, index) => `${index ? 'L' : 'M'}${px(item.x, index)},${py(item.y)}`).join('')}" class="pw-visual-line"/>` : "";
    return `<svg viewBox="0 0 700 320" role="img" aria-label="${esc(text(diagram, 'title', language))}"><text x="72" y="22">${esc(text(diagram, 'y_label', language))}</text>${grid}<line x1="72" y1="${py(0)}" x2="650" y2="${py(0)}" class="pw-diagram-axis"/>${path}${marks}<text x="642" y="308" text-anchor="end">${esc(text(diagram, 'x_label', language))}</text></svg><details class="pw-visual-data"><summary>${language === 'en' ? 'Read the plotted source data' : '查看绘图原始数据'}</summary><table><thead><tr><th>${language === 'en' ? 'Item' : '项目'}</th>${kind !== 'bar' ? '<th>x</th>' : ''}<th>${esc(text(diagram, 'y_label', language) || 'y')}</th></tr></thead><tbody>${values.map(item => `<tr><td>${esc(text(item, 'label', language))}</td>${kind !== 'bar' ? `<td>${number(item.x)}</td>` : ''}<td>${number(item.y)}</td></tr>`).join('')}</tbody></table></details>`;
  }
  function render(diagram, key, language = "zh", sourceMarkup = "") {
    const en = language === "en", pending = diagram.evidence === 'needs_review';
    let body = '';
    if (diagram.kind === 'source_figure') body = sourceMarkup;
    else if (!pending && ['flow', 'concept_map'].includes(diagram.kind)) body = graph(diagram, key, language);
    else if (!pending && ['bar', 'line', 'scatter'].includes(diagram.kind)) body = chart(diagram, language);
    else if (!pending && diagram.kind === 'normal') body = window.StudyDiagrams?.panel(key, diagram.normal_mode || 'shape', language) || '';
    if (!body && !pending) return '';
    const tag = diagram.kind === 'source_figure' ? en ? 'SOURCE ARTWORK' : '课件原图' : diagram.evidence === 'illustration' ? en ? 'TEACHING ILLUSTRATION' : '知识结构示意' : en ? 'SOURCE-BASED REDRAWING' : '依据资料重绘';
    return `<figure class="pw-note-diagram pw-knowledge-visual"><figcaption><div><span class="pw-diagram-label">${tag}</span><h4>${esc(text(diagram, 'title', language))}</h4></div></figcaption>${pending ? `<p class="pw-visual-pending" role="status">${esc(text(diagram, 'review_note', language) || (en ? 'Visual evidence needs review. Check the original source.' : '图解依据尚待核对，请结合原图与课件文字阅读。'))}</p>` : ''}<div class="pw-visual-canvas">${body}</div><dl class="pw-visual-reading"><div><dt>${en ? 'HOW TO READ IT' : '这张图怎么看'}</dt><dd>${esc(text(diagram, 'reading', language))}</dd></div><div><dt>${en ? 'WHAT IT SHOWS' : '对应知识结论'}</dt><dd>${esc(text(diagram, 'takeaway', language))}</dd></div></dl></figure>`;
  }
  return { render, graph, chart };
})();

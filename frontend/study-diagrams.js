/* Safe, local mathematical illustrations. No generated code or external requests. */
window.StudyDiagrams = (() => {
  const escape = value => String(value ?? "").replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[char]));
  const states = new Map();
  const modes = new Set(["shape", "probability", "standardize"]);
  const defaults = mode => ({ mu: mode === "standardize" ? 2 : 0, sigma: mode === "standardize" ? 1.5 : 1, lower: -1, upper: 1, region: "interval" });
  const limits = { mu: [-3, 3], sigma: [0.5, 2.5], lower: [-3, 3], upper: [-3, 3] };
  const fmt = value => Number(value.toFixed(3)).toString();
  function normalize(values, mode = "shape") {
    const result = defaults(mode);
    for (const [name, [min, max]] of Object.entries(limits)) {
      const value = values?.[name];
      if (typeof value === "number" && Number.isFinite(value)) result[name] = Math.min(max, Math.max(min, value));
    }
    if (["interval", "left", "right"].includes(values?.region)) result.region = values.region;
    return result;
  }
  function density(x, mu = 0, sigma = 1) {
    if (![x, mu, sigma].every(Number.isFinite) || sigma <= 0) throw new RangeError("Finite values and sigma > 0 required");
    const z = (x - mu) / sigma;
    return Math.exp(-z * z / 2) / (sigma * Math.sqrt(2 * Math.PI));
  }
  // Standard normal CDF, absolute error < 8e-8. Explicit tails avoid cancellation.
  function cdf(z) {
    if (typeof z !== "number" || Number.isNaN(z)) throw new RangeError("Invalid z");
    if (z === Infinity) return 1;
    if (z === -Infinity) return 0;
    const x = Math.abs(z), t = 1 / (1 + 0.2316419 * x);
    const tail = density(x) * t * (0.319381530 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))));
    return z === 0 ? 0.5 : z < 0 ? tail : 1 - tail;
  }
  function probability(lower, upper) {
    if (typeof lower !== "number" || typeof upper !== "number" || Number.isNaN(lower) || Number.isNaN(upper) || lower > upper) throw new RangeError("Ordered numeric bounds required");
    // Subtract survival functions on the positive side for better tail accuracy.
    return Math.max(0, lower >= 0 ? cdf(-lower) - cdf(-upper) : cdf(upper) - cdf(lower));
  }
  function bounds(s) { return [s.region === "left" ? -Infinity : s.lower, s.region === "right" ? Infinity : s.upper]; }
  function result(s, language) {
    const en = language === "en", [lower, upper] = bounds(s);
    if (lower > upper) return en ? "The lower bound must not exceed the upper bound." : "下界不能大于上界，请调整区间。";
    const left = s.mu + lower * s.sigma, right = s.mu + upper * s.sigma;
    const event = lower === -Infinity ? `X ≤ ${fmt(right)}` : upper === Infinity ? `X ≥ ${fmt(left)}` : `${fmt(left)} ≤ X ≤ ${fmt(right)}`;
    return `P(${event}) ≈ ${(probability(lower, upper) * 100).toFixed(2)}%`;
  }
  function plot(s, mode, language) {
    const en = language === "en", { mu, sigma } = s;
    const comparison = mode === "shape";
    const xmin = Math.min(mu - 4 * sigma, comparison ? -4 : Infinity), xmax = Math.max(mu + 4 * sigma, comparison ? 4 : -Infinity);
    const base = 225, top = 35, left = 55, width = 590;
    const ymax = Math.max(density(mu, mu, sigma), comparison ? density(0) : 0) * 1.18;
    const px = x => left + (x - xmin) / (xmax - xmin) * width, py = y => base - y / ymax * (base - top);
    const pair = (x, y) => `${px(x).toFixed(2)},${py(y).toFixed(2)}`;
    function curve(a, b, fn, fill = false) {
      const points = Array.from({ length: 241 }, (_, i) => { const x = a + (b - a) * i / 240; return pair(x, fn(x)); });
      return (fill ? `M${pair(a, 0)}L` : "M") + points.join("L") + (fill ? `L${pair(b, 0)}Z` : "");
    }
    const [lower, upper] = bounds(s), a = Math.max(xmin, mu + lower * sigma), b = Math.min(xmax, mu + upper * sigma);
    const shaded = mode === "probability" && lower <= upper && a <= b;
    const ticks = [-3, -2, -1, 0, 1, 2, 3].map(z => {
      const x = mu + z * sigma;
      return `<line x1="${px(x)}" y1="${base}" x2="${px(x)}" y2="${base + 5}" class="pw-diagram-axis"/><text x="${px(x)}" y="${base + 21}" text-anchor="middle">${fmt(x)}</text>${mode === "standardize" ? `<text x="${px(x)}" y="${base + 43}" text-anchor="middle" class="pw-diagram-z">${z}</text>` : ""}`;
    }).join("");
    const markers = [-1, 0, 1].map(z => {
      const x = mu + z * sigma;
      return `<line x1="${px(x)}" y1="${py(density(x, mu, sigma))}" x2="${px(x)}" y2="${base}" class="pw-diagram-marker"/><circle cx="${px(x)}" cy="${py(density(x, mu, sigma))}" r="3.5" class="pw-diagram-dot"/><text x="${px(x)}" y="${py(density(x, mu, sigma)) - 12}" text-anchor="middle" class="pw-diagram-symbol">${z === 0 ? "μ" : z < 0 ? "μ − σ" : "μ + σ"}</text>`;
    }).join("");
    const boundaryLines = shaded ? [a, b].filter(x => x > xmin && x < xmax).map(x => `<line x1="${px(x)}" y1="${py(density(x, mu, sigma))}" x2="${px(x)}" y2="${base}" class="pw-diagram-boundary"/>`).join("") : "";
    return `<svg viewBox="0 0 700 ${mode === "standardize" ? 292 : 270}" role="img" aria-label="${escape(en ? `Normal density curve, mean ${fmt(mu)}, standard deviation ${fmt(sigma)}. ${mode === "probability" ? result(s, language) : ""}` : `正态密度曲线，均值 ${fmt(mu)}，标准差 ${fmt(sigma)}。${mode === "probability" ? result(s, language) : ""}`)}"><text x="${left}" y="18">${en ? "Probability density f(x)" : "概率密度 f(x)"}</text><line x1="${left}" y1="${base}" x2="${left + width + 12}" y2="${base}" class="pw-diagram-axis"/><line x1="${left}" y1="${top}" x2="${left}" y2="${base}" class="pw-diagram-axis"/><text x="${left - 8}" y="${base + 4}" text-anchor="end">0</text><text x="${left - 8}" y="${py(density(mu, mu, sigma)) + 4}" text-anchor="end">${fmt(density(mu, mu, sigma))}</text>${shaded ? `<path d="${curve(a, b, x => density(x, mu, sigma), true)}" class="pw-diagram-area"/>` : ""}${comparison ? `<path d="${curve(xmin, xmax, x => density(x))}" class="pw-diagram-reference"/>` : ""}<path d="${curve(xmin, xmax, x => density(x, mu, sigma))}" class="pw-diagram-curve"/>${markers}${boundaryLines}${ticks}<text x="${left + width + 18}" y="${base + 21}">x</text>${mode === "standardize" ? `<text x="${left + width + 18}" y="${base + 43}" class="pw-diagram-z">z</text>` : ""}</svg>`;
  }
  function explanation(s, mode, language) {
    const en = language === "en";
    if (mode === "probability") return en ? "The shaded area is a probability; the curve height is a density, not a point probability. Tail regions continue beyond the plotted window; the result includes the full tail." : "阴影面积才是概率；曲线高度是密度，不是单点概率。尾部延伸到画面以外，概率结果包含完整尾部。";
    if (mode === "standardize") return en ? `Read the same position on both axes: x = μ maps to z = 0; x = μ ± σ maps to z = ±1. Here z = (x − (${fmt(s.mu)})) / ${fmt(s.sigma)}. Standardization preserves event probabilities.` : `上下两排刻度对应同一位置：x = μ 对应 z = 0，x = μ ± σ 对应 z = ±1。当前 z = (x − (${fmt(s.mu)})) / ${fmt(s.sigma)}，转换后事件概率不变。`;
    return en ? "Solid line: current distribution. Dashed line: N(0, 1). Change μ to move the center; increase σ to spread the curve and lower the peak. The total area remains 1; μ ± σ mark the inflection points." : "实线是当前分布，虚线是标准正态 N(0, 1)。改变 μ，中心随之移动；增大 σ，曲线变宽、峰值降低，总面积始终为 1。μ ± σ 标出两侧拐点。";
  }
  function panel(key, mode, language = "zh") {
    if (!modes.has(mode)) return "";
    const en = language === "en", s = normalize(states.get(key), mode), id = `pw-diagram-${encodeURIComponent(key)}`;
    const names = en ? { shape: "See the shape of a normal curve", probability: "Read probability as area", standardize: "Match x to its standardized z" } : { shape: "看图理解：中心与曲线宽度", probability: "看图理解：概率就是面积", standardize: "看图理解：从 x 到 z" };
    const slider = (field, label, step) => `<label for="${escape(id + field)}">${label}<output data-diagram-value="${field}">${fmt(s[field])}</output><input id="${escape(id + field)}" type="range" min="${limits[field][0]}" max="${limits[field][1]}" step="${step}" value="${s[field]}" data-diagram-field="${field}" ${(field === "lower" && s.region === "left") || (field === "upper" && s.region === "right") ? "disabled" : ""}></label>`;
    return `<figure class="pw-note-diagram" data-diagram-key="${escape(key)}" data-diagram-mode="${mode}" data-diagram-language="${en ? "en" : "zh"}"><figcaption><div><span class="pw-diagram-label">${en ? "INTERACTIVE NOTE" : "笔记内交互图解"}</span><h4>${names[mode]}</h4></div><button type="button" class="pw-btn" data-diagram-action="reset">${en ? "Reset" : "重置"}</button></figcaption><p class="pw-diagram-origin">${en ? "Mathematical illustration · adjustable example values, not an extracted slide image" : "数学教学示意 · 参数可调，不代表课件原图或原题数据"}</p><div class="pw-diagram-plot">${plot(s, mode, language)}</div><div class="pw-diagram-controls">${slider("mu", en ? "Mean μ" : "均值 μ", "0.5")}${slider("sigma", en ? "Standard deviation σ" : "标准差 σ", "0.25")}</div>${mode === "probability" ? `<div class="pw-diagram-regions" role="group" aria-label="${en ? "Probability region" : "概率区域"}">${[["interval", en ? "Interval" : "区间面积"], ["left", en ? "Left tail" : "左侧累计"], ["right", en ? "Right tail" : "右侧尾部"]].map(([region, text]) => `<button type="button" class="pw-btn" data-diagram-action="region" data-region="${region}" aria-pressed="${s.region === region}">${text}</button>`).join("")}</div><p class="pw-diagram-bound-hint">${en ? "Bounds are measured in standard deviations (z); X values are shown below." : "边界用标准差个数 z 表示，下面同步显示原始变量 X 的范围。"}</p><div class="pw-diagram-controls pw-diagram-bounds">${slider("lower", en ? "Lower z" : "下界 z", "0.1")}${slider("upper", en ? "Upper z" : "上界 z", "0.1")}</div><p class="pw-diagram-result" aria-live="polite">${escape(result(s, language))}</p>` : ""}<p class="pw-diagram-explanation">${explanation(s, mode, language)}</p></figure>`;
  }
  function update(figure, values) {
    const mode = figure.dataset.diagramMode, key = figure.dataset.diagramKey, language = figure.dataset.diagramLanguage;
    if (!modes.has(mode)) return;
    const s = normalize(values, mode);
    states.set(key, s);
    figure.querySelector(".pw-diagram-plot").innerHTML = plot(s, mode, language);
    figure.querySelector(".pw-diagram-explanation").textContent = explanation(s, mode, language);
    figure.querySelectorAll("[data-diagram-field]").forEach(input => {
      const field = input.dataset.diagramField;
      input.value = s[field];
      input.disabled = (field === "lower" && s.region === "left") || (field === "upper" && s.region === "right");
    });
    figure.querySelectorAll("[data-diagram-value]").forEach(output => { output.textContent = fmt(s[output.dataset.diagramValue]); });
    figure.querySelectorAll("[data-region]").forEach(button => button.setAttribute("aria-pressed", String(button.dataset.region === s.region)));
    const output = figure.querySelector(".pw-diagram-result");
    if (output) output.textContent = result(s, language);
  }
  function handleInput(input) {
    const field = input.dataset?.diagramField, figure = input.closest?.("[data-diagram-key]");
    if (!figure || !Object.hasOwn(limits, field)) return;
    const s = normalize(states.get(figure.dataset.diagramKey), figure.dataset.diagramMode);
    update(figure, { ...s, [field]: Number(input.value) });
  }
  function handleClick(target) {
    const button = target.closest?.("[data-diagram-action]"), figure = button?.closest("[data-diagram-key]");
    if (!figure) return;
    if (button.dataset.diagramAction === "reset") update(figure, defaults(figure.dataset.diagramMode));
    else if (button.dataset.diagramAction === "region") update(figure, { ...normalize(states.get(figure.dataset.diagramKey), figure.dataset.diagramMode), region: button.dataset.region });
  }
  // Attach one illustration per topic before search filtering so anchors stay stable.
  // Only recognized normal-distribution topics are illustrated; arbitrary subjects are untouched.
  function placements(sections) {
    const text = point => `${point.title_zh || ""} ${point.title_en || ""}`;
    const normal = /正态|normal\s+(distribution|curve)|gaussian/i;
    if (!sections.some(section => normal.test(`${section.title_zh} ${section.title_en} ${section.points.map(text).join(" ")}`))) return new Map();
    const candidates = sections.flatMap(section => section.points.map((point, index) => ({ point, key: `pw-point-${section.id}-${index + 1}`, title: text(point) })));
    const selection = new Map();
    const rules = {
      shape: [[/标准差.*曲线|standard deviation.*(curve|shape|spread)/i, 5], [/对称中心.*拐点|symmetry.*inflection/i, 4], [/正态曲线|normal curve|bell.?shaped/i, 2]],
      probability: [[/区间概率|interval probabilit/i, 5], [/概率.*面积|probability.*area/i, 4], [/累积分布函数|cumulative distribution function/i, 3]],
      standardize: [[/标准化.*(两步|平移|缩放)|standardization.*(shift|scal|two)/i, 5], [/标准化.*(位置|距离)|standardized.*(position|distance)/i, 4], [/标准化|standardization/i, 2]]
    };
    for (const [mode, scores] of Object.entries(rules)) {
      let best = null, score = 0;
      for (const candidate of candidates) {
        if (selection.has(candidate.key) || /二项|binomial/i.test(candidate.title)) continue;
        const value = Math.max(0, ...scores.filter(([pattern]) => pattern.test(candidate.title)).map(([, weight]) => weight));
        if (value > score) { best = candidate; score = value; }
      }
      if (best) selection.set(best.key, mode);
    }
    return selection;
  }
  return { panel, placements, handleInput, handleClick, density, cdf, probability, normalize };
})();

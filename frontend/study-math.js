/* Locally bundled formula rendering. Generated text remains escaped by its caller. */
window.StudyMath = (() => {
  const escape = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
  const options = { trust: false, strict: 'warn', throwOnError: true, maxExpand: 500, maxSize: 20,
    output: 'htmlAndMathml', macros: {} };
  function formula(value, display = true) {
    const source = String(value || '').trim();
    if (!source) return '';
    let rendered;
    try {
      if (!window.katex) throw new Error('renderer unavailable');
      rendered = window.katex.renderToString(source, { ...options, macros: {}, displayMode: display });
    } catch {
      return `<code class="pw-math-fallback" title="公式暂未排版，请核对原文或 LaTeX 表达式">${escape(source)}</code>`;
    }
    return `<span class="pw-formula-render" aria-label="${escape(source)}">${rendered}</span>`;
  }
  function render(root) {
    if (!root || !window.renderMathInElement) return;
    try {
      window.renderMathInElement(root, { ...options, macros: {}, throwOnError: false,
        delimiters: [{left:'$$',right:'$$',display:true},{left:'\\[',right:'\\]',display:true},
          {left:'\\(',right:'\\)',display:false},{left:'$',right:'$',display:false}],
        ignoredTags: ['script','noscript','style','textarea','pre','code','option'],
        ignoredClasses: ['katex', 'pw-formula-render', 'pw-math-fallback'], errorCallback() {} });
    } catch { /* Preserve readable source text if rendering is unavailable. */ }
  }
  return { formula, render };
})();

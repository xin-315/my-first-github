const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const { test } = require('node:test');
const katex = require('../frontend/vendor/katex/katex.min.js');
function setup(renderer = katex) {
  const context = vm.createContext({ window: { katex: renderer } });
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../frontend/study-math.js'), 'utf8'), context);
  return context.window.StudyMath;
}
for (const expression of [String.raw`f(x)=\frac{1}{\sigma\sqrt{2\pi}}e^{-\frac{(x-\mu)^2}{2\sigma^2}}`,
    String.raw`\int_{-\infty}^{\infty}f(x)\,dx=1`, String.raw`\begin{pmatrix}a&b\\c&d\end{pmatrix}`]) {
  test(`renders source notation ${expression}`, () => {
    const html = setup().formula(expression);
    assert.match(html, /class="katex/);
    assert.match(html, /<math/);
    assert.doesNotMatch(html, /pw-math-fallback/);
  });
}
test('untrusted formula commands cannot create executable links or HTML', () => {
  const html = setup().formula(String.raw`\href{javascript:alert(1)}{click}`);
  assert.doesNotMatch(html, /href="javascript:|<script|<iframe/);
  assert.match(html, /katex|pw-math-fallback/);
});
test('invalid or unavailable notation falls back to escaped readable text', () => {
  const renderer = setup(null);
  const html = renderer.formula('<img src=x onerror=alert(1)>');
  assert.match(html, /pw-math-fallback/);
  assert.match(html, /&lt;img/);
  assert.doesNotMatch(html, /<img/);
  assert.doesNotThrow(() => renderer.render(null));
});

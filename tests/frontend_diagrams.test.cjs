const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');
function setup() {
  const context = vm.createContext({ window: {} });
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../frontend/study-diagrams.js'), 'utf8'), context);
  return context.window.StudyDiagrams;
}
const close = (actual, expected, tolerance = 2e-7) => assert.ok(Math.abs(actual - expected) < tolerance, `${actual} != ${expected}`);

test('normal curves have correct peak, symmetry, scaling and unit area', () => {
  const d = setup();
  close(d.density(0), 0.3989422804014327);
  close(d.density(3, 2, 1.5), d.density(1, 2, 1.5));
  close(d.density(2, 2, 2), d.density(0) / 2);
  let integral = 0;
  const step = 0.001;
  for (let x = -8; x < 8; x += step) integral += d.density(x + step / 2, 2, 1.5) * step;
  close(integral, 1, 0.00004);
});

test('area matches the 68–95–99.7 rule and includes entire tails', () => {
  const d = setup();
  close(d.probability(-1, 1), 0.682689492137);
  close(d.probability(-2, 2), 0.954499736104);
  close(d.probability(-3, 3), 0.997300203937);
  close(d.probability(-Infinity, 0), 0.5);
  close(d.probability(1, Infinity), 0.158655253931);
  close(d.probability(-Infinity, Infinity), 1);
  close(d.probability(1, 1), 0);
  assert.ok(d.probability(8, 9) > 0);
});

test('invalid mathematical inputs are rejected and UI parameters are bounded', () => {
  const d = setup();
  for (const sigma of [0, -1, NaN, Infinity]) assert.throws(() => d.density(0, 0, sigma));
  for (const z of [NaN, undefined, '1']) assert.throws(() => d.cdf(z));
  assert.throws(() => d.probability(1, -1));
  assert.throws(() => d.probability(NaN, 1));
  const s = d.normalize({ mu: Infinity, sigma: -99, lower: -100, upper: 100, region: 'javascript:' });
  assert.equal(s.mu, 0); assert.equal(s.sigma, 0.5);
  assert.equal(s.lower, -3); assert.equal(s.upper, 3); assert.equal(s.region, 'interval');
});

test('notes select relevant concepts once and leave unrelated subjects untouched', () => {
  const d = setup();
  const sections = [{ id: 'one', title_zh: '正态分布', points: [
    { title_zh: '正态曲线' }, { title_zh: '标准差怎样影响曲线' },
    { title_zh: '区间概率：两个累计量之差' }, { title_zh: '标准化的两步：平移与缩放' }
  ] }];
  assert.deepEqual(JSON.parse(JSON.stringify([...d.placements(sections)])), [['pw-point-one-2', 'shape'], ['pw-point-one-3', 'probability'], ['pw-point-one-4', 'standardize']]);
  assert.equal(d.placements([{ id: 'db', title_zh: '关系数据库', points: [{ title_zh: '第三范式' }] }]).size, 0);
});

test('inline figures are accessible, bilingual and escape untrusted identifiers', () => {
  const d = setup(), key = '\"><img src=x onerror=alert(1)>';
  const html = d.panel(key, 'probability', 'zh');
  assert.ok(!html.includes('<img'));
  assert.ok(!html.includes('onclick='));
  assert.match(html, /role="img"/); assert.match(html, /aria-live="polite"/);
  assert.match(html, /P\(-1 ≤ X ≤ 1\) ≈ 68.27%/);
  assert.match(html, /不代表课件原图/);
  assert.match(d.panel('en', 'standardize', 'en'), /Match x to its standardized z/);
  assert.equal(d.panel('x', '<script>'), '');
});

test('sliders update only the figure, preserve state on rerender and keep accounts isolated', () => {
  const d = setup(), nodes = {
    '.pw-diagram-plot': {}, '.pw-diagram-explanation': {}, '.pw-diagram-result': {}
  };
  const figure = { dataset: { diagramKey: 'student:course:point', diagramMode: 'probability', diagramLanguage: 'zh' },
    querySelector: selector => nodes[selector], querySelectorAll: () => [] };
  const input = { dataset: { diagramField: 'upper' }, value: '2', closest: () => figure };
  d.handleInput(input);
  assert.match(nodes['.pw-diagram-result'].textContent, /81.86%/);
  assert.match(d.panel('student:course:point', 'probability'), /value="2" data-diagram-field="upper"/);
  assert.match(d.panel('other:course:point', 'probability'), /68.27%/);
  input.dataset.diagramField = 'lower'; input.value = '3'; d.handleInput(input);
  assert.match(nodes['.pw-diagram-result'].textContent, /下界不能大于上界/);
  assert.ok(!nodes['.pw-diagram-plot'].innerHTML.includes('class="pw-diagram-area"'));
  const button = { dataset: { diagramAction: 'reset' }, closest: () => figure };
  d.handleClick({ closest: () => button });
  assert.match(nodes['.pw-diagram-result'].textContent, /68.27%/);
  button.dataset = { diagramAction: 'region', region: 'left' }; d.handleClick({ closest: () => button });
  assert.match(nodes['.pw-diagram-result'].textContent, /84.13%/);
  assert.match(d.panel('student:course:point', 'probability'), /data-diagram-field="lower" disabled/);
});

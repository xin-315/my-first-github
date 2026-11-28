const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const { test } = require('node:test');
const context = vm.createContext({window: {}});
vm.runInContext(fs.readFileSync('frontend/study-visuals.js', 'utf8'), context);
const d = context.window.StudyVisuals;
const fixture = (extra = {}) => ({kind:'flow', title_zh:'知识结构', title_en:'Concepts',
  reading_zh:'从输入沿箭头读到输出。', reading_en:'Follow input to output.',
  takeaway_zh:'输入经处理得到输出。', takeaway_en:'Processing produces output.', evidence:'illustration',
  nodes:[{id:'a',label_zh:'输入',label_en:'Input'},{id:'b',label_zh:'输出',label_en:'Output'}],
  edges:[{from_id:'a',to_id:'b',label_zh:'处理',label_en:'Processing'}], ...extra});

test('diagrams escape hostile captions, nodes, relationships and identifiers', () => {
  const evil = '<img src=x onerror=alert(1)>';
  const diagram = fixture({title_zh:evil, nodes:[{id:'a',label_zh:evil},{id:'b',label_zh:'输出'}]});
  const html = d.render(diagram, '\"><script>alert(1)</script>');
  assert.doesNotMatch(html, /<img|<script|onclick=/); assert.match(html, /&lt;img/);
  assert.match(html, /role="img"/); assert.match(html, /这张图怎么看/);
  assert.match(d.render(fixture(), 'key', 'en'), /Follow input to output/);
});

test('cyclic concepts have finite layouts and invalid relationship targets are refused', () => {
  const cycle = fixture(); cycle.edges.push({from_id:'b',to_id:'a',label_zh:'反馈'});
  const html = d.render(cycle, 'cycle');
  assert.match(html, /反馈/); assert.doesNotMatch(html, /NaN|undefined|Infinity/);
  cycle.edges.push({from_id:'missing',to_id:'a'});
  assert.equal(d.render(cycle, 'invalid'), '');
});

test('line plots sort numeric x values, retain negatives, and expose exact source values', () => {
  const chart = fixture({kind:'line', evidence:'source_text', data:[{x:2,y:-10,label_zh:'甲'}, {x:1,y:20,label_zh:'乙'}]});
  const html = d.render(chart, 'line');
  assert.match(html, /依据资料重绘/); assert.match(html, /查看绘图原始数据/);
  assert.ok(html.indexOf('<td>乙</td>') < html.indexOf('<td>甲</td>'));
  assert.match(html, /<td>-10<\/td>/); assert.doesNotMatch(html, /NaN|Infinity/);
  chart.data[0].y = Infinity;
  assert.equal(d.render(chart, 'invalid'), '');
});

test('uncertain numeric graphs are hidden while original artwork remains available for inspection', () => {
  const pending = fixture({evidence:'needs_review'});
  assert.doesNotMatch(d.render(pending,'pending'), /<svg/);
  const source = d.render({...pending,kind:'source_figure'}, 'source', 'zh', '<div>original-crop</div>');
  assert.match(source, /original-crop/); assert.match(source, /图解依据尚待核对/);
});

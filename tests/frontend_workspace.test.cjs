/* Deferred network responses exercise workspace polling and submission races. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { test } = require("node:test");

function setup() {
  const pending = [], elements = new Map(), storage = new Map();
  const element = id => {
    if (!elements.has(id)) elements.set(id, { innerHTML: "", textContent: "", value: "student_id", dataset: {},
      querySelectorAll() { return []; }, replaceChildren() {}, addEventListener() {}, append() {}, focus() {}, scrollIntoView() {}, setAttribute() {}, click() { this.clicks = (this.clicks || 0) + 1; } });
    return elements.get(id);
  };
  const context = vm.createContext({
    window: {}, API_BASE: "http://localhost", state: { apiConfig: null }, AbortController,
    setTimeout, clearTimeout, URL: class extends URL { static createObjectURL() { return "blob:preview"; } static revokeObjectURL() {} },
    document: { getElementById: element, querySelector: element, querySelectorAll: () => [...elements.values()].filter(item => item.dataset?.pw === "preview-page"), createElement: () => element('card') },
    localStorage: { getItem: key => storage.get(key) || null, setItem: (key, value) => storage.set(key, value) },
    fetch: (url, options) => new Promise(resolve => pending.push({ url, options, resolve }))
  });
  vm.runInContext(fs.readFileSync(path.join(__dirname, "../frontend/i18n.js"), "utf8"), context);
  vm.runInContext(fs.readFileSync(path.join(__dirname, "../frontend/study-diagrams.js"), "utf8"), context);
  vm.runInContext(fs.readFileSync(path.join(__dirname, "../frontend/study-visuals.js"), "utf8"), context);
  const original = fs.readFileSync(path.join(__dirname, "../frontend/workspace.js"), "utf8");
  // Inspect the closure without adding testing exports to the shipped browser script.
  const source = original.replace("return { activate, remember, profiles, renderProfiles, showProfile };", `
    return { activate, remember, profiles, renderProfiles, showProfile, test: {
      seed(data, profile = { id: 'student', name: 'Test Student', major: 'CS', role: 'CS', is_demo: false }) {
        readOnlyId = null; sharingSaving = false; user = profile; detail = data; activeTab = 'practice'; revision++; profileRevision++; profileSaving = false; guideStarting = false; pendingDeletion = null; outline = newOutlineView(); busy = false;
      },
      readonly(value) { readOnlyId = value; }, request: api, sharingPanel, changeSharing, coursePage,
      uploadFiles, understandDocument, outlinePage, outlineResults, saveOutlinePoint, structuredBlocks, sourceFormulas, teachingPlan, sourceButton, loadNoteFigure, figureBody, pointDiagrams, refreshCourse, answer, refresh, saveProfile, call: api, sourceBlock, abortRequests, sourceViewer, sourceViewerBody, sourceView, sourceMatches, practicePage, previewPage, showSource, guidePage, guideContent, generateGuide, planPage, lessonsPage, modelConnectionInfo, materialsPage, requestDeletion, deletionDialog, confirmDeletion, guideSentences, handleAction,
      reading(value) { guideReadingMode = value; },
      outlineQuery(value) { outline.query = value; },
      config(value) { state.apiConfig = value; }, query(value) { guideQuery = value; }, language(value) { guideLanguage = value; },
      draft(key, value) { drafts.set(key, value); },
      read() { return detail; }, profile() { return user; }
    } };`);
  vm.runInContext(source, context);
  context.window.katex = require('../frontend/vendor/katex/katex.min.js');
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../frontend/study-math.js'), 'utf8'), context);
  const api = context.window.PersonalWorkspace.test;
  const empty = () => ({ course: { id: "course", name: "Databases", goal: "" },
    materials: [], attempts: [], plan: [] });
  api.seed(empty());
  const respond = (index, data, status = 200) => pending[index].resolve({ ok: status < 400, status, json: async () => data });
  return { api, pending, empty, respond, element, storage };
}

test("learning plan has one lesson per upload, keeps same-named files separate and counts answers once", () => {
  const h = setup(), data = h.empty();
  data.materials = [
    {id: 'first', filename: 'lecture.pdf', pages: [{id:'first:p1'}, {id:'first:p2'}], exercises: []},
    {id: 'second', filename: 'lecture.pdf', pages: [{id:'second:p1'}], exercises: []}
  ];
  data.plan = ['first:p1','first:p2','second:p1'].map((id, i) => ({source_id: id, number: i + 1,
    title: 'Topic ' + id, action: 'Read ' + id, tasks: ['Review ' + id], ai_ready: i !== 1}));
  data.practice_exercises = [{id:'q1', material_id:'first'}, {id:'q2', material_id:'first'}, {id:'q3', material_id:'second'}];
  data.attempts = [{exercise_id:'q1'}, {exercise_id:'q1'}, {exercise_id:'deleted-question'}];
  h.api.seed(data);
  const html = h.api.planPage();
  assert.equal((html.match(/class="pw-plan-step pw-plan-material"/g) || []).length, 2);
  const first = html.split('data-material-id="first"')[1].split('</article>')[0];
  const second = html.split('data-material-id="second"')[1].split('</article>')[0];
  assert.match(first, /第 1 节 · 2 页/);
  assert.match(first, /逐页讲解 1 \/ 2 页/);
  assert.match(first, /例题已作答 1 \/ 2 道/);
  assert.match(first, /Topic first:p1/);
  assert.match(first, /Topic first:p2/);
  assert.doesNotMatch(first, /second:p1/);
  assert.match(second, /第 2 节 · 1 页/);
  assert.match(second, /例题已作答 0 \/ 1 道/);
  assert.doesNotMatch(html, /<details class="pw-plan-pages" open/);
  data.materials.shift();
  h.api.seed(data);
  assert.doesNotMatch(h.api.planPage(), /data-material-id="first"/);
  assert.equal(h.pending.length, 0);
});

test("learning plan retains parsing and unreadable uploads without presenting stale explanations as ready", () => {
  const h = setup(), data = h.empty();
  data.materials = [
    {id:'stale', filename:'<img src=x>.pdf', pages:[{id:'stale:p1'}], exercises:[], lessons_stale:true},
    {id:'parsing', filename:'processing.pdf', pages:[{id:'parsing:p1'}], exercises:[], understanding:{status:'parsing'}},
    {id:'empty', filename:'scan.pdf', pages:[], exercises:[]}
  ];
  data.plan = ['stale:p1','parsing:p1'].map(id => ({source_id:id, number:1, title:id, action:'Read', tasks:[], ai_ready:true}));
  h.api.seed(data);
  const html = h.api.planPage();
  assert.equal((html.match(/class="pw-plan-step pw-plan-material"/g) || []).length, 3);
  assert.equal((html.match(/逐页讲解 0 \/ 1 页/g) || []).length, 2);
  assert.match(html, /逐页讲解待重新生成/);
  assert.match(html, /资料正在解析/);
  assert.match(html, /资料尚无可读文字/);
  assert.match(html, /&lt;img src=x&gt;.pdf/);
  assert.doesNotMatch(html, /<img src=x>/);
  assert.equal(h.pending.length, 0);
});

test("curriculum route, prerequisites and module introductions render before cards without spending requests", () => {
  const h = setup(), data = h.empty();
  data.materials = [{ id: 'm', filename: 'normal.pdf', pages: [], readable_pages: 6 }];
  data.guide = { status: 'ready', available_pages: 6, curriculum: { modules: [
    { id: 'density', title_zh: '密度与参数', title_en: 'Density and parameters', objective_zh: '理解密度与面积的关系。', objective_en: 'Understand density and area.', bridge_zh: '', bridge_en: '', concepts: [{title_zh: '概率密度', title_en: 'Probability density'}], prerequisites: [] },
    { id: 'standard', title_zh: '标准化', title_en: 'Standardization', objective_zh: '用标准差衡量相对位置。', objective_en: 'Measure relative position in standard deviations.', bridge_zh: '从原分布连接到统一尺度。', bridge_en: 'Connect the original distribution to a common scale.', concepts: [{title_zh: '标准分数', title_en: 'Standard score'}], prerequisites: ['density'] }
  ] }, sections: [{ id: 'section_1', module_id: 'density', title_zh: '密度定义', title_en: 'Density', points: [], coverage: [], formulas: [], teaching_schema_version: 1 }] };
  h.api.seed(data);
  let html = h.api.guidePage();
  assert.match(html, /课程知识路线/);
  assert.match(html, /前置模块：密度与参数/);
  assert.match(html, /data-id="section_1"/);
  assert.match(html, /未生成 · 本轮已暂停/);
  assert.match(html, /pw-curriculum-module/);
  assert.ok(html.indexOf('YOUR LEARNING ROUTE') < html.indexOf('pw-guide-content'));
  h.api.language('en');
  html = h.api.guidePage();
  assert.match(html, /Builds on：Density and parameters/);
  assert.match(html, /Measure relative position/);
  assert.equal(h.pending.length, 0);
});

test("curriculum titles and source-derived objectives are escaped", () => {
  const h = setup(), data = h.empty();
  data.materials = [{ id: 'm', filename: 'normal.pdf', pages: [], readable_pages: 1 }];
  data.guide = { status: 'generating', phase: 'planning', curriculum: { modules: [
    { id: 'm', title_zh: '<img src=x onerror=alert(1)>', title_en: 'Module', objective_zh: '<script>bad()</script>', objective_en: 'Learn', concepts: [], prerequisites: [] }
  ] }, sections: [] };
  h.api.seed(data);
  const html = h.api.guidePage();
  assert.match(html, /正在规划课程知识主线/);
  assert.match(html, /&lt;script&gt;bad\(\)&lt;\/script&gt;/);
  assert.doesNotMatch(html, /<script>bad|<img src=x/);
  assert.equal(h.pending.length, 0);
});

test('paused module coverage is visible and gives owners a resume action instead of a false waiting promise', async () => {
  const h = setup(), data = h.empty();
  data.materials = [{id:'m',filename:'lecture.pdf',pages:[],page_count:97}];
  data.guide = {status:'partial',completed_batches:1,total_batches:18,total_pages:48,available_pages:97,stale:true,
    message:'一批输出字段超过长度限制。', sections:[],curriculum:{modules:[{
      id:'module',title_zh:'信息系统定义',title_en:'Information systems',objective_zh:'理解系统的定义。',objective_en:'Learn the definition.',concepts:[],prerequisites:[]
    }]}, module_progress:[{id:'module',state:'paused'}]};
  h.api.seed(data);
  let html = h.api.guidePage();
  assert.match(html,/生成已暂停，尚未完成全部精讲/);
  assert.match(html,/1 \/ 18 批已复核/);
  assert.match(html,/0 \/ 1 个模块已处理/);
  assert.match(html,/当前笔记记录 48 页，本课程现有 97 页资料/);
  assert.match(html,/data-pw="generate-guide"/);
  assert.match(html,/更新资料并继续生成/);
  assert.doesNotMatch(h.api.guideContent(),/完成后会自动呈现/);
  assert.match(h.api.guideContent(),/本轮生成已暂停，大纲不代表精讲已完成/);
  h.api.readonly('share_test');
  html = h.api.guidePage();
  assert.match(html,/需要由本人继续生成/);
  assert.doesNotMatch(html,/data-pw="generate-guide"|一批输出字段/);
  assert.equal(h.pending.length,0);
});

test('a completed references-only module is never labelled as ungenerated', () => {
  const h = setup(), data = h.empty();
  data.guide = {status:'ready',curriculum:{modules:[{id:'refs',title_zh:'参考书目',title_en:'References',concepts:[],prerequisites:[]}]},
    sections:[{id:'s1',module_id:'refs',points:[],coverage:[{source_id:'p1',disposition:'non_content',note_zh:'仅参考书目。',note_en:'References only.'}],formulas:[]}],
    module_progress:[{id:'refs',state:'non_content'}]};
  h.api.seed(data);
  const html = h.api.guideContent();
  assert.match(html,/已检查 · 仅导入或参考资料/);
  assert.doesNotMatch(html,/未生成|待生成|本轮已暂停/);
  assert.equal(h.pending.length,0);
});

test("module reader focuses one chapter, searches all chapters and follows prerequisites without model traffic", async () => {
  const h = setup(), data = h.empty();
  data.materials = [];
  const chapters = ['density', 'standard'];
  data.guide = { status: 'ready', curriculum: { modules: chapters.map((id, i) => ({id,
    title_zh: i ? '标准化' : '密度', title_en: id, objective_zh: '理解' + id, objective_en: 'Understand ' + id,
    concepts: [{title_zh: id, title_en: id}], prerequisites: i ? ['density'] : []})) }, sections: chapters.map((id, i) => ({
      id: 's' + i, module_id: id, title_zh: '讲解' + id, title_en: 'Explain ' + id, summary_zh: '学习路径', summary_en: 'Path',
      points: [{ title_zh: '概念' + id, title_en: 'Concept ' + id, takeaway_zh: '核心' + id, takeaway_en: id,
        explanation_zh: '讲清' + id, explanation_en: id, source_ids: [], reading_blocks: [], pitfalls_zh: [], pitfalls_en: [] }],
      coverage: [], formulas: [], teaching_schema_version: 1 })) };
  h.api.seed(data);
  h.element('pw-guide-content').dataset = {};
  let html = h.api.guideContent();
  assert.match(html, /pw-module-reader/);
  assert.match(html, /id="pw-guide-s0"/);
  assert.doesNotMatch(html, /id="pw-guide-s1"/);
  await h.api.handleAction('guide-module', {dataset:{id:'standard'}});
  html = h.api.guideContent();
  assert.match(html, /id="pw-guide-s1"/);
  assert.doesNotMatch(html, /id="pw-guide-s0"/);
  assert.match(html, /先修知识/);
  h.api.query('讲清');
  html = h.api.guideContent();
  assert.match(html, /全课程搜索结果/);
  assert.doesNotMatch(html, /精讲待生成/);
  assert.match(html, /id="pw-guide-s0"/);
  assert.match(html, /id="pw-guide-s1"/);
  await h.api.handleAction('guide-section', {dataset:{id:'s0'}});
  assert.match(h.api.guideContent(), /id="pw-guide-s0"/);
  assert.doesNotMatch(h.api.guideContent(), /id="pw-guide-s1"/);
  assert.equal(h.pending.length, 0);
});

test("a course poll arriving after a submission cannot erase the saved attempt", async () => {
  const h = setup();
  const poll = h.api.refreshCourse();
  const submission = h.api.answer("exercise");
  h.respond(1, { exercise_id: "exercise", answer: "student_id", verdict: "correct" });
  await submission;
  h.respond(0, h.empty());
  await poll;
  assert.equal(h.api.read().attempts.length, 1);
  assert.equal(h.api.read().attempts[0].answer, "student_id");
});

test("overlapping course refreshes retain the newest response", async () => {
  const h = setup();
  const old = h.api.refreshCourse();
  const recent = h.api.refreshCourse();
  const currentData = h.empty();
  currentData.attempts.push({ exercise_id: "exercise", answer: "current" });
  h.respond(1, currentData);
  await recent;
  h.respond(0, h.empty());
  await old;
  assert.equal(h.api.read().attempts[0].answer, "current");
});

test("a repeated submit while saving sends only one attempt", async () => {
  const h = setup();
  const submission = h.api.answer("exercise");
  await h.api.answer("exercise");
  assert.equal(h.pending.length, 1);
  h.respond(0, { exercise_id: "exercise", answer: "student_id", verdict: "correct" });
  await submission;
  assert.equal(h.api.read().attempts.length, 1);
});

test("saving a free-text major updates profile caches without losing session or practice draft", async () => {
  const h = setup();
  h.storage.set('smartstudy_personal_sessions', JSON.stringify({ student: 'existing-token' }));
  h.api.draft('exercise', 'unfinished proof');
  h.element('pw-profile-major').value = '  数学 / Mathematics  ';
  const saving = h.api.saveProfile({ preventDefault() {} });
  await h.api.saveProfile({ preventDefault() {} });
  assert.equal(h.pending.length, 1);
  assert.equal(h.pending[0].options.method, 'PATCH');
  assert.equal(h.pending[0].options.headers.Authorization, 'Bearer existing-token');
  assert.equal(JSON.parse(h.pending[0].options.body).major, '数学 / Mathematics');
  const profile = { ...h.api.profile(), major: '数学 / Mathematics', role: '数学 / Mathematics' };
  h.respond(0, { profile });
  await saving;
  assert.equal(h.api.profile().major, profile.major);
  assert.equal(JSON.parse(h.storage.get('smartstudy_current_user')).major, profile.major);
  assert.equal(JSON.parse(h.storage.get('smartstudy_personal_profiles'))[0].major, profile.major);
  assert.equal(JSON.parse(h.storage.get('smartstudy_personal_sessions')).student, 'existing-token');
  assert.match(h.element('view-personal').innerHTML, /数学 \/ Mathematics/);
  assert.equal(h.api.read().course.id, 'course');
  assert.equal(h.element('pw-profile-modal').hidden, true);
});

test("dashboard responses from before and during profile saving cannot roll back the new major", async () => {
  const h = setup();
  const previous = { ...h.api.profile() };
  const old = h.api.refresh();
  h.element('pw-profile-major').value = 'Physics';
  const saving = h.api.saveProfile({ preventDefault() {} });
  const overlapping = h.api.refresh();
  h.respond(1, { profile: { ...previous, major: 'Physics', role: 'Physics' } });
  await saving;
  h.respond(0, { profile: previous, courses: [] });
  h.respond(2, { profile: previous, courses: [] });
  await Promise.all([old, overlapping]);
  assert.equal(h.api.profile().major, 'Physics');
  const fresh = h.api.refresh();
  h.respond(3, { profile: { ...previous, major: 'Updated elsewhere' }, courses: [] });
  await fresh;
  assert.equal(h.api.profile().major, 'Updated elsewhere');
});

test("a profile save finishing after identity switching cannot change the new identity", async () => {
  const h = setup();
  const previous = { ...h.api.profile() };
  h.element('pw-profile-major').value = 'Physics';
  const saving = h.api.saveProfile({ preventDefault() {} });
  h.api.seed(h.empty(), { id: 'other', name: 'Other Student', major: 'History' });
  h.respond(0, { profile: { ...previous, major: 'Physics' } });
  await saving;
  assert.equal(h.api.profile().major, 'History');
  assert.equal(h.storage.get('smartstudy_current_user'), undefined);
});

test("a failed profile save keeps its input for retry", async () => {
  const h = setup();
  h.element('pw-profile-major').value = 'Physics';
  const saving = h.api.saveProfile({ preventDefault() {} });
  h.respond(0, { detail: '保存失败，请重试' }, 500);
  await saving;
  assert.equal(h.api.profile().major, 'CS');
  assert.equal(h.element('pw-profile-major').value, 'Physics');
  assert.equal(h.element('pw-save-profile-btn').disabled, false);
  assert.match(h.element('pw-profile-error').textContent, /保存失败/);
});

test("a plain-text upload server error gives a useful message and allows retry", async () => {
  const h = setup();
  const uploading = h.api.call('/courses/course/materials?filename=normal.pdf', { method: 'POST' });
  h.pending[0].resolve({ ok: false, status: 500, json: async () => {
    throw new SyntaxError('Unexpected token I, Internal Server Error is not valid JSON');
  } });
  await assert.rejects(uploading, error => {
    assert.equal(error.status, 500);
    assert.match(error.message, /服务器.*HTTP 500/);
    assert.doesNotMatch(error.message, /Unexpected token|JSON/);
    return true;
  });
  const retry = h.api.call('/courses/course/materials?filename=normal.pdf', { method: 'POST' });
  h.respond(1, { id: 'material' }, 201);
  assert.equal((await retry).id, 'material');
});

test("a non-JSON unauthorized response retains the status needed for profile recovery", async () => {
  const h = setup();
  const loading = h.api.call();
  h.pending[0].resolve({ ok: false, status: 401, json: async () => { throw new SyntaxError(); } });
  await assert.rejects(loading, error => error.status === 401 && /重新登录/.test(error.message));
});

test("aborting while decoding a response still reports cancellation", async () => {
  const h = setup();
  const loading = h.api.call();
  h.pending[0].resolve({ ok: true, status: 200, json: async () => {
    const error = new Error('cancelled'); error.name = 'AbortError'; throw error;
  } });
  await assert.rejects(loading, /请求已取消或超时/);
});

test("original page previews use authenticated binary requests instead of JSON", async () => {
  const h = setup();
  h.storage.set('smartstudy_personal_sessions', JSON.stringify({ student: 'session-token' }));
  const loading = h.api.call('/courses/course/materials/material/pages/3/preview', { binary: true });
  const blob = { type: 'image/png' };
  h.pending[0].resolve({ ok: true, status: 200, blob: async () => blob,
    json: async () => { throw new Error('must not decode page image as JSON'); } });
  assert.equal(await loading, blob);
  assert.equal(h.pending[0].options.headers.Authorization, 'Bearer session-token');
  assert.equal(h.pending[0].url.includes('session-token'), false);
});

test("recovered text offers original formula previews while unresolved text shows its quality gate", () => {
  const h = setup();
  const page = { id: 'material:p3', number: 3, kind: 'page', title: 'Normal Distribution',
    text: '𝑋 and 𝜇', quality: { recovered_symbols: 14, unresolved_symbols: 0, formula_layout: true } };
  const material = { id: 'material', filename: 'math.pdf', has_source: true };
  const html = h.api.sourceBlock(page, material);
  assert.match(html, /核对原页（含公式）/);
  assert.match(html, /恢复 14 处符号/);
  assert.match(html, /分式、根号和上下标/);
  assert.match(html, /𝑋 and 𝜇/);
  page.quality.unresolved_symbols = 1;
  assert.match(h.api.sourceBlock(page, material), /暂停用于 AI 解读和例题提取/);
  material.has_source = false;
  assert.doesNotMatch(h.api.sourceBlock(page, material), /data-pw="preview-page"/);
});

function sourceFixture(h) {
  const material = { id: 'math', filename: 'math.pdf', has_source: true, page_count: 3,
    readable_pages: 3, status: 'uploaded', warnings: [], lessons: [], exercises: [], pages: [
      { id: 'math:p1', number: 1, kind: 'page', title: 'Introduction', text: 'Chapter overview' },
      { id: 'math:p2', number: 2, kind: 'page', title: 'Normal distribution', text: '𝜎 and 𝑋 are mathematical symbols' },
      { id: 'math:p3', number: 3, kind: 'page', title: '<Example>', text: 'Example 1: calculate 𝜎' }
    ] };
  const data = h.empty(); data.materials = [material]; h.api.seed(data);
  return material;
}

test('source viewer shows one page, filters Unicode math, and keeps actual source page numbers', () => {
  const h = setup(), material = sourceFixture(h);
  const html = h.api.sourceViewer(material);
  assert.equal((html.match(/class="pw-source"/g) || []).length, 1);
  assert.match(html, /Chapter overview/);
  assert.doesNotMatch(html, /Example 1: calculate/);
  const view = h.api.sourceView('math'); view.query = 'σ'; view.index = 20;
  assert.equal(h.api.sourceMatches(material).length, 2);
  const filtered = h.api.sourceViewerBody(material);
  assert.match(filtered, /匹配 2 \/ 3 页/);
  assert.match(filtered, /Example 1: calculate 𝜎/);
  assert.match(filtered, /&lt;Example&gt;/);
  assert.equal(view.index, 1);
  view.query = 'nothing matches';
  assert.match(h.api.sourceViewerBody(material), /没有找到匹配/);
});

test('source links reset filters and open the cited page rather than a hidden page', () => {
  const h = setup(); sourceFixture(h);
  h.api.sourceView('math').query = 'missing';
  h.element('pw-source-math:p3').closest = () => ({});
  h.element('pw-source-math:p3').scrollIntoView = () => {};
  h.api.showSource('math:p3');
  assert.equal(h.api.sourceView('math').query, '');
  assert.equal(h.api.sourceView('math').index, 2);
  assert.equal(h.api.sourceView('math').open, true);
});

test('practice shows the original PDF beside the answer without losing a draft', () => {
  const h = setup(), material = sourceFixture(h);
  material.exercises.push({ id: 'math:p3:q1', source_id: 'math:p3', prompt: 'calculate 𝜎' });
  h.api.draft('math:p3:q1', 'unfinished proof');
  const html = h.api.practicePage();
  assert.match(html, /data-preview-key="math:p3:q1"/);
  assert.match(html, /data-page="3"/);
  assert.match(html, /unfinished proof/);
});

test('a preview finishing after a rerender updates the current controls and reuses its image', async () => {
  const h = setup(); sourceFixture(h);
  const old = h.element('old-button');
  old.dataset = { pw: 'preview-page', source: 'math:p2', id: 'math', page: '2', previewKey: 'math:p2' };
  const loading = h.api.previewPage(old);
  assert.equal(old.disabled, true);
  const current = h.element('new-button'); current.dataset = { ...old.dataset };
  delete old.dataset;
  const target = h.element('pw-preview-math:p2');
  h.pending[0].resolve({ ok: true, status: 200, blob: async () => ({}) });
  await loading;
  assert.equal(current.disabled, false);
  assert.equal(target.hidden, false);
  assert.match(target.innerHTML, /blob:preview/);
  await h.api.previewPage(current);
  assert.equal(target.hidden, true);
  await h.api.previewPage(current);
  assert.equal(target.hidden, false);
  assert.equal(h.pending.length, 1);
});

test('failed PDF previews provide a retry without clearing the answer draft', async () => {
  const h = setup(), material = sourceFixture(h);
  material.exercises.push({ id: 'math:p2:q1', source_id: 'math:p2', prompt: 'calculate' });
  h.api.draft('math:p2:q1', 'keep my proof');
  const button = h.element('preview-button');
  button.dataset = { pw: 'preview-page', source: 'math:p2', id: 'math', page: '2', previewKey: 'math:p2' };
  const loading = h.api.previewPage(button);
  h.respond(0, { detail: '页面暂时无法载入' }, 503);
  await loading;
  assert.equal(button.disabled, false);
  assert.equal(button.textContent, '重试加载原页');
  assert.match(h.element('pw-preview-math:p2').innerHTML, /页面暂时无法载入/);
  const retry = h.api.previewPage(button);
  h.pending[1].resolve({ ok: true, status: 200, blob: async () => ({}) });
  await retry;
  assert.match(h.element('pw-preview-math:p2').innerHTML, /blob:preview/);
  assert.equal(button.textContent, '收起原页');
  assert.match(h.api.practicePage(), /keep my proof/);
});


function guideFixture(h) {
  const material = sourceFixture(h);
  const point = { title_zh: '标准差 <script>', title_en: 'Standard deviation', explanation_zh: '衡量分散程度。',
    explanation_en: 'A measure of spread.', takeaway_zh: '注意单位。', takeaway_en: 'Check the units.',
    pitfalls_zh: '区分方差。', pitfalls_en: 'Distinguish variance.', source_ids: ['math:p2'] };
  const section = { id: 'section_1', title_zh: '正态分布', title_en: 'Normal distribution', summary_zh: '概率模型',
    summary_en: 'Probability model', source_ids: ['math:p2'], points: [point],
    coverage: [{ source_id: 'math:p2', note_zh: '已处理正文', note_en: 'Content processed' }] };
  h.api.read().guide = { status: 'partial', completed_batches: 1, total_batches: 2, available_batches: 2,
    available_pages: 3, sections: [section], message: '模型限流，可继续。' };
  return material;
}

test('knowledge guide renders bilingual detail, traceable sources and honest partial progress', () => {
  const h = setup(); guideFixture(h);
  const html = h.api.guidePage();
  assert.match(html, /继续生成知识点大全/);
  assert.match(html, /生成暂停/);
  assert.match(html, /1 \/ 2 批/);
  assert.match(html, /标准差 &lt;script&gt;/);
  assert.doesNotMatch(html, /<script>/);
  assert.match(html, /Standard deviation/);
  assert.match(html, /data-id="math:p2"/);
  h.api.query('spread');
  assert.match(h.api.guideContent(), /Standard deviation/);
  h.api.query('no matching topic');
  assert.match(h.api.guideContent(), /未找到匹配知识点/);
  h.api.query(''); h.api.language('en');
  assert.doesNotMatch(h.api.guideContent(), /衡量分散程度/);
  assert.match(h.api.guideContent(), /A measure of spread/);
});

test('legacy notes immediately show current structured formulas, including full inline equations', () => {
  const h=setup(), material=guideFixture(h), page=material.pages[1], section=h.api.read().guide.sections[0];
  page.quality={structured:true};
  page.blocks=[
    {id:'math:p2:b1',kind:'formula',text:String.raw`f(x)=\frac{1}{\sigma\sqrt{2\pi}}e^{-\frac{(x-\mu)^2}{2\sigma^2}}`},
    {id:'math:p2:b2',kind:'formula',text:String.raw`E(X)=\mu`,inline:true},
    {id:'math:p2:b3',kind:'formula',text:String.raw`\sigma`,inline:true},
    {id:'math:p2:b4',kind:'formula',text:'BROKEN_FORMULA',needs_review:true},
    {id:'math:p2:b5',kind:'formula',text:String.raw`Z_\alpha`},
    {id:'math:p2:b6',kind:'formula',text:String.raw`=\mu+[(100p)`},
    {id:'math:p2:b7',kind:'formula',text:'P(X)='}
  ];
  section.formulas=[{name_zh:'旧版公式待核验',name_en:'Legacy pending formula',latex:'',evidence:'needs_review',source_ids:[page.id]}];
  const before=JSON.stringify(h.api.read());
  const html=h.api.guideContent();
  assert.match(html,/pw-module-card/);
  assert.doesNotMatch(html,/pw-source-formulas/);
  assert.match(html,/class="katex/);
  assert.equal((html.match(/data-source-formula=/g)||[]).length,2);
  assert.match(html,/data-id="math:p2:b1"/);
  assert.doesNotMatch(html,/data-source-formula="math:p2:b[3-7]"/);
  assert.match(html,/<summary>公式核验记录/);
  assert.doesNotMatch(html,/pw-math-fallback/);
  h.api.query('\\frac'); assert.match(h.api.guideContent(),/data-source-formula="math:p2:b1"/);
  h.api.language('en'); assert.match(h.api.guideContent(),/Slide expression/);
  assert.equal(JSON.stringify(h.api.read()),before);
  assert.equal(h.pending.length,0);
});

test('source formulas stay within cited knowledge pages and do not duplicate existing equations', () => {
  const h=setup(), material=guideFixture(h), section=h.api.read().guide.sections[0];
  for(const page of material.pages) {
    page.quality={structured:true}; page.blocks=[{id:page.id+':b1',kind:'formula',text:`x=${page.number}`}];
  }
  assert.deepEqual(Array.from(h.api.sourceFormulas(section),item=>item.page.id),['math:p2']);
  section.formulas=[{latex:' x = 2 ',evidence:'structured'}];
  assert.equal(h.api.sourceFormulas(section).length,0);
  section.formulas=[]; material.exercises=[{source_id:'math:p2'}];
  assert.equal(h.api.sourceFormulas(section).length,0);
  material.exercises=[]; section.coverage[0].disposition='exercise';
  assert.equal(h.api.sourceFormulas(section).length,0);
  section.coverage[0].disposition='knowledge'; material.understanding={status:'parsing'};
  assert.equal(h.api.sourceFormulas(section).length,0);
});

test('module teaching places a formula inside its chosen paragraph with meaning, symbols and conditions', () => {
  const h=setup(), section=layeredFixture(h), point=section.points[0];
  section.teaching_schema_version=1;
  point.reading_blocks=[
    {kind:'definition',text_zh:'先认识这个概念。',text_en:'Introduce the concept.',formula_indices:[]},
    {kind:'application',text_zh:'用标准化比较不同分布的位置。',text_en:'Compare positions by standardizing.',formula_indices:[0]},
    {kind:'connection',text_zh:'再连接标准正态表。',text_en:'Then connect to the standard normal table.',formula_indices:[]}
  ];
  const before=JSON.stringify(h.api.read());
  const html=h.api.guideContent();
  const start=html.indexOf('data-reading-kind="application"'), end=html.indexOf('data-reading-kind="connection"');
  const paragraph=html.slice(start,end);
  assert.match(paragraph,/pw-teaching-equation/);
  assert.match(html,/pw-module-intro/);
  assert.match(html,/理解密度函数的符号/);
  assert.match(paragraph,/katex/);
  assert.match(paragraph,/pw-equation-reading/);
  assert.match(paragraph,/符号释义/);
  assert.match(paragraph,/适用条件：/);
  assert.equal((html.match(/class="pw-teaching-equation"/g)||[]).length,section.formulas.length);
  assert.doesNotMatch(html,/pw-source-formulas|<h3>公式与符号/);
  h.api.language('en'); assert.match(h.api.guideContent(),/Symbol meanings/);
  h.api.reading('overview'); assert.match(h.api.guideContent(),/class="pw-point-detail" hidden/);
  assert.equal(JSON.stringify(h.api.read()),before);
  assert.equal(h.pending.length,0);
});

test('legacy equations are assigned once to the narrowest cited concept and filtered by search', () => {
  const h=setup(), material=guideFixture(h), section=h.api.read().guide.sections[0];
  section.points[0].title_zh='分布定义'; section.points[0].source_ids=['math:p2','math:p3'];
  section.points.push({...section.points[0],title_zh:'均值与方差',title_en:'Moments',source_ids:['math:p2']});
  material.pages[1].quality={structured:true};
  material.pages[1].blocks=[{id:'math:p2:b1',kind:'formula',text:String.raw`E(X)=\mu`,inline:true}];
  const html=h.api.guideContent();
  assert.equal((html.match(/data-source-formula=/g)||[]).length,1);
  assert.ok(html.indexOf('data-source-formula=')>html.indexOf('id="pw-point-section_1-2"'));
  h.api.query('分布定义'); assert.doesNotMatch(h.api.guideContent(),/data-source-formula=/);
  section.formulas=[{latex:'UNSAFE',evidence:'needs_review',source_ids:['math:p2']}];
  section.points[0].reading_blocks=[{kind:'definition',text_zh:'说明',text_en:'Explain',formula_indices:[0,99,-1,'0']}];
  assert.doesNotThrow(()=>h.api.guideContent());
  assert.doesNotMatch(h.api.guideContent(),/UNSAFE/);
});

test('practice prompts and source answers allow math rendering while student drafts stay literal', () => {
  const h=setup(), material=sourceFixture(h);
  const prompt=String.raw`Example\nWhen \(X\sim N(1,4)\), \(\mu=1\).\n\[f(x)=\frac{1}{2\sqrt{2\pi}}e^{-\frac{(x-1)^2}{8}}\] <img src=x onerror=alert(1)>`;
  h.api.read().practice_exercises=[{id:'q1',material_id:material.id,filename:material.filename,source_id:'math:p3',source_ids:['math:p3'],prompt,has_reference_answer:true}];
  h.api.read().attempts=[{exercise_id:'q1',verdict:'correct',feedback_zh:'已保存',feedback_en:'Saved',reference_answer:String.raw`\(\mu=1\)`}];
  h.api.draft('q1',String.raw`My proof: \(\sigma=2\)`);
  const html=h.api.practicePage();
  assert.match(html,/<div class="pw-exercise-prompt">/);
  assert.match(html,/<div class="pw-exercise-reference">/);
  assert.doesNotMatch(html,/<pre[^>]*>[\s\S]*?\\\(/);
  assert.match(html,/&lt;img src=x/); assert.doesNotMatch(html,/<img src=x/);
  assert.match(html,/<textarea[^>]*>[\s\S]*?My proof: \\\(\\sigma=2\\\)[\s\S]*?<\/textarea>/);
  assert.equal(h.pending.length,0);
});

function layeredFixture(h) {
  guideFixture(h);
  const section = JSON.parse(fs.readFileSync(path.join(__dirname, 'fixtures/layered_section.json'), 'utf8').replaceAll('sample:p1', 'math:p2'));
  section.id = 'section_1'; section.source_ids = ['math:p2'];
  section.review = { summary_zh: '已核对来源。<script>alert(1)</script>', summary_en: 'Checked against the source.',
    checks: ['source_alignment', 'symbols', 'solution_steps', 'learning_path'].map(aspect => ({ aspect, result: 'pass', note_zh: '未发现问题。', note_en: 'No issue found.' })) };
  h.api.read().guide.sections = [section];
  return section;
}

test('knowledge teaching lists points and formulas while examples live in practice', () => {
  const h = setup(); const section = layeredFixture(h);
  h.api.read().practice_exercises = [{id: 'guide_q_test', source_id: 'math:p2', source_ids: ['math:p2'], material_id: 'math',
    filename: 'math.pdf', prompt: 'Find the interval probability', has_reference_answer: false, guide_examples: section.worked_examples}];
  const html = h.api.guidePage();
  assert.match(html, /符号释义/);
  assert.match(html, /前往例题练习/);
  assert.match(html, /模型复核摘要/);
  assert.doesNotMatch(html, /pw-layer-card|pw-solution-steps|最终结果|68.26%/);
  assert.match(html, /&lt;script&gt;alert\(1\)&lt;\/script&gt;/);
  assert.doesNotMatch(html, /<script>/);
  h.api.query('6826'); assert.match(h.api.guideContent(), /未找到匹配知识点/);
  h.api.query('');
  const practice = h.api.practicePage();
  assert.match(practice, /最终结果/);
  assert.match(practice, /68.26%/);
  assert.match(practice, /data-draft="guide_q_test"/);
  assert.doesNotMatch(practice, /pw-worked-solution" open/);
  h.api.language('en');
  assert.match(h.api.practicePage(), /Apply symmetry and substitute/);
  assert.doesNotMatch(h.api.practicePage(), /应用对称性并代入已知值/);
});

test('uncertain evidence hides formula equations and empty legacy arrays remain compatible', () => {
  const h = setup(); const section = layeredFixture(h);
  section.formulas[0].evidence = 'needs_review'; section.formulas[0].latex = 'UNTRUSTED-FORMULA';
  section.worked_examples[0].status = 'needs_review'; section.worked_examples[0].steps[0].equation_latex = 'UNTRUSTED-EQUATION';
  assert.doesNotMatch(h.api.guideContent(), /UNTRUSTED-FORMULA|UNTRUSTED-EQUATION/);
  assert.match(h.api.guideContent(), /原式待核对/);
  guideFixture(h); assert.doesNotThrow(() => h.api.guideContent());
});

test('PDF image input defaults off and is passed only from the saved setting', async () => {
  const h = setup(); guideFixture(h);
  h.api.config({ provider: 'openai', apiKey: 'test-key', apiUrl: 'https://llm.example/v1', model: 'vision-model', usePageImages: true });
  assert.match(h.api.guidePage(), /PDF 原页辅助识别：已开启/);
  const running = h.api.generateGuide();
  assert.equal(JSON.parse(h.pending[0].options.body).model_config_override.use_page_images, true);
  h.respond(0, { ...h.api.read().guide, status: 'generating' });
  await new Promise(resolve => setTimeout(resolve, 0));
  h.respond(1, h.api.read()); await running;
  h.api.config({ provider: 'openai', apiKey: 'test-key', apiUrl: 'https://llm.example/v1', model: 'text-model' });
  assert.match(h.api.guidePage(), /PDF 原页辅助识别：未开启/);
});

test('guide generation opens key settings without spending a request when own key is absent', async () => {
  const h = setup(); guideFixture(h);
  h.api.config({ provider: 'mock', apiKey: 'unused-key', model: 'ignored' });
  await h.api.generateGuide();
  assert.equal(h.pending.length, 0);
  assert.equal(h.element('api-settings-btn').clicks, 1);
  assert.match(h.element('view-personal').innerHTML, /请先填写自己的 API Key/);
});

test('guide generation sends the saved key once and does not send it in URLs or HTML', async () => {
  const h = setup(); guideFixture(h);
  h.api.config({ provider: 'custom', apiKey: 'secret-own-key', apiUrl: 'https://llm.example/v1', model: 'student-model' });
  const generating = h.api.generateGuide();
  await h.api.generateGuide();
  assert.equal(h.pending.length, 1);
  const payload = JSON.parse(h.pending[0].options.body);
  assert.equal(payload.model_config_override.api_key, 'secret-own-key');
  assert.equal(payload.model_config_override.api_url, 'https://llm.example/v1');
  assert.equal(payload.restart, false);
  assert.equal(h.pending[0].url.includes('secret-own-key'), false);
  h.respond(0, { ...h.api.read().guide, status: 'generating' });
  await new Promise(setImmediate);
  const result = { ...h.api.read(), guide: { ...h.api.read().guide, status: 'ready' } };
  h.respond(1, result);
  await generating;
  assert.equal(h.api.read().guide.status, 'ready');
  assert.doesNotMatch(h.element('view-personal').innerHTML, /secret-own-key/);
});

test('a generation response cannot populate another account after identity switching', async () => {
  const h = setup(); guideFixture(h);
  h.api.config({ provider: 'custom', apiKey: 'secret', apiUrl: 'https://llm.example/v1', model: 'student-model' });
  const generating = h.api.generateGuide();
  h.api.seed(h.empty(), { id: 'other', name: 'Other', major: 'Math', is_demo: false });
  h.respond(0, { status: 'generating', sections: [{ private: 'prior account content' }] });
  await generating;
  assert.equal(h.api.read().guide, undefined);
  assert.equal(h.pending.length, 1);
});


test('lesson failures show settings actions and current host without exposing API credentials', () => {
  const h = setup(); const material = sourceFixture(h);
  Object.assign(material, { lessons: [], status: 'needs_model', analysis_note: 'HTTP 403', analyzed_pages: 0, readable_pages: 3 });
  h.api.config({ provider: 'openai', apiKey: 'secret-key', apiUrl: 'https://my-gateway.example/v1', model: 'my-model' });
  const html = h.api.lessonsPage();
  assert.match(html, /my-gateway.example/);
  assert.match(html, /my-model/);
  assert.match(html, /检查 API \/ 测试连接/);
  assert.match(html, /data-pw="settings"/);
  assert.doesNotMatch(html, /secret-key/);
  h.api.config({ provider: 'openai', apiKey: 'secret-key', apiUrl: 'https://user:secret-password@my-gateway.example/v1?key=secret-query', model: 'my-model' });
  assert.doesNotMatch(h.api.modelConnectionInfo(), /secret-password|secret-query/);
});

test('library offers named deletion and clears the guide using an authenticated DELETE only after confirmation', async () => {
  const h = setup(); const material = sourceFixture(h);
  Object.assign(material, { status: 'uploaded', warnings: [], lessons: [], filename: 'notes <script>.txt', analysis_note: '', readable_pages: 2, exercises: [] });
  assert.match(h.api.materialsPage(), /删除资料/);
  assert.match(h.api.materialsPage(), /清空课程知识库/);
  h.api.requestDeletion(material.id);
  assert.equal(h.pending.length, 0);
  assert.match(h.api.deletionDialog(), /notes &lt;script&gt;\.txt/);
  assert.match(h.api.deletionDialog(), /无法撤销/);
  assert.match(h.api.deletionDialog(), /知识点大全也会清除/);
  const oldPoll = h.api.refreshCourse();
  const removing = h.api.confirmDeletion();
  await h.api.confirmDeletion();
  assert.equal(h.pending.length, 2);
  assert.equal(h.pending[1].options.method, 'DELETE');
  assert.match(h.pending[1].url, /\/materials\/math$/);
  h.respond(1, h.empty()); await removing;
  h.respond(0, { ...h.empty(), materials: [material] }); await oldPoll;
  assert.equal(h.api.read().materials.length, 0);
  assert.equal(h.api.deletionDialog(), '');
  assert.doesNotMatch(h.api.materialsPage(), /用一份示例|sample|清空课程知识库/);
});

test('clear-library endpoint preserves a failed deletion for retry and cannot update another identity', async () => {
  const h = setup(); sourceFixture(h);
  h.api.requestDeletion(null);
  const failed = h.api.confirmDeletion();
  assert.match(h.pending[0].url, /\/courses\/course\/materials$/);
  h.respond(0, { detail: '请等待生成完成。' }, 409); await failed;
  assert.equal(h.api.read().materials.length, 1);
  assert.match(h.element('view-personal').innerHTML, /请等待生成完成/);
  h.api.requestDeletion(null);
  const retry = h.api.confirmDeletion();
  h.api.seed(h.empty(), { id: 'other', name: 'Other', major: 'Physics' });
  h.respond(1, { ...h.empty(), materials: [], course: { id: 'deleted-course' } }); await retry;
  assert.equal(h.api.read().course.id, 'course');
  assert.equal(h.api.profile().id, 'other');
});

test('running model tasks cannot open a deletion confirmation', () => {
  const h = setup(); const material = sourceFixture(h);
  material.status = 'analyzing';
  h.api.requestDeletion(material.id); assert.equal(h.api.deletionDialog(), '');
  material.status = 'ready'; h.api.read().guide = { status: 'generating' };
  h.api.requestDeletion(null); assert.equal(h.api.deletionDialog(), '');
});

test('early teaching drafts appear before review with an explicit warning and source links', () => {
  const h = setup(); layeredFixture(h);
  const guide = h.api.read().guide;
  const draft = { ...guide.sections[0], review: undefined, review_pending: true };
  guide.sections = []; guide.draft_sections = [draft];
  Object.assign(guide, { status: 'generating', phase: 'processing', concurrency: 2,
    completed_batches: 0, active_batches: [{ index: 1, phase: 'reviewing' }, { index: 2, phase: 'reading' }] });
  const html = h.api.guidePage();
  assert.match(html, /草稿待复核/);
  assert.match(html, /尚待模型复核/);
  assert.match(html, /1 批完整草稿待复核/);
  assert.match(html, /正在并行整理与复核/);
  assert.match(html, /最多 2 批并行/);
  assert.match(html, /第 1 批：复核公式与解答/);
  assert.match(html, /data-id="math:p2"/);
  assert.doesNotMatch(html, /模型复核摘要/);
  guide.sections = [{ ...draft, review_pending: false }]; guide.draft_sections = [];
  assert.doesNotMatch(h.api.guideContent(), /草稿待复核|尚待模型复核/);
});

test('drafts and out-of-order completed batches render once in original source order', () => {
  const h = setup(); layeredFixture(h);
  const base = h.api.read().guide.sections[0];
  h.api.read().guide.sections = [{ ...base, id: 'section_2', title_zh: 'SECOND BATCH' }];
  h.api.read().guide.draft_sections = [{ ...base, id: 'section_1', title_zh: 'FIRST DRAFT', review_pending: true },
    { ...base, id: 'section_2', title_zh: 'DUPLICATED DRAFT', review_pending: true }];
  const html = h.api.guideContent();
  assert.ok(html.indexOf('FIRST DRAFT') < html.indexOf('SECOND BATCH'));
  assert.doesNotMatch(html, /DUPLICATED DRAFT/);
  assert.equal((html.match(/data-guide-section="section_1"/g) || []).length, 1);
});

test('speed measurements distinguish actual elapsed time from a serial replay estimate', () => {
  const h = setup(); layeredFixture(h);
  const guide = h.api.read().guide;
  guide.status = 'ready';
  guide.performance = { measured_requests: 5, successful_requests: 5, elapsed_seconds: 100,
    serial_equivalent_seconds: 260, overlap_factor: 2.6, peak_concurrency: 4,
    first_draft_seconds: 20.5, first_review_seconds: 35.2 };
  const html = h.api.guidePage();
  assert.match(html, /首份完整草稿：20.5 秒/);
  assert.match(html, /实际总用时 100.0 秒/);
  assert.match(html, /串行相加约 260.0 秒/);
  assert.match(html, /并行重叠系数 2.60×/);
  assert.match(html, /重放估算/);
  assert.match(html, /不代表与旧版本或其他 Agent 的直接对照/);
  guide.status = 'generating';
  assert.doesNotMatch(h.api.guidePage(), /并行重叠系数/);
});

test('completed text guide clearly reports pending formula layouts in both languages', () => {
  const h = setup(); guideFixture(h);
  const guide = h.api.read().guide;
  guide.status = 'ready';
  guide.sections[0].layout_review_source_ids = ['math:p2', 'math:p2'];
  const html = h.api.guidePage();
  assert.match(html, /1 页公式布局待核验/);
  assert.match(html, /公式布局待核验/);
  assert.match(html, /Existing notes need formula review/);
  assert.match(html, /data-id="math:p2"/);
  h.api.language('en');
  const content = h.api.guideContent();
  assert.match(content, /Existing notes need formula review/);
  assert.doesNotMatch(content, /本节原页公式布局尚未核验/);
});

test('pending practice questions preserve writing without revealing uncertain solutions', () => {
  const h = setup(); const section = layeredFixture(h);
  section.worked_examples[0].status = 'needs_review';
  section.worked_examples[0].answer_zh = 'UNVERIFIED_ANSWER';
  h.api.read().practice_exercises = [{ id: 'guide_q_pending', source_id: 'math:p2', source_ids: ['math:p2'],
    material_id: 'math', filename: 'math.pdf', prompt: 'Original question', needs_review: true,
    has_reference_answer: false, guide_examples: section.worked_examples }];
  h.api.draft('guide_q_pending', 'my unfinished proof');
  const html = h.api.practicePage();
  assert.match(html, /my unfinished proof/);
  assert.match(html, /暂不自动判分/);
  assert.match(html, /暂不提供确定解答/);
  assert.doesNotMatch(html, /UNVERIFIED_ANSWER/);
});


test('clear reading keeps the conclusion first, stable concept anchors and compact source labels', () => {
  const h = setup(); guideFixture(h);
  const section = h.api.read().guide.sections[0];
  section.points.push({ ...section.points[0], title_zh: '概率与面积', title_en: 'Probability and area', takeaway_zh: '概率对应面积。' });
  let html = h.api.guideContent();
  assert.ok(html.indexOf('核心结论') < html.indexOf('衡量分散程度。'));
  assert.match(html, /id="pw-point-section_1-2"/);
  assert.match(html, /data-id="pw-point-section_1-2" data-section="section_1"/);
  assert.match(html, /aria-label="查看 math.pdf · 第 2 页 原文"/);
  assert.doesNotMatch(html, /ENGLISH GUIDE/);
  h.api.query('Probability and area'); html = h.api.guideContent();
  assert.match(html, /id="pw-point-section_1-2"/);
  assert.doesNotMatch(html, /id="pw-point-section_1-1"/);
  assert.match(html, /<span class="pw-point-number">02<\/span>/);
});

test('structured teaching explains meaning and conditions in both languages, safely', () => {
  const h = setup(); guideFixture(h);
  h.api.read().guide.sections[0].points[0].reading_blocks = [
    {kind: 'definition', text_zh: '标准差衡量分散程度。', text_en: 'Standard deviation measures spread.'},
    {kind: 'conditions', text_zh: '标准差必须 > 0。<script>', text_en: 'The standard deviation must be positive.'}
  ];
  let html = h.api.guideContent();
  assert.match(html, /<h4>是什么<\/h4>/); assert.match(html, /<h4>适用条件<\/h4>/);
  assert.match(html, /必须 &gt; 0。&lt;script&gt;/); assert.doesNotMatch(html, /<script>/);
  h.api.query('positive'); assert.doesNotMatch(h.api.guideContent(), /未找到匹配知识点/);
  h.api.language('en'); html = h.api.guideContent();
  assert.match(html, /<h4>Conditions<\/h4>/); assert.match(html, /must be positive/);
  assert.doesNotMatch(html, /标准差必须/);
});

test('legacy explanations keep every sentence, decimals and multiline mathematical expressions intact', () => {
  const h = setup();
  const formula = String.raw`\(a。b
+ 1.25\)`;
  const text = `第一句。公式是${formula}。条件：标准差大于0。`;
  const parts = h.api.guideSentences(text);
  assert.equal(parts.length, 3); assert.equal(parts.join(''), text);
  assert.equal(h.api.guideSentences('The value is 1.25. Check the units.').length, 2);
  const dollars = '$$a。b\n+c$$';
  assert.equal(h.api.guideSentences(`公式${dollars}。下一句。`)[0], `公式${dollars}。`);
});

test('overview mode remains reversible without a network request or losing source citations', () => {
  const h = setup(); guideFixture(h);
  h.api.reading('overview'); let html = h.api.guideContent();
  assert.match(html, /class="pw-point-detail" hidden/); assert.match(html, /核心结论/);
  assert.match(html, /data-id="math:p2"/);
  h.api.reading('detail'); html = h.api.guideContent();
  assert.doesNotMatch(html, /class="pw-point-detail" hidden/);
  assert.match(html, /衡量分散程度/); assert.equal(h.pending.length, 0);
});


test('concept navigation opens its parent and focuses the anchored concept', async () => {
  const h = setup(); guideFixture(h);
  const section = h.element('pw-guide-section_1'), point = h.element('pw-point-section_1-1');
  point.scrollIntoView = () => { point.scrolled = true; };
  point.focus = () => { point.focused = true; };
  await h.api.handleAction('guide-point', {dataset: {section: 'section_1', id: 'pw-point-section_1-1'}});
  assert.equal(section.open, true); assert.equal(point.focused, true); assert.equal(point.scrolled, true);
});

test('locally clarified points retain original explanations and label old model reviews as historical', () => {
  const h = setup(); const section = layeredFixture(h);
  const point = section.points[0];
  section.reading_edited_at = '2026-11-14T10:00:00Z'; h.api.read().guide.reading_edited_at = section.reading_edited_at;
  point.reading_edited = true;
  point.reading_original = {pitfalls_zh: '原先的边界提醒。', pitfalls_en: 'Original limitation.'};
  point.explanation_zh = '保留的原解释 <script>';
  point.reading_blocks = [{kind:'definition', text_zh:'清晰的新定义。', text_en:'A clear definition.'}];
  const html = h.api.guidePage();
  assert.match(html, /已按原讲解整理为清晰版/);
  assert.match(html, /整理前的模型复核记录/);
  assert.match(html, /清晰化后的文字尚未重新进行模型复核/);
  assert.match(html, /清晰的新定义/);
  assert.match(html, /对照原生成讲解/);
  assert.match(html, /保留的原解释 &lt;script&gt;/);
  assert.match(html, /原先的边界提醒/);
  assert.doesNotMatch(html, /pw-point-original" open|<script>/);
});

test('normal illustrations are embedded inside the matching note and survive search and language changes', () => {
  const h = setup(); guideFixture(h);
  const section = h.api.read().guide.sections[0], base = section.points[0];
  section.title_zh = '正态分布';
  section.points = [
    { ...base, title_zh: '标准差怎样影响曲线', title_en: 'How standard deviation affects the curve' },
    { ...base, title_zh: '区间概率：两个累计量之差', title_en: 'Interval probability' },
    { ...base, title_zh: '标准化的两步：平移与缩放', title_en: 'Two steps: shifting and scaling' }
  ];
  const before = JSON.stringify(h.api.read());
  const html = h.api.guideContent();
  assert.equal((html.match(/class="pw-note-diagram"/g) || []).length, 3);
  const first = html.indexOf('class="pw-note-diagram"');
  assert.ok(first > html.lastIndexOf('id="pw-point-section_1-1"'));
  assert.ok(first < html.lastIndexOf('id="pw-point-section_1-2"'));
  h.api.query('Interval probability');
  const filtered = h.api.guideContent();
  assert.equal((filtered.match(/class="pw-note-diagram"/g) || []).length, 1);
  assert.match(filtered, /data-diagram-mode="probability"/);
  assert.match(filtered, /id="pw-point-section_1-2"/);
  h.api.language('en'); assert.match(h.api.guideContent(), /Read probability as area/);
  assert.equal(JSON.stringify(h.api.read()), before);
  assert.equal(h.pending.length, 0);
});

const nextTurn = () => new Promise(setImmediate);
const ownConfig = {apiKey:'test-key', apiUrl:'https://llm.example/v1', model:'test-model', provider:'compatible', usePageImages:false};

test('structured source blocks escape uploaded text and expose only authenticated region paths', () => {
  const h=setup(), material=sourceFixture(h), page=material.pages[0];
  page.blocks=[{id:page.id+':b1',kind:'text',text:'<img src=x onerror=alert(1)>',box:[.1,.1,.9,.3]},
    {id:page.id+':b2',kind:'formula',text:'z=\\frac{x-\\mu}{\\sigma}',box:[.1,.4,.9,.6]}];
  page.quality={structured:true};
  material.quality={ocr_used:true,unresolved_symbols:0};
  const html=h.api.sourceBlock(page,material);
  assert.match(html,/&lt;img/); assert.doesNotMatch(html,/<img src=x/);
  assert.match(html,/data-block="math:p1:b2"/);
  assert.match(h.api.sourceButton(page.id+':b2'),/原文区域/);
  const viewer=h.api.sourceViewer(material);
  assert.match(viewer,/已使用本机 OCR/);
  assert.doesNotMatch(viewer,/未启用扫描/);
  assert.equal(h.pending.length,0);
});

test('selecting another local parser sends one request and preserves the course on failure', async () => {
  const h=setup(); sourceFixture(h);
  const pending=h.api.understandDocument('math','mineru');
  await h.api.understandDocument('math','docling');
  assert.equal(h.pending.length,1);
  assert.match(h.pending[0].url,/\/understand\?engine=mineru$/);
  assert.doesNotMatch(h.pending[0].options.body,/api_key/);
  h.respond(0,{detail:'模型尚未安装'},503); await pending;
  assert.equal(h.api.read().materials[0].id,'math');
  assert.match(h.element('view-personal').innerHTML,/模型尚未安装/);
  h.api.abortRequests();
});

test('upload opens the outline and sends no generation request even with an API key', async () => {
  const h = setup(); h.api.config(ownConfig);
  const data = h.empty();
  data.materials = [{id:'one',filename:'lecture.pdf',pages:[],exercises:[],warnings:[],readable_pages:0}];
  const uploading = h.api.uploadFiles([{name:'lecture.pdf',size:10}]);
  assert.match(h.pending[0].url, /filename=lecture\.pdf&quick=true$/);
  h.respond(0, {id:'one'}, 201); await nextTurn();
  h.respond(1, data); await nextTurn();
  h.respond(2, {courses:[]}); await uploading;
  assert.equal(h.pending.length, 3);
  const html = h.element('view-personal').innerHTML;
  assert.match(html, /data-id="outline">学习大纲/);
  assert.match(html, /查找课件原文/);
  assert.doesNotMatch(html, /data-id="(?:guide|lessons)"|生成 AI 双语精讲|test-key/);
});

test('switching identity stops an in-progress upload from opening the old outline', async () => {
  const h = setup();
  const uploading = h.api.uploadFiles([{name:'one.txt',size:10},{name:'two.txt',size:10}]);
  h.api.seed(h.empty(), {id:'other',name:'Other',major:'History'});
  h.respond(0, {id:'one'}, 201); await uploading;
  assert.equal(h.pending.length, 1);
  assert.equal(h.api.profile().id, 'other');
});

test('outline opens linked source pages and saves mastery, with read-only controls for public readers', async () => {
  const h = setup(), data = h.empty();
  data.materials = [{
    id:'file', filename:'lecture.pptx', readable_pages:2, page_count:2, exercises:[],
    pages:[{id:'file:p1',kind:'slide',number:1,title:'First',text:'Opening slide'},
      {id:'file:p2',kind:'slide',number:2,title:'Second',text:'Decision making'}],
    outline_points:[{id:'topic',title:'<Decision>',source_id:'file:p2',mastered:false}],
  }];
  h.api.seed(data);
  await h.api.handleAction('outline-file',{dataset:{id:'file'}});
  h.api.outlineQuery('DECISION');
  assert.match(h.api.outlinePage(), /data-pw="outline-page" data-id="file:p2"/);
  assert.match(h.api.outlineResults(data.materials[0]), /Decision making/);
  assert.doesNotMatch(h.api.outlineResults(data.materials[0]), /Opening slide/);
  const source = h.element('pw-outline-source').firstElementChild = {};
  const workspace = h.element('view-personal').innerHTML;
  await h.api.handleAction('outline-page',{id:'pw-outline-next',dataset:{id:'file:p2'}});
  assert.equal(h.element('view-personal').innerHTML, workspace);
  assert.equal(h.element('pw-outline-page-picker').value, 'file:p2');
  assert.equal(h.element('pw-outline-next').disabled, true);
  assert.equal(h.element('pw-outline-prev').dataset.id, 'file:p1');
  assert.equal(source.textContent, 'Decision making');
  assert.match(h.api.outlinePage(), /pw-source-file:p2/);
  assert.match(h.api.outlinePage(), /&lt;Decision&gt;/);
  const saving = h.api.saveOutlinePoint('topic',{mastered:true});
  assert.equal(h.pending[0].options.method,'PATCH');
  h.respond(0,{...data.materials[0].outline_points[0],mastered:true});
  await saving;
  assert.match(h.api.outlinePage(), /已掌握 1 \/ 1 个知识点/);
  h.api.readonly('public');
  assert.doesNotMatch(h.api.outlinePage(), /data-pw="outline-(?:edit|master)"|id="pw-outline-form"|<progress/);
  await h.api.saveOutlinePoint('topic',{mastered:false});
  assert.equal(h.pending.length,1);
});

test('a running guide prevents uploads without making a request', async () => {
  const h=setup(); h.api.read().guide={status:'generating'};
  await h.api.uploadFiles([{name:'one.txt',size:10}]);
  assert.equal(h.pending.length,0); assert.match(h.element('view-personal').innerHTML,/完成后再添加/);
  h.api.abortRequests();
});

test('source figures use authenticated binary access, retry, and cannot leak into another account', async () => {
  const h=setup(); h.storage.set('smartstudy_personal_sessions', JSON.stringify({student:'token'}));
  const material=sourceFixture(h); material.pages[0].figures=[{id:'p1_figure1',kind:'pdf_crop'}];
  const key=material.id+':p1_figure1';
  const loading=h.api.loadNoteFigure(key);
  assert.match(h.pending[0].url,/\/figures\/p1_figure1$/);
  assert.equal(h.pending[0].options.headers.Authorization,'Bearer token');
  h.respond(0,{detail:'暂不可用'},503); await loading;
  assert.match(h.api.figureBody(key),/重试加载原图/);
  const retry=h.api.loadNoteFigure(key);
  h.pending[1].resolve({ok:true,blob:async()=>({type:'image/png'})}); await retry;
  assert.match(h.api.figureBody(key),/src="blob:preview"/);
  assert.equal(h.pending.length,2);
  h.api.abortRequests();
  const late=h.api.loadNoteFigure(key);
  h.api.seed(h.empty(),{id:'other',name:'Other',major:'Math'});
  h.pending[2].resolve({ok:true,blob:async()=>({type:'image/png'})}); await late;
  assert.doesNotMatch(h.api.figureBody(key),/blob:preview/);
});

test('new diagram-schema notes render source-linked diagrams without title-based normal guesses', () => {
  const h=setup(); guideFixture(h);
  const section=h.api.read().guide.sections[0]; section.visual_schema_version=1;
  section.points[0].title_zh='正态分布区间概率';
  section.points[0].diagrams=[{kind:'flow',evidence:'illustration',title_zh:'先后关系',title_en:'Sequence',
    reading_zh:'按箭头阅读。',takeaway_zh:'输入经过处理后输出。',source_ids:section.points[0].source_ids,
    nodes:[{id:'a',label_zh:'输入'},{id:'b',label_zh:'输出'}],edges:[{from_id:'a',to_id:'b'}]}];
  const html=h.api.guideContent();
  assert.match(html,/先后关系/); assert.match(html,/这张图怎么看/);
  assert.doesNotMatch(html,/data-diagram-mode=/); assert.equal(h.pending.length,0);
});

test('retrying a stale guide after an upload requests incremental reuse', async () => {
  const h=setup(); guideFixture(h); h.api.config(ownConfig);
  h.api.read().guide.stale=true; h.api.read().guide.status='ready';
  const generating=h.api.generateGuide();
  assert.equal(JSON.parse(h.pending[0].options.body).restart,false);
  h.respond(0,{status:'ready',sections:[],completed_batches:1,total_batches:1}); await nextTurn();
  h.respond(1,h.empty()); await generating;
});

test('explicit curriculum upgrade restarts old stale notes', async () => {
  const h=setup(); guideFixture(h); h.api.config(ownConfig);
  Object.assign(h.api.read().guide, {stale:true,status:'ready',curriculum_upgrade_available:true});
  assert.match(h.api.guidePage(), /按知识模块重新生成/);
  const generating=h.api.generateGuide(true);
  assert.equal(JSON.parse(h.pending[0].options.body).restart,true);
  h.respond(0,{status:'ready',sections:[],completed_batches:1,total_batches:1}); await nextTurn();
  h.respond(1,h.empty()); await generating;
});


test('public reading hides write controls and never exposes saved answers', async () => {
  const h = setup(), data = h.empty();
  data.materials = [{id:'m', filename:'lecture.txt', readable_pages:1, pages:[{id:'m:p1'}], exercises:[]}];
  data.practice_exercises = [{id:'q1', material_id:'m', filename:'lecture.txt', prompt:'Public question', source_ids:['m:p1'], guide_examples:[]}];
  data.attempts = [{exercise_id:'q1', answer:'PRIVATE ANSWER'}];
  h.api.seed(data); h.api.readonly('share_test');
  const html = h.api.coursePage();
  assert.match(html, /1 道公开例题/);
  assert.doesNotMatch(html, /data-pw="(?:upload|answer|ask|edit-profile|generate-guide)"/);
  assert.doesNotMatch(html, /PRIVATE ANSWER|textarea|已作答/);
  await h.api.handleAction('answer', {dataset:{id:'q1'}});
  await h.api.handleAction('delete-material', {dataset:{id:'m'}});
  await assert.rejects(h.api.request('/courses/course/practice', {method:'POST'}), /只允许浏览/);
  assert.equal(h.pending.length, 0);
});

test('public reading requests use the public route without a personal session', async () => {
  const h = setup();
  h.storage.set('smartstudy_personal_sessions', JSON.stringify({student:'private-token'}));
  h.api.readonly('share_test');
  const request = h.api.request('/courses/course');
  assert.equal(h.pending[0].url, 'http://localhost/api/workspace/public/profiles/share_test/courses/course');
  assert.equal(h.pending[0].options.headers.Authorization, undefined);
  h.respond(0, {read_only:true});
  await request;
});

test('sharing saves an explicit choice and displays the returned link only on success', async () => {
  const h = setup();
  const request = h.api.changeSharing(true);
  assert.equal(h.pending[0].options.method, 'PATCH');
  assert.equal(h.pending[0].url, 'http://localhost/api/workspace/sharing');
  assert.deepEqual(JSON.parse(h.pending[0].options.body), {is_public:true});
  h.respond(0, {profile:{id:'student',name:'Test Student',major:'CS',avatar:'T',is_demo:false,is_public:true,public_id:'share_test'}});
  await request;
  assert.match(h.api.sharingPanel(), /\/\?public=share_test/);
  const revoke = h.api.changeSharing(false);
  h.respond(1, {profile:{id:'student',name:'Test Student',major:'CS',avatar:'T',is_demo:false,is_public:false,public_id:'share_test'}});
  await revoke;
  assert.doesNotMatch(h.api.sharingPanel(), /href=/);
});

test('sharing response from an old account never changes the active profile', async () => {
  const h = setup();
  const request = h.api.changeSharing(true);
  h.api.seed(h.empty(), {id:'other', name:'Other', major:'CS',is_demo:false});
  h.respond(0, {profile:{id:'student',name:'Old',is_public:true,public_id:'share_old'}});
  await request;
  assert.equal(h.api.profile().id, 'other');
  assert.doesNotMatch(h.api.sharingPanel(), /share_old/);
});

test('Chinese core remains readable in English mode without pretending translation or review is finished', () => {
  const h = setup(); guideFixture(h);
  const guide = h.api.read().guide;
  const core = JSON.parse(JSON.stringify(guide.sections[0]));
  function stripEnglish(value) {
    if (Array.isArray(value)) return value.map(stripEnglish);
    if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value)
      .filter(([key]) => !key.endsWith('_en')).map(([key, val]) => [key, stripEnglish(val)]));
    return value;
  }
  Object.assign(guide, { status: 'generating', completed_batches: 0, sections: [],
    core_previews: [{...stripEnglish(core), content_stage: 'core', review_pending: true,
      teaching_schema_version: 1, visual_schema_version: 1}],
    active_batches: [{index: 1, phase: 'enriching'}] });
  for (const language of ['zh', 'both', 'en']) {
    h.api.language(language);
    const html = h.api.guidePage();
    assert.match(html, /核心可读/);
    assert.match(html, /尚未完成模型复核/);
    assert.match(html, /衡量分散程度/);
    assert.match(html, /data-id="math:p2"/);
    assert.doesNotMatch(html, /undefined|A measure of spread/);
    if (language !== 'zh') assert.match(html, /英文对照尚未生成/);
  }
  guide.draft_sections = [{ ...core, title_zh: '完整补充后的讲解', review_pending: true }];
  assert.doesNotMatch(h.api.guideContent(), /英文对照尚未生成/);
  assert.equal((h.api.guideContent().match(/data-guide-section="section_1"/g) || []).length, 1);
});

test('chapter priority requests are serialized and latest chapter wins, public readers only navigate', async () => {
  const h = setup(); guideFixture(h);
  const guide = h.api.read().guide;
  guide.status = 'generating'; guide.generation_id = 'run';
  guide.curriculum = {modules: ['one', 'two', 'three'].map((id, i) => ({id, title_zh: id, title_en: id,
    objective_zh: '', objective_en: '', concepts: [], prerequisites: [], batch_indexes: [i]}))};
  h.element('pw-guide-content').dataset = {};
  await h.api.handleAction('guide-module', {dataset: {id: 'one'}});
  await h.api.handleAction('guide-module', {dataset: {id: 'two'}});
  await h.api.handleAction('guide-module', {dataset: {id: 'three'}});
  assert.equal(h.pending.length, 1);
  assert.match(h.pending[0].url, /\/guide\/priority$/);
  assert.equal(JSON.parse(h.pending[0].options.body).module_id, 'one');
  h.respond(0, {module_id: 'one'}); await new Promise(resolve => setTimeout(resolve, 0));
  assert.equal(h.pending.length, 2);
  assert.equal(JSON.parse(h.pending[1].options.body).module_id, 'three');
  h.respond(1, {module_id: 'three'}); await new Promise(resolve => setTimeout(resolve, 0));
  h.api.readonly('public');
  await h.api.handleAction('guide-module', {dataset: {id: 'two'}});
  assert.equal(h.pending.length, 2);
});

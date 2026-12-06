/* Run with: node --test tests/frontend_requests.test.cjs (no npm dependencies). */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { test } = require("node:test");

const source = fs.readFileSync(
  process.env.SMARTSTUDY_APP_JS || path.join(__dirname, "../frontend/app.js"), "utf8"
);

class Element {
  constructor() {
    this.style = {};
    this.dataset = {};
    this.children = [];
    this.textContent = "";
    this.classes = new Set();
    this.classList = {
      add: name => this.classes.add(name),
      remove: name => this.classes.delete(name),
      toggle: (name, enabled) => enabled ? this.classes.add(name) : this.classes.delete(name)
    };
  }
  set innerHTML(value) { this.html = value; this.children = []; }
  get innerHTML() { return this.html || ""; }
  appendChild(child) { this.children.push(child); }
  append(child) { this.children.push(child); }
  prepend(child) { this.children.unshift(child); }
  querySelector() { return null; }
  querySelectorAll() { return []; }
  setAttribute() {}
  after() {}
  replaceChildren() { this.children = []; }
  focus() {}
  addEventListener(name, listener) { (this.listeners ||= {})[name] = listener; }
  click() { return this.listeners?.click?.({ target: this }); }
}

function setup(saved = {}) {
  const elements = new Map();
  const element = id => {
    if (!elements.has(id)) elements.set(id, new Element());
    return elements.get(id);
  };
  const pending = [];
  const storage = new Map(Object.entries(saved));
  const session = new Map();
  const timers = new Map();
  let nextTimer = 0;
  const context = vm.createContext({
    console: { log() {}, warn() {} },
    AbortController, Event,
    sessionStorage: { getItem: key => session.get(key) || null, setItem: (key, value) => session.set(key, value), removeItem: key => session.delete(key) },
    localStorage: { getItem: key => storage.get(key) || null, setItem: (key, value) => storage.set(key, value), removeItem: key => storage.delete(key) },
    window: { location: { origin: "http://localhost", protocol: "http:" }, addEventListener() {} },
    document: {
      addEventListener() {},
      dispatchEvent() {},
      getElementById: element,
      documentElement: element("documentElement"),
      createElement: () => new Element(),
      querySelector: element,
      body: element("body"),
      querySelectorAll: selector => selector === ".quiz-option-card"
        ? element("options-container").children : []
    },
    setTimeout: callback => { timers.set(++nextTimer, callback); return nextTimer; },
    clearTimeout: id => timers.delete(id),
    // Deliberately allow late results after cancellation to exercise the guard too.
    fetch: (url, options = {}) => new Promise((resolve, reject) => {
      pending.push({ url, options, signal: options.signal, resolve, reject });
    })
  });
  const run = code => vm.runInContext(code, context);
  vm.runInContext(fs.readFileSync(path.join(__dirname, "../frontend/i18n.js"), "utf8"), context);
  vm.runInContext(source, context);
  run('state.currentSubject = "se"; loadQuestion();');
  return {
    run, element, pending, timers, storage,
    answer: (correct = true) => run(`handleSelectOption(
      getCurrentQuestion().options.find(option => option.isCorrect === ${correct}),
      getCurrentQuestion())`),
    expire: () => { for (const callback of [...timers.values()]) callback(); }
  };
}

function respond(request, body) {
  request.resolve({ ok: true, json: async () => body });
}

test("a legacy custom name sharing a demo ID opens personal recovery", () => {
  const h = setup();
  h.run(`window.PersonalWorkspace = { profiles: () => [], activate: profile => { window.activated = profile; } };
    applyStudentProfile({ id: "50106070", name: "Henry", role: "BSc BMIS · 学生档案", avatar: "H" });`);
  assert.equal(h.run("state.currentUser.name"), "Henry");
  assert.equal(h.run("window.activated.workspace_type"), "personal");
  assert.equal(h.run("window.activated.needs_reauthentication"), true);
});

test("legacy restoration reuses a saved personal profile instead of a demo ID", () => {
  const h = setup();
  h.run(`window.PersonalWorkspace = {
    profiles: () => [{ id: "STU-personal", name: "Henry", is_demo: false, workspace_type: "personal" }],
    activate: profile => { window.activated = profile; }
  }; applyStudentProfile({ id: "50106070", name: "Henry", avatar: "H" });`);
  assert.equal(h.run("window.activated.id"), "STU-personal");
  assert.equal(h.run("window.activated.needs_reauthentication"), undefined);
});

test("the single Wu sample normalizes across both languages", () => {
  const h = setup();
  const profiles = h.run("Object.values(DEMO_STUDENTS_CONFIG).flat().map(resolveStudentProfile)");
  assert.equal(profiles.length, 2);
  assert.equal(profiles.some(profile => profile.needs_reauthentication), false);
});

test("new authenticated profiles keep their identity and workspace flags", () => {
  const h = setup();
  h.run(`window.PersonalWorkspace = { activate: profile => { window.activated = profile; } };
    applyStudentProfile({ id: "STU-personal", name: "Henry", major: "BMIS", role: "BMIS",
      is_demo: false, workspace_type: "personal", avatar: "H" });`);
  assert.equal(h.run("window.activated.id"), "STU-personal");
  assert.equal(h.run("window.activated.major"), "BMIS");
  assert.equal(h.run("window.activated.needs_reauthentication"), undefined);
});

test("legacy custom identity renders recovery with no request for the shared demo ID", () => {
  const h = setup();
  h.run(fs.readFileSync(path.join(__dirname, "../frontend/workspace.js"), "utf8"));
  h.run('applyStudentProfile({id:"50106070",name:"Henry",role:"学生档案",avatar:"H"})');
  assert.equal(h.element("body").classes.has("is-personal"), true);
  assert.match(h.element("view-personal").innerHTML, /Henry，请恢复你的个人档案/);
  assert.match(h.element("view-personal").innerHTML, /登录并恢复个人空间/);
  assert.equal(h.pending.length, 0);
});

test("remembering a login response routes a new profile to the blank personal dashboard", async () => {
  const h = setup();
  h.run(fs.readFileSync(path.join(__dirname, "../frontend/workspace.js"), "utf8"));
  h.run(`window.PersonalWorkspace.remember({session_token:"valid-session",user:{
    id:"STU-new",name:"New Student",role:"Computer Science",major:"Computer Science",
    avatar:"N",is_demo:false,workspace_type:"personal"}});
    applyStudentProfile(window.PersonalWorkspace.profiles()[0]);`);
  assert.equal(h.pending.length, 1);
  assert.equal(h.pending[0].url, "http://localhost/api/workspace");
  respond(h.pending[0], { courses: [] });
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(h.element("body").classes.has("is-personal"), true);
  assert.match(h.element("view-personal").innerHTML, /New Student，从第一门课程开始/);
  assert.match(h.element("view-personal").innerHTML, /添加第一门课程/);
  assert.doesNotMatch(h.element("view-personal").innerHTML, /恢复你的个人档案/);
});

test("switching questions discards a diagnosis that arrives after cancellation", async () => {
  const h = setup();
  const answer = h.answer();
  h.run("state.currentQIndex = 1; loadQuestion();");
  const stem = h.element("q-stem").textContent;
  respond(h.pending[0], { is_correct: true });
  await answer;
  assert.equal(h.pending[0].signal?.aborted, true);
  assert.equal(h.element("q-stem").textContent, stem);
  assert.equal(h.element("diagnostic-drawer").style.display, "none");
  assert.equal(h.element("diagnostic-drawer").innerHTML, "");
});

test("revisiting an answered question keeps its saved feedback and discards a late failure", async () => {
  const h = setup();
  const answer = h.answer();
  h.run("loadQuestion();");
  const savedFeedback = h.element("diagnostic-drawer").innerHTML;
  h.pending[0].reject(new Error("old network failure"));
  await answer;
  assert.match(savedFeedback, /离线/);
  assert.equal(h.element("diagnostic-drawer").innerHTML, savedFeedback);
  assert.equal(h.run("state.hasAnswered"), true);
});

test("switching during response body parsing also discards stale diagnosis", async () => {
  const h = setup();
  let release;
  const body = new Promise(resolve => { release = resolve; });
  const answer = h.answer();
  h.pending[0].resolve({ ok: true, json: () => body });
  await Promise.resolve();
  h.run("state.currentQIndex = 1; loadQuestion();");
  release({ is_correct: true });
  await answer;
  assert.equal(h.element("diagnostic-drawer").innerHTML, "");
});

test("normal diagnosis updates once despite duplicate clicks and clears timeout", async () => {
  const h = setup();
  const answer = h.answer();
  await h.answer();
  assert.equal(h.pending.length, 1);
  respond(h.pending[0], { is_correct: true, socratic_guidance: "Normal answer" });
  await answer;
  assert.match(h.element("diagnostic-drawer").innerHTML, /Normal answer/);
  assert.equal(h.run("state.stats"), undefined);
  assert.equal(h.run("state.radar"), undefined);
  assert.equal(h.timers.size, 0);
});

test("diagnosis timeout uses local feedback and reset permits another attempt", async () => {
  const h = setup();
  const answer = h.answer();
  h.pending[0].signal?.addEventListener("abort", () =>
    h.pending[0].reject(new Error("timeout")));
  h.expire();
  assert.equal(h.pending[0].signal?.aborted, true);
  await answer;
  assert.equal(h.element("diagnostic-drawer").className, "diagnostic-drawer success");
  assert.match(h.element("diagnostic-drawer").innerHTML, /离线/);
  await h.run("restartPractice();");
  assert.equal(h.element("practice-progress-bar").value, 0);
  assert.equal(h.run("state.practiceRounds[0].attempts.length"), 1);
  const retry = h.answer();
  respond(h.pending[1], { is_correct: true });
  await retry;
  assert.equal(h.timers.size, 0);
});

test("an untouched round has no fabricated statistics or report requests", () => {
  const h = setup();
  for (const lang of ["zh", "en", "zh"]) {
    h.run(`state.lang = window.SiteI18n.setLanguage("${lang}"); renderPracticeReport();`);
    assert.match(h.element("practice-report-content").textContent,
      lang === "zh" ? /还没有作答记录/ : /There are no answers/);
  }
  assert.equal(h.pending.length, 0);
});

test("a wrong answer is saved before diagnosis and survives reload, language change, and a new round", async () => {
  const h = setup();
  const answer = h.answer(false);
  assert.equal(h.element("practice-progress-bar").value, 5);
  const reloaded = setup(Object.fromEntries(h.storage));
  reloaded.run('applyLanguage("en"); renderPracticeReport();');
  assert.equal(reloaded.element("practice-progress-bar").value, 5);
  assert.equal(reloaded.run("state.hasAnswered"), true);
  assert.equal(reloaded.element("options-container").children[0].classes.has("wrong"), true);
  assert.match(reloaded.element("practice-report-content").innerHTML, /Scrum|Waterfall/);
  assert.match(reloaded.element("practice-report-content").innerHTML, /Your answer: A ·/);
  assert.equal(reloaded.pending.length, 0);
  await reloaded.run("restartPractice()");
  assert.equal(reloaded.element("practice-progress-bar").value, 0);
  reloaded.run("state.reportRound = 1; renderPracticeReport()");
  assert.match(reloaded.element("practice-report-content").innerHTML, /ended before completion/);
  assert.match(reloaded.element("practice-report-content").innerHTML, /Your answer: A ·/);
  respond(h.pending[0], { is_correct: false });
  await answer;
});

test("question IDs and choice keys are stable across languages for the whole bank", () => {
  const h = setup();
  assert.equal(h.run(`practiceBank.every(({ id, subject, index }) => {
    const zh = DB_ZH[subject].questions[index];
    const en = DB_EN[subject].questions[index];
    return en.id === id && en.options.every((option, index) =>
      option.key === zh.options[index].key && option.isCorrect === zh.options[index].isCorrect);
  })`), true);
});

test("all accounts use the fixed bank and a queued answer only changes its owner's report", async () => {
  const h = setup();
  h.run(`window.enter = (id, name) => applyStudentProfile({ id, name, major: "CS", is_demo: false, workspace_type: "personal" });
    window.enter("henry", "Henry");
    window.bankIds = activePracticeRound().questionIds.join(",");
    window.navigator = { locks: { request(name, operation) {
      return new Promise(resolve => { window.commitAnswer = () => resolve(operation()); });
    } } };`);
  const answer = h.answer();
  h.run('window.enter("jimmy", "Jimmy"); window.commitAnswer(); renderPracticeReport();');
  await answer;
  assert.equal(h.run("activePracticeRound().questionIds.join(',') === window.bankIds"), true);
  assert.equal(h.run("activePracticeRound().attempts.length"), 0);
  assert.equal(h.pending.length, 0);
  h.run('window.enter("henry", "Henry")');
  assert.equal(h.run("activePracticeRound().attempts.length"), 1);
  h.run("applyStudentProfile(getDemoStudents()[0])");
  assert.equal(h.run("activePracticeRound().attempts.length"), 0);
});

test("question navigation does not claim an unrecorded daily practice total", () => {
  const h = setup();
  for (const lang of ["zh", "en"]) {
    h.run(`state.lang = "${lang}"; loadQuestion();`);
    assert.doesNotMatch(h.element("q-counter").textContent, /今日已练|Practiced Today/i);
  }
});

test('saved endpoint and model restore independently of an API key', () => {
  const h = setup({ smartstudy_apiurl: 'https://my-provider.example/v1', smartstudy_model: 'my-model' });
  assert.equal(h.run('state.apiConfig.apiKey'), '');
  assert.equal(h.run('state.apiConfig.apiUrl'), 'https://my-provider.example/v1');
  assert.equal(h.run('state.apiConfig.model'), 'my-model');
  const fresh = setup();
  assert.equal(fresh.run('state.apiConfig.apiUrl'), '');
  assert.equal(fresh.run('state.apiConfig.model'), '');
});

test('changing compatible provider preserves the key endpoint and model as one configuration', () => {
  const h = setup({ smartstudy_apikey: 'own-key', smartstudy_apiurl: 'https://gateway.example/v1', smartstudy_model: 'own-model' });
  h.run('initApiModal()');
  for (const provider of ['openai', 'dashscope', 'gemini', 'mock', 'openai']) {
    h.element('api-provider-select').value = provider;
    h.element('api-provider-select').listeners.change();
    assert.equal(h.element('api-key-input').value, 'own-key');
    assert.equal(h.element('api-url-input').value, 'https://gateway.example/v1');
    assert.equal(h.element('api-model-input').value, 'own-model');
  }
  h.element('save-api-btn').click();
  assert.equal(h.run('state.apiConfig.apiUrl'), 'https://gateway.example/v1');
});

test('connection testing refuses incomplete endpoint/model without sending the key', async () => {
  const h = setup({ smartstudy_apikey: 'own-key' });
  h.run('initApiModal()');
  await h.element('test-api-btn').click();
  assert.equal(h.pending.length, 0);
  assert.match(h.element('api-test-feedback').textContent, /HTTPS 接口地址与模型名称/);
});

for (const endpoint of ['https://quanzil.com/v1', 'https://quanzil.com/v1/', ' https://quanzil.com/v1/chat/completions/ ']) {
  test(`compatible connection test handles address ${endpoint}`, async () => {
    const h = setup({ smartstudy_apikey: 'test-key', smartstudy_apiurl: endpoint, smartstudy_model: 'service-model' });
    h.run('initApiModal()');
    const testing = h.element('test-api-btn').click();
    assert.equal(h.pending.length, 1);
    assert.equal(h.pending[0].url, 'https://quanzil.com/v1/chat/completions');
    respond(h.pending[0], { choices: [{ message: { content: 'pong' } }] });
    await testing;
    assert.match(h.element('api-test-feedback').textContent, /连通性测试成功/);
  });
}

test('connection test rejects a website or non-chat response with HTTP 200', async () => {
  const h = setup({ smartstudy_apikey: 'test-key', smartstudy_apiurl: 'https://quanzil.com/v1/chat/completions', smartstudy_model: 'service-model' });
  h.run('initApiModal()');
  const testing = h.element('test-api-btn').click();
  respond(h.pending[0], { website: 'welcome' });
  await testing;
  assert.match(h.element('api-test-feedback').textContent, /未返回标准聊天结果/);
  assert.equal(h.element('api-test-feedback').className, 'api-status-banner error');
});

test('personal connection test passes full endpoint to local backend unchanged', async () => {
  const h = setup({ smartstudy_apikey: 'test-key', smartstudy_apiurl: 'https://quanzil.com/v1/chat/completions', smartstudy_model: 'service-model' });
  h.run('state.currentUser = {id: "student", is_demo: false}; initApiModal()');
  const testing = h.element('test-api-btn').click();
  assert.equal(h.pending[0].url, 'http://localhost/api/workspace/model/test');
  const payload = JSON.parse(h.pending[0].options.body);
  assert.equal(payload.model_config_override.api_url, 'https://quanzil.com/v1/chat/completions');
  respond(h.pending[0], { connected: true, message: '模型连接成功' });
  await testing;
  assert.equal(h.element('api-test-feedback').textContent, '模型连接成功');
});

test('legacy key migrates to tab session and no persistent key remains', () => {
  const h = setup({ smartstudy_apikey: 'test-only-key', smartstudy_apiurl: 'https://llm.example/v1', smartstudy_model: 'test' });
  assert.equal(h.run('state.apiConfig.apiKey'), 'test-only-key');
  assert.equal(h.run('sessionStorage.getItem("smartstudy_apikey")'), 'test-only-key');
  assert.equal(h.run('localStorage.getItem("smartstudy_apikey")'), null);
  h.run('initApiModal()');
  h.element('api-key-input').value = 'new-test-only-key';
  h.element('save-api-btn').click();
  assert.equal(h.run('sessionStorage.getItem("smartstudy_apikey")'), 'new-test-only-key');
  assert.equal(h.run('localStorage.getItem("smartstudy_apikey")'), null);
  h.element('cancel-api-btn').click();
  assert.equal(h.element('api-key-input').value, '');
});

test('chat treats pasted HTML and model tags as inert text', () => {
  const h = setup();
  h.run('appendChatMessage("user", "<img src=x onerror=alert(1)>")');
  const user = h.element('chat-msgs-container').children.at(-1);
  assert.match(user.innerHTML, /&lt;img/);
  assert.doesNotMatch(user.innerHTML, /<img/);
  h.run('appendChatMessage("tutor", "Safe explanation", "<script>alert(1)</script>")');
  const tutor = h.element('chat-msgs-container').children.at(-1);
  assert.match(tutor.innerHTML, /&lt;script&gt;/);
  assert.doesNotMatch(tutor.innerHTML, /<script>/);
});

test("comparison feedback is bilingual for every answer without changing the selected mode or answer", () => {
  const h = setup();
  h.element("sandbox-feedback-box").querySelector = () => null;
  for (const mode of ["traditional", "smartstudy"]) {
    for (const answer of ["A", "B", "C"]) {
      h.run(`SANDBOX_STATE.mode = "${mode}"; SANDBOX_STATE.selectedOption = "${answer}";
        window.SiteI18n.setLanguage("en"); renderSandboxFeedback();`);
      const english = h.element("sandbox-feedback-box").innerHTML.replace(/<!--.*?-->/gs, "");
      assert.doesNotMatch(english, /\p{Script=Han}|sandbox\.[ABC]\./u);
      assert.match(english, mode === "smartstudy" ? /Sample feedback steps/ : /Traditional mode/);
      h.run('window.SiteI18n.setLanguage("zh"); renderSandboxFeedback();');
      assert.match(h.element("sandbox-feedback-box").innerHTML, /[\u4e00-\u9fff]/u);
      assert.equal(h.run("SANDBOX_STATE.selectedOption"), answer);
      assert.equal(h.run("SANDBOX_STATE.mode"), mode);
    }
  }
});

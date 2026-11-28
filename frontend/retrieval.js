"use strict";

const byId = id => document.getElementById(id);
const apiBase = window.location.origin;
let language = window.SiteI18n.language;
let catalogue = [];
let current = null;
let revision = 0;
let catalogueRevision = 0;
let comparisonRevision = 0;
let lessonController = null;
let comparisonController = null;
let practiceController = null;
let questionIndex = 0;
let attempts = [];
let firstCorrect = [];
let solved = [];
let liveAvailable = false;
let availabilityKnown = false;

const t = key => window.SiteI18n.t(`retrieval.${key}`);
function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}
function applyLanguage() {
  window.SiteI18n.render();
  document.title = t("title");
  byId("language-button").textContent = language === "zh" ? "English" : "中文";
  byId("query").placeholder = t("placeholder");
  updateModelAvailability();
}
async function request(path, body, controller = new AbortController()) {
  const response = await fetch(`${apiBase}/api/retrieval/${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.any([controller.signal, AbortSignal.timeout(15000)]),
  });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}
function setStatus(key, error = false) {
  byId("request-status").textContent = key ? t(key) : "";
  byId("request-status").className = `request-status${error ? " error" : ""}`;
}
function invalidate() {
  revision += 1;
  comparisonRevision += 1;
  [lessonController, comparisonController, practiceController].forEach(controller => controller?.abort());
  current = null;
  byId("results").hidden = true;
  byId("empty-state").hidden = true;
  byId("comparison-results").hidden = true;
  byId("generation-note").textContent = "";
  byId("compare-button").disabled = false;
  byId("run-comparison").disabled = false;
  document.querySelectorAll(".topic-card").forEach(button => button.setAttribute("aria-pressed", "false"));
}
async function loadCatalogue() {
  const version = ++catalogueRevision;
  catalogue = [];
  byId("catalogue-retry").hidden = true;
  byId("lesson-catalogue").replaceChildren();
  try {
    const data = await request(`lessons?language=${language}`);
    if (version !== catalogueRevision) return;
    catalogue = data.lessons;
    catalogue.forEach((lesson, index) => {
      const button = element("button", "topic-card");
      button.type = "button";
      button.dataset.topic = lesson.id;
      button.setAttribute("aria-pressed", "false");
      button.append(element("span", "topic-number", `${t("topicPrefix")} 0${index + 1}`), element("strong", "", lesson.title), element("span", "topic-goal", lesson.goal));
      button.addEventListener("click", () => { byId("query").value = lesson.query; openLesson(); });
      byId("lesson-catalogue").append(button);
    });
    byId("corpus-status").textContent = t("catalogueCount");
  } catch (error) {
    if (version !== catalogueRevision) return;
    byId("corpus-status").textContent = t("catalogueFailed");
    byId("catalogue-retry").hidden = false;
  }
}
function updateModelAvailability() {
  byId("live-option").disabled = !liveAvailable;
  byId("model-availability").textContent = t(!availabilityKnown ? "unknownKey" : liveAvailable ? "hasKey" : "noKey");
  if (!liveAvailable) byId("generation-mode").value = "template";
}
async function loadAvailability() {
  try { liveAvailable = Boolean((await request("corpus")).live_key_configured); availabilityKnown = true; }
  catch (error) { liveAvailable = false; availabilityKnown = false; }
  updateModelAvailability();
}
function citationLinks(ids) {
  const links = element("div", "citations");
  ids.forEach(id => {
    const index = current?.retrieval.evidence.findIndex(fact => fact.node.id === id) ?? -1;
    const label = language === "zh" ? `依据 ${index + 1}` : `Source ${index + 1}`;
    const button = element("button", "citation", label);
    button.type = "button";
    button.setAttribute("aria-label", `${t("sourceCitation")} ${id}`);
    button.addEventListener("click", () => {
      byId("source-details").open = true;
      const fact = byId(`fact-${id}`);
      fact?.focus({ preventScroll: true });
      scrollToContent(fact, "center");
    });
    links.append(button);
  });
  return links;
}
function scrollToContent(node, block = "start") {
  node?.scrollIntoView({ block, behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}
function renderBlock(target, block, heading = "h3") {
  target.replaceChildren(element(heading, "", block.title), element("p", "block-body", block.body), citationLinks(block.citations));
}
function renderLesson(data) {
  current = data;
  const lesson = data.lesson;
  byId("lesson-title").textContent = lesson.title;
  byId("lesson-goal").textContent = lesson.goal;
  byId("lesson-scope").textContent = lesson.scope;
  byId("result-query").textContent = t("matched") + data.query;
  document.querySelectorAll(".topic-card").forEach(button => button.setAttribute("aria-pressed", String(button.dataset.topic === lesson.id)));
  renderBlock(byId("takeaway"), lesson.takeaway);
  byId("vocabulary").replaceChildren();
  lesson.vocabulary.forEach(block => { const card = element("article"); renderBlock(card, block, "h4"); byId("vocabulary").append(card); });
  byId("explanation-steps").replaceChildren();
  lesson.steps.forEach((block, index) => {
    const step = element("article", "step"); step.id = `step-${index}`;
    renderBlock(step, block, "h4");
    step.prepend(element("span", "step-number", String(index + 1)));
    byId("explanation-steps").append(step);
  });
  renderBlock(byId("worked-example"), lesson.example);
  renderBlock(byId("misconception"), lesson.misconception);
  renderEvidence(data);
  resetPractice();
  byId("results").hidden = false;
  byId("source-details").open = false;
  byId("experiment-details").open = false;
  byId("lesson-title").focus({ preventScroll: true });
  scrollToContent(byId("results"));
}
async function openLesson() {
  const query = byId("query").value.trim();
  invalidate();
  if (!query) { setStatus("blank", true); byId("query").focus(); return; }
  const version = revision;
  lessonController = new AbortController();
  byId("compare-button").disabled = true;
  setStatus("loading");
  try {
    const data = await request("learn", { query, language }, lessonController);
    if (version !== revision) return;
    if (data.status === "ready") { renderLesson(data); setStatus("ready"); }
    else {
      byId("empty-message").textContent = t(data.status) || t("unavailable");
      byId("empty-state").hidden = false;
      setStatus("");
    }
  } catch (error) {
    if (version === revision) setStatus("loadFailed", true);
  } finally {
    if (version === revision) byId("compare-button").disabled = false;
  }
}
function resetPractice() {
  practiceController?.abort();
  questionIndex = 0;
  attempts = current.lesson.questions.map(() => 0);
  firstCorrect = current.lesson.questions.map(() => false);
  solved = current.lesson.questions.map(() => false);
  byId("practice-summary").hidden = true;
  byId("practice-form").hidden = false;
  renderQuestion();
}
function renderQuestion() {
  const question = current.lesson.questions[questionIndex];
  byId("practice-progress").textContent = `${t("questionPrefix")}${questionIndex + 1}${t("questionSuffix")}`;
  const fieldset = byId("practice-question");
  fieldset.disabled = false;
  fieldset.replaceChildren(element("legend", "", question.prompt));
  question.options.forEach(option => {
    const label = element("label", "option");
    const input = document.createElement("input");
    input.type = "radio"; input.name = "practice-option"; input.value = option.id; input.required = true;
    input.addEventListener("change", () => {
      byId("check-answer").disabled = false;
      byId("practice-feedback").hidden = true;
      byId("review-step").hidden = true;
    });
    label.append(input, element("span", "", `${option.id}. ${option.text}`));
    fieldset.append(label);
  });
  byId("check-answer").disabled = true;
  byId("check-answer").textContent = t("check");
  byId("practice-feedback").hidden = true;
  byId("review-step").hidden = true;
  byId("next-question").hidden = true;
}
async function checkAnswer(event) {
  event.preventDefault();
  const selected = byId("practice-question").querySelector("input:checked");
  if (!selected || !current || solved[questionIndex]) return;
  const version = revision;
  const index = questionIndex;
  practiceController = new AbortController();
  byId("check-answer").disabled = true;
  byId("practice-question").disabled = true;
  byId("check-answer").textContent = t("checking");
  try {
    const data = await request("practice", { lesson_id: current.lesson.id, question_id: current.lesson.questions[index].id, option_id: selected.value, language }, practiceController);
    if (version !== revision) return;
    if (attempts[index] === 0) firstCorrect[index] = data.is_correct;
    attempts[index] += 1;
    solved[index] = data.is_correct;
    const feedback = byId("practice-feedback");
    feedback.className = `practice-feedback${data.is_correct ? " correct" : ""}`;
    feedback.replaceChildren(element("strong", "", t(data.is_correct ? "correct" : "incorrect")), element("p", "", data.feedback), citationLinks(data.citations));
    feedback.hidden = false;
    byId("review-step").hidden = false;
    byId("review-step").dataset.step = String(data.review_step);
    byId("next-question").hidden = !data.is_correct;
    byId("next-question").textContent = t(index === current.lesson.questions.length - 1 ? "finish" : "next");
    byId("check-answer").textContent = t(data.is_correct ? "correct" : "retryAnswer");
    byId("practice-question").disabled = data.is_correct;
    byId("check-answer").disabled = data.is_correct;
  } catch (error) {
    if (version !== revision) return;
    const feedback = byId("practice-feedback");
    feedback.className = "practice-feedback";
    feedback.textContent = t("practiceError"); feedback.hidden = false;
    byId("practice-question").disabled = false;
    byId("check-answer").disabled = false;
    byId("check-answer").textContent = t("check");
  }
}
function nextQuestion() {
  if (!current || !solved[questionIndex]) return;
  if (questionIndex + 1 < current.lesson.questions.length) {
    questionIndex += 1; renderQuestion();
    byId("practice-progress").tabIndex = -1;
    byId("practice-progress").focus();
    return;
  }
  byId("practice-form").hidden = true;
  byId("practice-feedback").hidden = true;
  byId("review-step").hidden = true;
  byId("next-question").hidden = true;
  const summary = byId("practice-summary");
  summary.replaceChildren(element("h4", "", t("completed")), element("p", "", `${t("firstScore")}${firstCorrect.filter(Boolean).length} / ${firstCorrect.length}`), element("p", "", t("summaryNote")));
  const restart = element("button", "quiet", t("restart")); restart.type = "button"; restart.addEventListener("click", resetPractice);
  summary.append(restart); summary.hidden = false;
  summary.tabIndex = -1; summary.focus();
}
function renderEvidence(data) {
  byId("evidence-count").textContent = `${data.retrieval.evidence.length} ${t("usedCount")} ${data.used_fact_ids.length} ${t("factUnit")}`;
  byId("retrieval-message").textContent = t("graphSummary");
  byId("evidence-list").replaceChildren();
  data.retrieval.evidence.forEach(fact => {
    const used = data.used_fact_ids.includes(fact.node.id);
    const card = element("article", `evidence-item${used ? "" : " unused"}`); card.id = `fact-${fact.node.id}`; card.tabIndex = -1;
    card.append(element("span", "used-label", t(used ? "used" : "unused")), element("h4", "", `${fact.node.label} [${fact.node.id}]`), element("p", "", fact.node.text), element("code", "", t("path") + fact.path_nodes.join(" → ")), element("p", "", t("matchedTerms") + fact.matched_terms.join(", ")), element("code", "", t("source") + fact.node.source), element("p", "", fact.node.source_note));
    byId("evidence-list").append(card);
  });
  const names = {
    "docs.riscv.org": "RISC-V Privileged Architecture · §12.3.2",
    "cvw.cac.cornell.edu": "Cornell University · Cache associativity",
    "www.cs.cornell.edu": "Cornell University · Computer architecture",
    "www.cs.umd.edu": "University of Maryland · Data hazards",
    "notes.cs61c.org": "UC Berkeley CS61C · Data hazards",
  };
  byId("reference-list").replaceChildren();
  data.lesson.references.forEach(source => {
    const url = new URL(source);
    if (url.protocol !== "https:") return;
    const link = element("a", "", names[url.hostname] || url.hostname);
    link.href = url.href; link.target = "_blank"; link.rel = "noopener noreferrer";
    const li = element("li"); li.append(link); byId("reference-list").append(li);
  });
  renderGraph(data.retrieval);
}
function svgElement(name, attributes, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", name);
  Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, String(value)));
  if (text !== undefined) node.textContent = text;
  return node;
}
function renderGraph(retrieval) {
  const svg = byId("evidence-graph"); svg.replaceChildren();
  const positions = new Map();
  retrieval.evidence.forEach((fact, index) => positions.set(fact.node.id, index === 0 ? [150, 130] : [650, 45 + (index - 1) * 85]));
  const defs = svgElement("defs", {});
  const marker = svgElement("marker", { id: "relation-arrow", viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 5, markerHeight: 5, orient: "auto-start-reverse" });
  marker.append(svgElement("path", { d: "M0 0 L10 5 L0 10 Z", fill: "#7298b7" })); defs.append(marker); svg.append(defs);
  retrieval.relations.forEach(edge => {
    const from = positions.get(edge.source), to = positions.get(edge.target);
    if (!from || !to) return;
    const direction = to[0] > from[0] ? 1 : -1;
    svg.append(svgElement("line", { x1: from[0] + direction * 94, y1: from[1], x2: to[0] - direction * 96, y2: to[1], stroke: "#557a9b", "stroke-width": 1.5, "marker-end": "url(#relation-arrow)" }));
    svg.append(svgElement("text", { x: 400, y: (from[1] + to[1]) / 2 - 9, fill: "#8da9c6", "text-anchor": "middle", "font-size": 11 }, edge.relation));
  });
  retrieval.evidence.forEach(fact => {
    const [x, y] = positions.get(fact.node.id);
    svg.append(svgElement("rect", { x: x - 94, y: y - 24, width: 188, height: 48, rx: 10, fill: fact.distance === 0 ? "#1d3f51" : "#182b43", stroke: "#537688" }));
    svg.append(svgElement("text", { x, y: y + 4, fill: "#dbe8f9", "text-anchor": "middle", "font-size": 13 }, fact.node.id));
  });
}
async function runComparison() {
  if (!current) return;
  const version = revision;
  const comparisonVersion = ++comparisonRevision;
  comparisonController?.abort(); comparisonController = new AbortController();
  byId("run-comparison").disabled = true;
  byId("comparison-results").hidden = true;
  byId("generation-note").textContent = t("comparisonLoading");
  try {
    const data = await request("compare", { query: current.query, generation_mode: byId("generation-mode").value }, comparisonController);
    if (version !== revision || comparisonVersion !== comparisonRevision) return;
    byId("baseline-response").textContent = data.baseline.text;
    byId("graph-response").textContent = data.graph_rag.text;
    byId("baseline-model").textContent = data.baseline.model_used;
    byId("graph-model").textContent = data.graph_rag.model_used;
    byId("baseline-prompt").textContent = JSON.stringify(JSON.parse(data.baseline.prompt), null, 2);
    byId("graph-prompt").textContent = JSON.stringify(JSON.parse(data.graph_rag.prompt), null, 2);
    byId("raw-generation-note").textContent = data.generation_note;
    byId("limitation").textContent = data.limitation;
    byId("generation-note").textContent = t(data.generation_mode_used === "live" ? "comparisonLive" : data.generation_mode_requested === "live" ? "comparisonFallback" : "comparisonTemplate");
    byId("comparison-results").hidden = false;
  } catch (error) {
    if (version === revision && comparisonVersion === comparisonRevision) byId("generation-note").textContent = t("comparisonError");
  } finally {
    if (version === revision && comparisonVersion === comparisonRevision) byId("run-comparison").disabled = false;
  }
}
byId("retrieval-form").addEventListener("submit", event => { event.preventDefault(); openLesson(); });
byId("query").addEventListener("input", () => { invalidate(); setStatus(""); });
byId("practice-form").addEventListener("submit", checkAnswer);
byId("next-question").addEventListener("click", nextQuestion);
byId("review-step").addEventListener("click", () => {
  const step = byId(`step-${byId("review-step").dataset.step}`);
  document.querySelectorAll(".step").forEach(node => node.classList.remove("reviewing"));
  step?.classList.add("reviewing");
  if (step) { step.tabIndex = -1; step.focus({ preventScroll: true }); scrollToContent(step, "center"); }
});
byId("run-comparison").addEventListener("click", runComparison);
byId("catalogue-retry").addEventListener("click", loadCatalogue);
byId("generation-mode").addEventListener("change", () => {
  comparisonRevision += 1;
  comparisonController?.abort();
  byId("run-comparison").disabled = false;
  byId("comparison-results").hidden = true;
  byId("generation-note").textContent = "";
});
async function changeLanguage(nextLanguage) {
  const lessonId = current?.lesson.id;
  invalidate(); setStatus("");
  language = window.SiteI18n.setLanguage(nextLanguage);
  applyLanguage();
  const version = revision;
  await loadCatalogue();
  if (version !== revision) return;
  const lesson = catalogue.find(item => item.id === lessonId);
  if (lesson) { byId("query").value = lesson.query; openLesson(); }
}
byId("language-button").addEventListener("click", () => changeLanguage(language === "zh" ? "en" : "zh"));
window.addEventListener("pageshow", () => {
  const saved = window.SiteI18n.savedLanguage();
  if (saved !== language) changeLanguage(saved);
});
applyLanguage();
loadCatalogue();
loadAvailability();

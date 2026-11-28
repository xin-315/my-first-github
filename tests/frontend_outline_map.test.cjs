const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const { runInNewContext } = require("node:vm");

const window = {};
runInNewContext(readFileSync(join(__dirname, "../frontend/outline-map.js"), "utf8"), { window });
const { suggestions, dataFor } = window.OutlineMap;
const page = (number, title, body) => ({ id: "lecture:p" + number, number, title, text: title + "\n" + body });

test("concept labels fit the node and keep their evidence and parent branch", () => {
  const material = { pages: [
    page(20, "1.1.4 Strategic Business Objectives of Information Systems (1 of 2)",
      "A firm's ability to use technology can determine its ability to implement corporate strategy."),
    page(25, "Improved Decision Making", "Accurate information reduces errors such as misallocation of resources."),
  ] };
  const [branch, decision] = suggestions(material);
  assert.equal(branch.title, "Strategic Business Objectives");
  assert.equal(decision.source_id, "lecture:p25");
  assert.match(decision.content, /misallocation of resources/);
  const { mind } = dataFor("Lecture_01.pdf", [], [branch, decision], new Map(), "Suggested topics");
  const nodes = new Map(mind.data.map(node => [node.id, node]));
  assert.equal(nodes.get(branch.id).topic, branch.title);
  assert.equal(nodes.get(decision.id).parentid, branch.id);
});

test("course noise and prose do not become titles, but a supported definition supplies a concept", () => {
  const material = { pages: [
    page(1, "Learning Objectives", "Understand how storage systems work and describe their main features."),
    page(2, "A technique that can save storage space when copies are made",
      "The approach is useful when only part of a file changes after each save."),
    page(3, "What is copy-on-write?", "A shared block is copied only when a program attempts to modify it."),
    page(4, "这项技术可以减少重复读取的开销",
      "写回缓存：修改后的数据先保存在缓存中，之后再写入底层存储。"),
  ] };
  const result = suggestions(material);
  assert.equal(result.length, 2);
  assert.equal(result[0].title, "copy-on-write");
  assert.equal(result[1].title, "写回缓存");
});

test("candidate translation keeps the original section, selected node identity and source page", () => {
  const material = { pages: [
    page(10, "1.2 Tree Traversals", ""),
    page(11, "Preorder Traversal", "Visit the root and then traverse its children in order."),
  ] };
  const [source] = suggestions(material);
  const sectionId = "outline-section:Tree Traversals";
  const zh = {
    [JSON.stringify([source.title, source.content])]: { title: "先序遍历", content: "先访问根节点，再依次遍历子节点。" },
    [JSON.stringify([source.section, ""])]: { title: "树的遍历", content: "" },
  };
  try {
    window.SiteI18n = { localizedText: (item, field) => item[field + "_zh"] || item[field] };
    const [translated] = suggestions(material, { zh }, "zh");
    const { mind } = dataFor("week7.pptx", [], [translated], new Map([[sectionId, true]]), "课件候选");
    const section = mind.data.find(node => node.id === sectionId);
    const candidate = mind.data.find(node => node.id === source.id);
    assert.equal(section.topic, "树的遍历");
    assert.equal(section.expanded, true);
    assert.equal(candidate.topic, "先序遍历");
    assert.equal(candidate.parentid, sectionId);
    assert.equal(translated.content_zh, "先访问根节点，再依次遍历子节点。");
    assert.equal(translated.source_id, "lecture:p11");
    assert.equal(translated.title, source.title);
    assert.equal(window.OutlineMap.missingTranslations([translated], zh, "zh").size, 0);
  } finally {
    delete window.SiteI18n;
  }
});

test("the whole map waits for title and description translations across source types", () => {
  const { localizeMap } = window.OutlineMap;
  const study = { title: "Trees", title_zh: "树", nodes: [
    { id: "traversal", title: "Tree Traversal", title_zh: "树的遍历", content: "" },
    { id: "preorder", parent_id: "traversal", title: "Preorder", title_zh: "先序",
      content: "Visit the root first.", pages: [5] },
  ] };
  const key = JSON.stringify(["Preorder", "Visit the root first."]);
  assert.equal(localizeMap(study, [], [], {}, "zh").missing.size, 1);
  assert.equal(localizeMap(study, [], [], {
    [key]: { title: "先序", content: "Visit the root first." },
  }, "zh").missing.size, 1);
  const complete = localizeMap(study, [], [], {
    [key]: { title: "先序遍历", content: "先访问根节点。" },
  }, "zh");
  assert.equal(complete.missing.size, 0);
  assert.equal(complete.study.nodes[1].content_zh, "先访问根节点。");
  assert.equal(complete.study.nodes[1].parent_id, "traversal");
  assert.equal(complete.study.nodes[1].pages[0], 5);
  const manual = { title: "红黑树", content: "根节点为黑色。" };
  assert.equal(localizeMap(null, [manual], [], {}, "zh").missing.size, 0);
  assert.equal(localizeMap(null, [manual], [], {}, "en").missing.size, 1);
});

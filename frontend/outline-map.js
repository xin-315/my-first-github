/* Local outline suggestions and a plain-text jsMind view. */
window.OutlineMap = (() => {
  const noise = /(?:^|[\n])\s*(?:课程(?:介绍|目标|大纲|安排|评价)|学习目标|目录|参考文献|参考资料|致谢|谢谢|考试安排|course (?:overview|outline|objectives|intended learning outcomes|assessment|schedule)|learning (?:objectives|outcomes|materials)|table of contents|references(?:\s*\/\s*periodicals)?|bibliography|textbook\s*:|thank you|interactive session)/iu;
  const leading = /^(?:[\s•·●▪➢–—*]+|\(\d+\)\s*|\d+[.)、](?:\s+|(?=\p{Script=Han})))+/u;
  const sectionNumber = /^\s*(\d+(?:\.\d+)+)\.?\s+/u;
  const continuation = /\s*\(\s*\d+\s*(?:of|\/)\s*\d+\s*\)\s*$/iu;
  const normalized = value => value.normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");
  const clean = value => value.replace(leading, "").trim();
  const genericHeading = /^(?:examples?|remarks?|notes?|case study|summary|exercises?|checklist for managers|(?:chapter|lecture|figure|table|slide)(?:\s+\d+(?:\.\d+)*)?|第[零一二三四五六七八九十\d]+章|例[题子]?|案例|备注|小结|练习|原图页\s*\d+)$/iu;
  const sentenceLead = /^(?:how|why|what|who|when|where|this|these|there|it is|in order to|often|serve|address decision|support nonroutine|provide|helps?|increases?|enables?|please|如何|为什么|请|本页|这(?:是|些|项|种)|可以|用于)(?:\b|(?=\p{Script=Han}))/iu;
  const sentenceVerb = /\b(?:is|are|was|were|has|have|can|must|should|will|does|do)\b|(?:可以|能够|应当|必须|会导致)(?=\p{Script=Han})/iu;
  // Preserve the concept when a textbook phrases it as a question or a long caption.
  const conceptAliases = new Map([
    ["How Information Systems Are Transforming Business", "IT and Business Transformation"],
    ["What's New in Management Information Systems", "MIS Trends"],
    ["Globalization Challenges and Opportunities: A Flattened World", "Globalization and the Internet"],
    ["The Emerging Digital Firm", "Digital Firms"],
    ["Strategic Business Objectives of Information Systems", "Strategic Business Objectives"],
    ["Dimensions of Information Systems", "Information System Dimensions"],
    ["New Products, Services, and Business Models", "Products, Services and Business Models"],
    ["Changes in Firms and Organizations", "Organizational Change"],
    ["Components of Organizations in Information Systems", "Organizational Components"],
    ["Components of Management in Information Systems", "Management Components"],
    ["Components of Technology in Information Systems", "Technology Components"],
    ["Information technology Isn't Just Technology: A Business Perspective on Information Systems", "Business Value of IT"],
    ["Activities in an information system that produce information", "Information Processing"],
    ["Investing in information technology does not guarantee good returns", "IT Investment Returns"],
    ["Contemporary Approaches to Information Systems", "Approaches to Information Systems"],
    ["A Sociotechnical Perspective on Information Systems", "Sociotechnical Perspective"],
    ["Systems for Different Management Groups", "Systems by Management Level"],
    ["Systems for Linking the Enterprise", "Enterprise Integration Systems"],
    ["How Information Technology Improves Business Processes", "IT and Business Processes"],
    ["Open case: Enterprise Social Networking Helps Sanofi Pasteur", "Enterprise Social Networking"],
    ["Customer relationship management systems (CRM)", "Customer Relationship Management (CRM)"],
    ["Percentiles of the Standard Normal Distribution", "Standard Normal Percentiles"],
    ["Percentiles of an Arbitrary Normal Distribution", "Normal Distribution Percentiles"],
    ["\\(Z _ { \\alpha }\\) Notation", "Zα Notation"],
    ["Approximating the Binomial Distribution", "Normal Approximation to Binomial"],
  ].map(([heading, label]) => [normalized(heading), label]));
  const substantive = text => (text.match(/\p{L}/gu) || []).length >= 24
    || (text.match(/\p{Script=Han}/gu) || []).length >= 10;
  const shortLabel = (value, limit) => Array.from(value).length > limit
    ? Array.from(value).slice(0, limit - 1).join("") + "…"
    : value;
  const conceptKey = title => normalized(title.replace(/\s+\([A-Z]{2,}\)$/u, ""));
  const translationKey = (title, content) => JSON.stringify([title.trim(), content.trim()]);
  function inLanguage(text, language) {
    const words = text.replace(/\\\(.*?\\\)|\\\[.*?\\\]/gsu, "").trim();
    const han = /\p{Script=Han}/u.test(words);
    if (language === "en") return !han;
    // Acronyms and standalone symbols can appear unchanged in either language.
    return han || !/\p{Script=Latin}/u.test(words.replace(/\b[A-Z]{2,}\b/gu, ""));
  }
  function recordTranslation(record, cache, language) {
    const source = { title: record.title?.trim() || "", content: record.content?.trim() || "" };
    if (!source.title) return { record, missing: null };
    const key = translationKey(source.title, source.content);
    const cached = cache[key];
    const result = { ...record };
    let missing = false;
    for (const field of ["title", "content"]) {
      if (!source[field]) continue;
      const localeKey = `${field}_${language}`;
      const text = [record[localeKey], source[field], cached?.[field]]
        .find(value => typeof value === "string" && value.trim() && inLanguage(value, language));
      if (text) result[localeKey] = text;
      else missing = true;
    }
    return { record: result, missing: missing ? [key, source] : null };
  }

  function conceptLabel(value) {
    const heading = clean(value).replace(sectionNumber, "").replace(continuation, "").trim();
    const alias = conceptAliases.get(normalized(heading));
    if (alias) return alias;
    if (/<[^>]+>|\n|\\[()[\]]/u.test(heading)) return "";
    let label = heading
      .replace(/^(?:what (?:is|are)\s+(?:(?:an?|the)\s+)?|什么是|何谓|什么叫)/iu, "")
      .replace(/^(?:(?:the|an?)\s+|BI:\s*|approach of this textbook:\s*)/iu, "")
      .replace(/\s*\([^)]*?([A-Z]{2,})(?:,\s*[\p{Script=Han}\s]+)?\)\s*$/u, " ($1)")
      .replace(/^(?:definition of\s+|概念[：:]\s*|定义[：:]\s*)/iu, "")
      .replace(/[?？:：]\s*$/u, "")
      .trim();
    const subtitle = /^([^:：]+)[:：]\s*(.+)$/u.exec(label);
    if (subtitle && !genericHeading.test(subtitle[1])) {
      label = subtitle[1].trim();
    }
    const hanCount = (label.match(/\p{Script=Han}/gu) || []).length;
    if (!label || genericHeading.test(label) || sentenceLead.test(label) || sentenceVerb.test(label)
        || /[.!。；！;?？:：]|(?:…|\.{3})$/u.test(label)
        || /(?:\b(?:and|or|of|for|to|in|the|a|an|as)|[的与及或和])$/iu.test(label)
        || Array.from(label).length > 44 || hanCount > 16 || label.split(/\s+/u).length > 7) return "";
    return label;
  }

  function pageFocus(body, allowDefinition) {
    const first = body[0] || "";
    const alias = conceptAliases.get(normalized(first));
    if (alias && body.length > 1) return { title: alias, body: body.slice(1) };
    const label = conceptLabel(first);
    if (label && !/[?？:：.!。]$/u.test(first) && (body[1]?.length || 0) > first.length) {
      return { title: label, body: body.slice(1) };
    }
    // A definition on the slide can supply a title when its heading is prose.
    for (const line of allowDefinition ? body.slice(0, 3) : []) {
      const definition = /^([^:：]{2,65})[:：]\s*(.+)$/u.exec(line);
      if (!definition || !substantive(definition[2])) continue;
      const title = conceptLabel(definition[1]);
      if (title && !/^(?:fig(?:ure)?|table|source|examples?)\b/iu.test(title)) return { title, body };
    }
    return null;
  }

  function suggestions(material, translations = {}, language) {
    const usedTitles = new Set((material.outline_points || []).map(point => conceptKey(conceptLabel(point.title) || point.title)));
    const usedContent = new Set((material.outline_points || []).map(point => normalized(point.content || "")));
    const savedPages = new Set((material.outline_points || []).map(point => point.source_id));
    const candidates = [];
    let section = "";
    let sectionPath = "";
    for (const page of material.pages) {
      const originalTitle = page.title.normalize("NFKC").trim();
      const lines = page.text.normalize("NFKC").split(/\r?\n/u).map(clean).filter(Boolean);
      if (!originalTitle || /^\d+$/u.test(originalTitle) || noise.test([originalTitle, ...lines.slice(0, 5)].join("\n"))
          || (page.number <= 2 && lines.some(line => /^lecture\s*\d+\s*$/iu.test(line)))
          || page.quality?.unresolved_symbols) continue;

      const heading = clean(originalTitle).replace(sectionNumber, "").replace(continuation, "").trim();
      const headingKeys = new Set([normalized(originalTitle), normalized(heading)]);
      const body = lines.filter(line => !headingKeys.has(normalized(line)));
      const joinedLabel = conceptAliases.get(normalized(heading + " " + (body[0] || "")));
      if (joinedLabel) body.shift();
      const headingLabel = joinedLabel || conceptLabel(heading);
      const path = sectionNumber.exec(originalTitle)?.[1];
      if (path && !path.startsWith(sectionPath + ".")) {
        section = headingLabel;
        sectionPath = path;
      }
      if (savedPages.has(page.id)) continue;
      const focus = (continuation.test(originalTitle) || !headingLabel) ? pageFocus(body, !headingLabel) : null;
      const title = focus?.title || headingLabel;
      const facts = (focus?.body || body)
        .filter(line => !/[?？]$/u.test(line) && !/^(?:figure\s+\d+|source\s*:)/iu.test(line)
          && !(/[:：]$/u.test(line) && line.length < 55)
          && !(/^examples?\s*:/iu.test(line) && !substantive(line.slice(line.indexOf(":") + 1)))
          && !/(?:university of aberdeen|华南师范大学阿伯丁)/iu.test(line));
      const content = shortLabel(facts.slice(0, 4).join("\n"), 420);
      const titleKey = conceptKey(title), contentKey = normalized(content);
      if (titleKey.length < 3 || !substantive(content) || usedTitles.has(titleKey) || usedContent.has(contentKey)) continue;
      usedTitles.add(titleKey);
      usedContent.add(contentKey);
      const candidate = { id: "suggest:" + page.id, title, content, source_id: page.id, section, suggested: true };
      const chinese = recordTranslation(candidate, translations.zh || {}, "zh").record;
      candidates.push(recordTranslation(chinese, translations.en || {}, "en").record);
    }
    const byTitle = new Map(candidates.map(candidate => [candidate.title, candidate]));
    for (const candidate of candidates) {
      if (!candidate.section || !language) continue;
      candidate.sectionLabel = byTitle.get(candidate.section)?.[`title_${language}`]
        || recordTranslation({ title: candidate.section }, translations[language] || {}, language).record[`title_${language}`]
        || candidate.section;
    }
    return candidates;
  }

  function localizeMap(study, points, candidates, cache, language) {
    const missing = new Map();
    function localize(record) {
      const result = recordTranslation(record, cache, language);
      if (result.missing) missing.set(...result.missing);
      return result.record;
    }
    if (study) {
      study = { ...localize(study), nodes: study.nodes.map(localize) };
      return { study, missing };
    }
    points = points.map(localize);
    candidates = candidates.map(localize);
    const anchors = new Set(points.map(point => conceptLabel(point.title) || point.title));
    for (const candidate of candidates) anchors.add(candidate.title);
    for (const candidate of candidates) {
      if (candidate.section && !anchors.has(candidate.section)) localize({ title: candidate.section });
    }
    return { points, candidates, missing };
  }

  function missingTranslations(candidates, cache, language) {
    return localizeMap(null, [], candidates, cache, language).missing;
  }

  function dataFor(filename, points, candidates, expansion, label) {
    const root = { id: "outline-root", topic: shortLabel(filename, 35), isroot: true };
    const known = new Set(points.map(point => point.id));
    const nodes = [root];
    const labels = new Map([[root.id, filename]]);
    for (const point of points) {
      const title = window.SiteI18n?.localizedText(point, "title") ?? point.title;
      const fullLabel = point.mastered ? "✓ " + title : title;
      const compactLabel = conceptLabel(title);
      labels.set(point.id, fullLabel);
      nodes.push({ id: point.id, parentid: known.has(point.parent_id) ? point.parent_id : root.id,
        topic: compactLabel ? (point.mastered ? "✓ " : "") + compactLabel : shortLabel(fullLabel, 31),
        expanded: expansion.get(point.id) ?? true });
    }
    if (candidates.length) {
      const groupId = "outline-suggestions";
      nodes.push({ id: groupId, parentid: root.id, topic: label, expanded: expansion.get(groupId) ?? true });
      const sections = new Map();
      const anchors = new Map(points.map(point => [conceptLabel(point.title) || point.title, point.id]));
      for (const candidate of candidates) {
        if (candidate.section === candidate.title) anchors.set(candidate.section, candidate.id);
      }
      for (const candidate of candidates) {
        let parentid = groupId;
        if (candidate.section && candidate.section !== candidate.title) {
          if (anchors.has(candidate.section)) {
            parentid = anchors.get(candidate.section);
          } else if (!sections.has(candidate.section)) {
            const id = "outline-section:" + candidate.section;
            sections.set(candidate.section, id);
            const sectionLabel = candidate.sectionLabel || candidate.section;
            labels.set(id, sectionLabel);
            nodes.push({ id, parentid: groupId, topic: sectionLabel, expanded: expansion.get(id) ?? false });
          }
          parentid = sections.get(candidate.section) || parentid;
        }
        const title = window.SiteI18n?.localizedText(candidate, "title") ?? candidate.title;
        labels.set(candidate.id, title);
        nodes.push({ id: candidate.id, parentid, topic: title, expanded: expansion.get(candidate.id) ?? false });
      }
    }
    return { labels, mind: { format: "node_array", data: nodes, meta: { name: filename } } };
  }

  function studyData(study, filename, expansion) {
    const title = (window.SiteI18n?.localizedText(study, "title") ?? study.title) || filename;
    const root = { id: "outline-root", topic: title, isroot: true };
    const labels = new Map([[root.id, title]]);
    const nodes = study.nodes.map(node => {
      const id = "study:" + node.id;
      const label = window.SiteI18n?.localizedText(node, "title") ?? node.title;
      labels.set(id, label);
      return {
        id, parentid: node.parent_id ? "study:" + node.parent_id : root.id,
        topic: label, expanded: expansion.get(id) ?? false,
      };
    });
    return { labels, mind: { format: "node_array", data: [root, ...nodes], meta: { name: title } } };
  }

  function mount(container, labels, data, onSelect, onFold, activeId, study = false) {
    const map = new window.jsMind({
      container, editable: false, support_html: false, mode: "side", log_level: "warn",
      view: { engine: "svg", hmargin: 24, vmargin: 26, line_width: 1.5, line_color: "#8294c5", draggable: true },
      layout: { hspace: study ? 30 : 22, vspace: study ? 12 : 9 },
      shortcut: { enable: false },
    });
    map.show(data);
    for (const node of container.querySelectorAll("jmnode[nodeid]")) {
      const id = node.getAttribute("nodeid");
      const branch = map.get_node(id).children.length > 0;
      node.title = labels.get(id) || node.textContent;
      node.tabIndex = 0;
      node.setAttribute("role", "button");
      node.setAttribute("aria-label", node.title);
      node.setAttribute("aria-pressed", String(id === activeId));
      if (study && branch) node.setAttribute("aria-expanded", String(map.get_node(id).expanded));
    }
    if (activeId && labels.has(activeId)) map.select_node(activeId);
    const fold = (id, element, toggle) => {
      if (toggle) map.toggle_node(id);
      const expanded = map.get_node(id).expanded;
      element?.setAttribute("aria-expanded", String(expanded));
      onFold(id, expanded);
    };
    container.addEventListener("click", event => {
      const target = event.target.closest("jmnode[nodeid],jmexpander[nodeid]");
      if (!target) return;
      const id = target.getAttribute("nodeid");
      if (target.tagName.toLowerCase() === "jmexpander") {
        fold(id, study ? container.querySelector(`jmnode[nodeid="${CSS.escape(id)}"]`) : null, false);
      } else if (labels.has(id)) {
        if (study && map.get_node(id).children.length) fold(id, target, true);
        onSelect(id);
      }
    });
    container.addEventListener("keydown", event => {
      const target = event.target.closest("jmnode[nodeid]");
      if (!target || !["Enter", " "].includes(event.key)) return;
      event.preventDefault();
      const id = target.getAttribute("nodeid"), node = map.get_node(id);
      if (node.children.length && (event.key === " " || study)) fold(id, study ? target : null, true);
      if ((study || !node.children.length || event.key === "Enter") && labels.has(id)) onSelect(id);
    });
    return map;
  }
  return { conceptLabel, suggestions, missingTranslations, localizeMap, dataFor, studyData, mount };
})();

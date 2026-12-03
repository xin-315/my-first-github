/**
 * StudyGraph Cycle 4 — Dynamic Quiz User Flow State Machine Prototype
 * Owner: Yusai Xi (50105989)
 *
 * Shared radar vocabulary aligned with reports/final_report/ch05_dong_siqin/cycle4/contract.md §5:
 *   recall, boundary, trapDefense, synthesis, precision
 */
(function () {
  "use strict";

  const RADAR_DIMENSIONS = ["recall", "boundary", "trapDefense", "synthesis", "precision"];

  const LOCAL_CURATED_PACK = [
    {
      id: "law_1",
      subject: "law",
      stem: "Party A entered a contract under fraud on 1 March 2023 and discovered the fraud on 1 May 2023. Under Civil Code Art. 152, when does the revocation period start and expire?",
      options: [
        { key: "A", text: "Starts on signing date (1 March 2023), expires after 3 years", is_correct: false, trap_id: "trap_law_1" },
        { key: "B", text: "Starts on discovery date (1 May 2023), expires after 1 year", is_correct: true },
        { key: "C", text: "Starts when fraud ceases, expires after 1 year", is_correct: false, trap_id: "trap_law_2" },
        { key: "D", text: "Starts on signing date, always expires after 2 years", is_correct: false, trap_id: "trap_law_3" }
      ],
      explanation: "Civil Code Art. 152 sets a 1-year preclusive period from discovery of fraud (maximum 5 years from the act).",
      traps: {
        trap_law_1: {
          title: "Conflating formative-right preclusive period with 3-year limitation period",
          desc: "Art. 188 (3 years) governs claim rights, whereas revocation is a formative right governed by Art. 152 (1 year).",
          prereq: "Distinction between claim rights and formative rights",
          radar_hit: "trapDefense"
        },
        trap_law_2: {
          title: "Confusing fraud start trigger with duress start trigger",
          desc: "Duress runs from cessation of duress; fraud runs from the date the party knew or ought to have known.",
          prereq: "Statutory start triggers for fraud vs. duress",
          radar_hit: "boundary"
        },
        trap_law_3: {
          title: "Recalling superseded 2-year rule",
          desc: "Current Civil Code Art. 152 uses 1 year from discovery and a 5-year absolute cap.",
          prereq: "Civil Code General Provisions revocation framework",
          radar_hit: "recall"
        }
      }
    },
    {
      id: "cs_2",
      subject: "cs",
      stem: "A 32 KB 4-way set-associative cache uses 64-byte blocks. How many index bits are required, and what causes conflict misses?",
      options: [
        { key: "A", text: "7 index bits (128 sets); multiple blocks mapping to the same set", is_correct: true },
        { key: "B", text: "9 index bits (512 sets); ignoring associativity when dividing total blocks", is_correct: false, trap_id: "trap_cs_2_1" },
        { key: "C", text: "6 index bits; confusing block offset bits with set index bits", is_correct: false, trap_id: "trap_cs_2_2" },
        { key: "D", text: "7 index bits; conflict misses disappear whenever block size doubles", is_correct: false, trap_id: "trap_cs_2_3" }
      ],
      explanation: "Total blocks = 32768 / 64 = 512; sets = 512 / 4 = 128 = 2^7, giving 7 index bits.",
      traps: {
        trap_cs_2_1: {
          title: "Confusing total cache lines with number of sets",
          desc: "For k-way set-associative caches, sets = total_blocks / k (512 / 4 = 128, not 512).",
          prereq: "Set-associative cache indexing formula",
          radar_hit: "precision"
        },
        trap_cs_2_2: {
          title: "Swapping offset bits and set-index bits",
          desc: "64-byte blocks consume 6 offset bits (log2 64); index bits derive from the number of sets.",
          prereq: "Address field partitioning (Tag / Index / Offset)",
          radar_hit: "recall"
        },
        trap_cs_2_3: {
          title: "Assuming larger blocks always eliminate conflict misses",
          desc: "Larger blocks lower compulsory misses but reduce set count, which can increase conflict misses.",
          prereq: "3C cache miss trade-offs",
          radar_hit: "synthesis"
        }
      }
    }
  ];

  const flowState = {
    status: "ready", // "ready" | "loading" | "empty" | "error"
    questions: LOCAL_CURATED_PACK.slice(),
    currentIndex: 0,
    selectedKey: null,
    submitted: false,
    fallbackMode: true,
    radar: { recall: 76, boundary: 62, trapDefense: 65, synthesis: 72, precision: 81 }
  };

  function clamp(val) {
    return Math.max(30, Math.min(100, val));
  }

  function setStatus(nextStatus, detail) {
    flowState.status = nextStatus;
    const root = document.getElementById("quiz-flow-root");
    const badge = document.getElementById("state-indicator");
    if (root) root.setAttribute("aria-busy", nextStatus === "loading" ? "true" : "false");
    if (badge) {
      badge.dataset.flowState = nextStatus;
      badge.textContent = "State: " + nextStatus;
    }

    ["loading", "empty", "error", "ready"].forEach(function (name) {
      const el = document.getElementById("state-" + name);
      if (el) el.classList.toggle("hidden", name !== nextStatus);
    });

    if (nextStatus === "empty" && detail) {
      const reasonEl = document.getElementById("empty-reason");
      if (reasonEl) reasonEl.textContent = detail;
    }
    if (nextStatus === "error" && detail) {
      const errEl = document.getElementById("error-message");
      if (errEl) errEl.textContent = detail;
    }
  }

  function renderRadar() {
    const grid = document.getElementById("radar-grid");
    if (!grid) return;
    grid.innerHTML = "";
    RADAR_DIMENSIONS.forEach(function (dim) {
      const card = document.createElement("div");
      card.className = "radar-card";
      card.setAttribute("data-radar-dim", dim);
      card.innerHTML = "<strong>" + dim + "</strong><div style='font-size:1.25rem;margin-top:4px;'>" + flowState.radar[dim] + " / 100</div>";
      grid.appendChild(card);
    });
  }

  function renderQuestion() {
    if (!flowState.questions.length) {
      setStatus("empty", "No questions matched the selected subject filter.");
      return;
    }
    const q = flowState.questions[flowState.currentIndex % flowState.questions.length];
    flowState.selectedKey = null;
    flowState.submitted = false;

    const meta = document.getElementById("question-meta");
    const stem = document.getElementById("question-stem");
    const container = document.getElementById("options-container");
    const submitBtn = document.getElementById("btn-submit");
    const drawer = document.getElementById("diagnosis-drawer");
    const fallbackBanner = document.getElementById("fallback-banner");
    const hint = document.getElementById("submit-guard-hint");

    if (meta) meta.textContent = q.id + " · " + q.subject;
    if (stem) stem.textContent = q.stem;
    if (fallbackBanner) fallbackBanner.classList.toggle("hidden", !flowState.fallbackMode);
    if (drawer) {
      drawer.classList.add("hidden");
      drawer.className = "alert hidden";
      drawer.textContent = "";
    }
    if (submitBtn) submitBtn.disabled = true;
    if (hint) hint.textContent = "Select one option (A-D) to enable submission.";

    if (container) {
      container.innerHTML = "";
      (q.options || []).forEach(function (opt) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "option-btn";
        btn.dataset.optionKey = opt.key;
        btn.setAttribute("aria-pressed", "false");
        btn.textContent = opt.key + ". " + opt.text;
        btn.addEventListener("click", function () {
          if (flowState.submitted) return;
          flowState.selectedKey = opt.key;
          Array.prototype.forEach.call(container.querySelectorAll(".option-btn"), function (b) {
            b.setAttribute("aria-pressed", b.dataset.optionKey === opt.key ? "true" : "false");
          });
          if (submitBtn) submitBtn.disabled = false;
          if (hint) hint.textContent = "Option " + opt.key + " selected. Click Submit Answer to diagnose.";
        });
        container.appendChild(btn);
      });
    }
    setStatus("ready");
  }

  function applyLocalDiagnosis(question, selectedKey) {
    const opt = (question.options || []).find(function (o) { return o.key === selectedKey; });
    if (!opt) {
      return { is_correct: false, trap_title: "Invalid option", prerequisite: "Check question contract", radar_dimension: "boundary", fallback_mode: true };
    }
    if (opt.is_correct) {
      flowState.radar.recall = clamp(flowState.radar.recall + 4);
      flowState.radar.trapDefense = clamp(flowState.radar.trapDefense + 5);
      flowState.radar.synthesis = clamp(flowState.radar.synthesis + 3);
      return { is_correct: true, explanation: question.explanation, fallback_mode: true };
    }
    const trap = (question.traps && opt.trap_id) ? question.traps[opt.trap_id] : null;
    flowState.radar.trapDefense = clamp(flowState.radar.trapDefense - 6);
    flowState.radar.boundary = clamp(flowState.radar.boundary - 4);
    return {
      is_correct: false,
      trap_title: trap ? trap.title : "Unmapped distractor",
      misconception: trap ? trap.desc : "No trap explanation was linked to this option.",
      prerequisite: trap ? trap.prereq : "Review prerequisite concept",
      radar_dimension: trap && trap.radar_hit ? trap.radar_hit : "trapDefense",
      fallback_mode: true
    };
  }

  async function submitCurrentAnswer() {
    if (!flowState.selectedKey || flowState.submitted) return;
    const q = flowState.questions[flowState.currentIndex % flowState.questions.length];
    flowState.submitted = true;
    const submitBtn = document.getElementById("btn-submit");
    if (submitBtn) submitBtn.disabled = true;

    let result;
    if (!flowState.fallbackMode && typeof window.fetch === "function" && window.location.protocol.startsWith("http")) {
      try {
        const resp = await window.fetch("/api/diagnose", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question_id: q.id, selected_key: flowState.selectedKey })
        });
        if (!resp.ok) throw new Error("HTTP " + resp.status);
        result = await resp.json();
        if (result.is_correct || result.isCorrect) {
          flowState.radar.recall = clamp(flowState.radar.recall + 4);
          flowState.radar.trapDefense = clamp(flowState.radar.trapDefense + 5);
          flowState.radar.synthesis = clamp(flowState.radar.synthesis + 3);
        } else {
          flowState.radar.trapDefense = clamp(flowState.radar.trapDefense - 6);
          flowState.radar.boundary = clamp(flowState.radar.boundary - 4);
        }
      } catch (_err) {
        flowState.fallbackMode = true;
        result = applyLocalDiagnosis(q, flowState.selectedKey);
      }
    } else {
      result = applyLocalDiagnosis(q, flowState.selectedKey);
    }

    renderRadar();
    const drawer = document.getElementById("diagnosis-drawer");
    const fallbackBanner = document.getElementById("fallback-banner");
    if (fallbackBanner) fallbackBanner.classList.toggle("hidden", !flowState.fallbackMode);
    if (drawer) {
      const isCorrect = Boolean(result.is_correct || result.isCorrect);
      drawer.classList.remove("hidden");
      drawer.className = "alert " + (isCorrect ? "ok" : "warn");
      if (isCorrect) {
        drawer.textContent = "Correct (" + flowState.selectedKey + "). " + (result.explanation || "");
      } else {
        const title = result.trap_title || result.trapTitle || "Misconception identified";
        const prereq = result.prerequisite || "Review prerequisite";
        const dim = result.radar_dimension || result.radarDimension || "trapDefense";
        drawer.textContent =
          "Incorrect (" + flowState.selectedKey + ") — " + title +
          " | Prerequisite: " + prereq +
          " | Radar dimension: " + dim +
          (result.fallback_mode || result.fallbackMode ? " [offline fallback]" : "");
      }
    }
  }

  async function loadQuestionsForSubject(subject) {
    setStatus("loading");
    if (subject === "unknown_dept") {
      flowState.questions = [];
      setStatus("empty", "Subject 'unknown_dept' returned 0 questions ([]). Choose another subject or reset to All.");
      return;
    }

    if (typeof window.fetch === "function" && window.location.protocol.startsWith("http")) {
      try {
        const url = subject && subject !== "all" ? "/api/quiz?subject=" + encodeURIComponent(subject) : "/api/quiz";
        const resp = await window.fetch(url);
        if (!resp.ok) throw new Error("Quiz endpoint returned HTTP " + resp.status);
        const items = await resp.json();
        if (!Array.isArray(items) || items.length === 0) {
          flowState.questions = [];
          setStatus("empty", "No questions returned by " + url + ".");
          return;
        }
        flowState.questions = items;
        flowState.currentIndex = 0;
        flowState.fallbackMode = false;
        renderQuestion();
        return;
      } catch (err) {
        setStatus("error", "API unavailable (" + err.message + "). You can retry or switch to the local curated sample.");
        return;
      }
    }

    // Local file:// fallback mode.
    const filtered = subject === "all"
      ? LOCAL_CURATED_PACK
      : LOCAL_CURATED_PACK.filter(function (q) { return q.subject === subject; });
    flowState.questions = filtered;
    flowState.currentIndex = 0;
    flowState.fallbackMode = true;
    if (!filtered.length) {
      setStatus("empty", "Local curated sample has no items for subject '" + subject + "'. Reset to All Subjects.");
      return;
    }
    renderQuestion();
  }

  function wireEvents() {
    const select = document.getElementById("subject-select");
    const byId = function (id) { return document.getElementById(id); };

    if (byId("btn-load-live")) {
      byId("btn-load-live").addEventListener("click", function () {
        loadQuestionsForSubject(select ? select.value : "all");
      });
    }
    if (byId("btn-sim-loading")) {
      byId("btn-sim-loading").addEventListener("click", function () {
        setStatus("loading");
      });
    }
    if (byId("btn-sim-empty")) {
      byId("btn-sim-empty").addEventListener("click", function () {
        flowState.questions = [];
        setStatus("empty", "Simulated empty state: GET /api/quiz?subject=unknown_dept returned [].");
      });
    }
    if (byId("btn-sim-error")) {
      byId("btn-sim-error").addEventListener("click", function () {
        setStatus("error", "Simulated network or HTTP 503 failure while fetching /api/quiz.");
      });
    }
    if (byId("btn-sim-fallback")) {
      byId("btn-sim-fallback").addEventListener("click", function () {
        flowState.questions = LOCAL_CURATED_PACK.slice();
        flowState.currentIndex = 0;
        flowState.fallbackMode = true;
        renderQuestion();
      });
    }
    if (byId("btn-empty-reset")) {
      byId("btn-empty-reset").addEventListener("click", function () {
        if (select) select.value = "all";
        flowState.questions = LOCAL_CURATED_PACK.slice();
        flowState.currentIndex = 0;
        flowState.fallbackMode = true;
        renderQuestion();
      });
    }
    if (byId("btn-error-retry")) {
      byId("btn-error-retry").addEventListener("click", function () {
        loadQuestionsForSubject(select ? select.value : "all");
      });
    }
    if (byId("btn-error-fallback")) {
      byId("btn-error-fallback").addEventListener("click", function () {
        flowState.questions = LOCAL_CURATED_PACK.slice();
        flowState.currentIndex = 0;
        flowState.fallbackMode = true;
        renderQuestion();
      });
    }
    if (byId("btn-submit")) {
      byId("btn-submit").addEventListener("click", submitCurrentAnswer);
    }
    if (byId("btn-next")) {
      byId("btn-next").addEventListener("click", function () {
        flowState.currentIndex += 1;
        renderQuestion();
      });
    }
  }

  if (typeof document !== "undefined") {
    document.addEventListener("DOMContentLoaded", function () {
      wireEvents();
      renderRadar();
      renderQuestion();
    });
  }
})();

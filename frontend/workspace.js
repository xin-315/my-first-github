/* Personal course workspace. Demo screens and their data stay in app.js. */
window.PersonalWorkspace = (() => {
  const $ = id => document.getElementById(id);
  const copy = (key, values) => window.SiteI18n.t(key, values);
  const majorLabel = profile => window.SiteI18n.academicName(profile.major || profile.role, profile.major_en, profile.major_zh);
  const courseLabel = course => window.SiteI18n.academicName(course.name, course.name_en, course.name_zh);
  const localizedNotice = (key, values) => () => copy(key, values);
  const escape = value => String(value ?? "").replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[char]));
  const local = key => { try { return JSON.parse(localStorage.getItem(key) || "null"); } catch { return null; } };
  const personal = user => user?.is_demo === false || user?.workspace_type === "personal";
  let user = null, courses = [], detail = null, activeTab = "materials", revision = 0;
  let poll = null, initialized = false, notice = "", busy = false, questionResult = null;
  let detailRefresh = 0;
  let requiresLogin = false;
  let readOnlyId = null, sharingSaving = false;
  const readingActions = new Set(["home", "course", "tab", "guide-language", "guide-reading", "guide-module", "guide-point", "guide-section", "source", "preview-page", "load-figure", "source-prev", "source-next", "dismiss", "exit-public", "outline-file", "outline-page", "outline-retry-slide", "outline-mode", "outline-zoom", "outline-open-map", "outline-close-map", "outline-map-view", "outline-focus-map", "outline-language", "outline-retry-candidates"]);
  const localizedText = (item, field) => window.SiteI18n.localizedText(item, field);
  let profileSaving = false, profileRevision = 0;
  let editingCourseEnglishName = null;
  let pendingDeletion = null;
  let guideStarting = false, guideQuery = "", guideLanguage = "zh";
  let outline = newOutlineView();
  let outlineMap = null;
  let expandedOutline = false;
  const materialMessages = {
    "原文与例题已整理，可以生成 AI 双语精讲。": "workspace.materialRaw",
    "已公开的学习资料 · 只读浏览": "workspace.materialPublic",
    "AI 双语精讲已完成。公式布局请结合引用原页核对。": "workspace.materialFinished",
    "分析未完成，资料已保留，请重试。": "workspace.materialInterrupted",
    "文档结构、公式及来源区域已整理，可以生成知识讲解。": "workspace.materialStructured",
    "结构化识别完成；识别结果有原页依据，不代表人工核验。": "workspace.parserComplete",
    "文档理解模型尚未就绪，请先完成本机安装。": "workspace.parserMissing",
    "本机文档理解中断，原资料已保留，请重试。": "workspace.parserInterrupted",
    "部分符号仍无法可靠识别，已用 � 标记；相关页暂不用于 AI 解读和例题提取，请核对原页或上传更清晰的文字版。": "workspace.warnUnclear",
    "部分页没有可读取的文字，图片、图表和公式图片尚未进行 OCR。": "workspace.warnNoText",
    "图片页已保留原图，尚无 OCR 文字；开启原页辅助识别并使用支持图片的模型后，可解读图中知识。": "workspace.warnImages",
    "阅读本页，尝试用自己的话复述关键概念。": "workspace.planRead",
    "阅读本页，尝试用自己的话复述关键概念；公式布局以原页为准。": "workspace.planCheckMath",
    "本页仍含未识别符号，请先核对原页；暂不用于 AI 解读或例题提取。": "workspace.planCheckText"
  };
  function materialMessage(value) {
    if (Object.hasOwn(materialMessages, value)) return copy(materialMessages[value]);
    const review = /^有 (\d+) 个内容块存在识别疑点，可定位到原文区域核对。$/.exec(value);
    if (review) return copy("workspace.reviewBlockCount", {count: review[1]});
    return value;
  }
  const documentBusy = material => ["queued", "parsing"].includes(material.understanding?.status);
  const guideExpanded = new Set();
  const guideCollapsed = new Set();
  let guideReadingMode = "detail";
  const selectedGuideModules = new Map();
  const drafts = new Map();
  const requests = new Set();
  const previews = new Map(), previewRequests = new Set();
  const briefRequests = new Set(), briefErrors = new Map();
  const figureUrls = new Map(), figureRequests = new Set(), figureErrors = new Map();
  let figureObserver = null;
  const previewViews = new Set(), previewErrors = new Map(), sourceViews = new Map();
  const searchText = text => String(text || "").normalize("NFKC").toLocaleLowerCase().replace(/\s+/g, " ").trim();
  const statuses = {
    uploaded: "workspace.originalSaved", analyzing: "workspace.analyzing", ready: "workspace.bilingualReady",
    needs_model: "workspace.needsModel", needs_review: "workspace.textReview", partial: "workspace.partial", interrupted: "workspace.reanalyze"
  };
  const icons = {
    add: '<path d="M12 5v14M5 12h14"/>',
    book: '<path d="M4 4h6a3 3 0 0 1 3 3v14a4 4 0 0 0-4-2H4zM20 4h-4a3 3 0 0 0-3 3v14a4 4 0 0 1 4-2h3z"/>',
    file: '<path d="M14 3H6v18h12V7zM14 3v5h5M9 12h6M9 16h6"/>',
    upload: '<path d="M12 16V3m-5 5 5-5 5 5M4 15v6h16v-6"/>',
    spark: '<path d="m12 3 2.6 6.4L21 12l-6.4 2.6L12 21l-2.6-6.4L3 12l6.4-2.6z"/>',
    arrow: '<path d="M5 12h14m-6-6 6 6-6 6"/>',
    check: '<path d="m5 12 4 4L19 6"/>',
    layers: '<path d="m12 3 10 5-10 5L2 8zm-9 10 9 5 9-5M3 18l9 4 9-4"/>',
    expand: '<path d="M14 4h6v6M20 4l-6 6M10 20H4v-6m0 6 6-6"/>'
  };
  const icon = name => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[name] || icons.file}</svg>`;
  const button = (action, label, primary = false, extra = "") => readOnlyId && !readingActions.has(action) ? "" : `<button type="button" class="pw-btn${primary ? " pw-primary" : ""}" data-pw="${action}" ${extra}>${label}</button>`;
  const pageLabel = page => copy(page.kind === "slide" ? "workspace.slideNumber" :
    page.kind === "page" ? "workspace.pageNumber" : "workspace.groupNumber", {number: page.number});

  function profiles() { return local("smartstudy_personal_profiles") || []; }
  function remember(payload) {
    if (!personal(payload.user)) return;
    const tokens = local("smartstudy_personal_sessions") || {};
    tokens[payload.user.id] = payload.session_token;
    localStorage.setItem("smartstudy_personal_sessions", JSON.stringify(tokens));
    localStorage.setItem("smartstudy_personal_profiles", JSON.stringify([
      ...profiles().filter(item => item.id !== payload.user.id), payload.user
    ]));
    renderProfiles();
  }
  function syncProfile(profile) {
    if (readOnlyId) return;
    if (!profile || profile.id !== user?.id) return;
    user = { ...profile };
    state.currentUser = user;
    localStorage.setItem("smartstudy_current_user", JSON.stringify(user));
    localStorage.setItem("smartstudy_personal_profiles", JSON.stringify([
      ...profiles().filter(item => item.id !== user.id), user
    ]));
    $("current-user-name").textContent = user.name;
    $("current-user-role").textContent = `${majorLabel(user)} (${user.id})`;
    $("current-user-avatar").textContent = user.avatar || user.name.charAt(0);
    renderProfiles();
  }
  function renderProfiles() {
    const target = $("personal-accounts-list");
    if (!target) return;
    const list = profiles();
    $("personal-accounts-box").hidden = !list.length;
    target.replaceChildren();
    list.forEach(profile => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "pw-profile-card";
      card.innerHTML = `<span class="pw-avatar">${escape(profile.avatar)}</span><span><strong>${escape(profile.name)}</strong><small>${escape(majorLabel(profile))}</small></span><span class="pw-profile-arrow">↗</span>`;
      card.addEventListener("click", () => {
        if ((local("smartstudy_personal_sessions") || {})[profile.id]) {
          finishPortalSignIn(profile);
        } else {
          setAuthTab("login");
          const input = $("auth-username-input");
          input.value = profile.id;
          $("auth-password-input").focus();
        }
      });
      target.append(card);
    });
  }

  function init() {
    if (initialized) return;
    initialized = true;
    const section = document.createElement("section");
    section.id = "view-personal";
    section.className = "view-section pw-workspace";
    document.querySelector(".main-content").prepend(section);
    const nav = document.createElement("div");
    nav.id = "personal-nav";
    nav.className = "pw-sidebar";
    nav.innerHTML = `<div class="pw-sidebar-label">${copy("workspace.myWorkspace")}</div><button type="button" class="pw-side-home" data-pw="home">${icon("book")}<span>${copy("workspace.myCourses")}</span><span id="pw-side-count">0</span></button><div id="pw-course-nav"></div><button type="button" class="pw-side-add" data-pw="add-course">${icon("add")} <span data-i18n="workspace.addCourse">${copy("workspace.addCourse")}</span></button><div class="pw-side-note">${copy("workspace.coursePrivacy")}</div>`;
    document.querySelector(".nav-tabs").after(nav);
    const modal = document.createElement("div");
    modal.id = "pw-course-modal";
    modal.className = "modal-overlay pw-modal";
    modal.hidden = true;
    modal.innerHTML = `<div class="modal-card" role="dialog" aria-modal="true" aria-labelledby="pw-course-dialog-title">
      <form id="pw-course-form"><div class="modal-header"><div><span class="pw-kicker">BUILD YOUR CURRICULUM</span><h2 id="pw-course-dialog-title" >${copy("workspace.firstCourse")}</h2></div><button type="button" class="modal-close-btn" data-pw="close-course" aria-label="${copy("workspace.close")}" data-i18n-aria-label="workspace.close">×</button></div>
      <div class="modal-body"><label for="pw-course-name" data-i18n="workspace.courseName">${copy("workspace.courseName")}</label><input id="pw-course-name" class="form-input" required maxlength="100" placeholder="${copy("workspace.courseExample")}" data-i18n-placeholder="workspace.courseExample" autocomplete="off">
      <label for="pw-course-name-zh" data-i18n="workspace.chineseCourseName">${copy("workspace.chineseCourseName")}</label>
      <input id="pw-course-name-zh" class="form-input" maxlength="100" autocomplete="off" aria-describedby="pw-course-name-help">
      <label for="pw-course-name-en" data-i18n="workspace.englishCourseName">${copy("workspace.englishCourseName")}</label>
      <input id="pw-course-name-en" class="form-input" maxlength="100" autocomplete="off" aria-describedby="pw-course-name-help">
      <p id="pw-course-name-help" class="pw-muted" data-i18n="workspace.localizedNameHelp">${copy("workspace.localizedNameHelp")}</p>
      <div id="pw-course-creation-fields"><label for="pw-course-goal">${copy("workspace.courseGoalLabel")}<span data-i18n="workspace.optional">${copy("workspace.optional")}</span></label><textarea id="pw-course-goal" class="form-input" rows="3" maxlength="500" placeholder="${copy("workspace.goalExample")}" data-i18n-placeholder="workspace.goalExample"></textarea>
      <p class="pw-muted" data-i18n="workspace.createCourseHelp">${copy("workspace.createCourseHelp")}</p></div><p id="pw-course-error" class="pw-error" role="alert"></p></div>
      <div class="modal-footer">${button("close-course", copy("workspace.cancel"))}<button class="pw-btn pw-primary" type="submit" id="pw-create-course-btn"><span id="pw-course-submit-label" data-i18n="workspace.createCourse">${copy("workspace.createCourse")}</span> ${icon("arrow")}</button></div></form></div>`;
    document.body.append(modal);
    const profileModal = document.createElement("div");
    profileModal.id = "pw-profile-modal";
    profileModal.className = "modal-overlay pw-modal";
    profileModal.hidden = true;
    profileModal.innerHTML = `<div class="modal-card" role="dialog" aria-modal="true" aria-labelledby="pw-profile-dialog-title">
      <form id="pw-profile-form"><div class="modal-header"><div><span class="pw-kicker">YOUR STUDY PROFILE</span><h2 id="pw-profile-dialog-title" data-i18n="workspace.editMajor">${copy("workspace.editMajor")}</h2></div><button type="button" class="modal-close-btn" data-pw="close-profile" aria-label="${copy("workspace.close")}" data-i18n-aria-label="workspace.close">×</button></div>
      <div class="modal-body"><label for="pw-profile-major" data-i18n="workspace.majorName">${copy("workspace.majorName")}</label><input id="pw-profile-major" class="form-input" required maxlength="120" placeholder="${copy("workspace.majorExample")}" data-i18n-placeholder="workspace.majorExample" autocomplete="off" aria-describedby="pw-profile-help">
      <label for="pw-profile-major-zh" data-i18n="workspace.chineseMajor">${copy("workspace.chineseMajor")}</label>
      <input id="pw-profile-major-zh" class="form-input" maxlength="120" autocomplete="off" aria-describedby="pw-major-name-help">
      <label for="pw-profile-major-en" data-i18n="workspace.englishMajor">${copy("workspace.englishMajor")}</label>
      <input id="pw-profile-major-en" class="form-input" maxlength="120" autocomplete="off" aria-describedby="pw-major-name-help">
      <p id="pw-major-name-help" class="pw-muted" data-i18n="workspace.localizedNameHelp">${copy("workspace.localizedNameHelp")}</p>
      <p id="pw-profile-help" class="pw-muted" data-i18n="workspace.majorHelp">${copy("workspace.majorHelp")}</p><p id="pw-profile-error" class="pw-error" role="alert"></p></div>
      <div class="modal-footer">${button("close-profile", copy("workspace.cancel"))}<button class="pw-btn pw-primary" type="submit" id="pw-save-profile-btn" data-i18n="workspace.saveMajor">${copy("workspace.saveMajor")}</button></div></form></div>`;
    document.body.append(profileModal);
    document.addEventListener("click", event => {
      const courseMenu = $("pw-course-menu");
      const action = event.target.closest("[data-pw]");
      if (courseMenu?.open && (!courseMenu.contains(event.target) || (action && !action.disabled))) courseMenu.open = false;
      if (action) handleAction(action.dataset.pw, action);
    });
    section.addEventListener("input", event => {
      if (event.target.id === "pw-delete-name-input" && pendingDeletion?.expectedName !== undefined) {
        pendingDeletion.typedName = event.target.value;
        $("pw-confirm-deletion").disabled = courseDeletionBlocked() || !courseNameConfirmed(pendingDeletion);
      }
      window.StudyDiagrams?.handleInput(event.target);
      if (event.target.id === "pw-outline-search") {
        outline.query = event.target.value;
        const material = outlineMaterial();
        if (material) $("pw-outline-results").innerHTML = outlineResults(material);
      }
      if (event.target.id === "pw-outline-title") outline.title = event.target.value;
      if (event.target.id === "pw-outline-content") outline.content = event.target.value;
      if (event.target.id === "pw-outline-alternate-title") outline.alternateTitle = event.target.value;
      if (event.target.id === "pw-outline-alternate-content") outline.alternateContent = event.target.value;
      if (event.target.dataset.draft) drafts.set(event.target.dataset.draft, event.target.value);
      if (event.target.dataset.sourceSearch) {
        const id = event.target.dataset.sourceSearch, view = sourceView(id);
        view.query = event.target.value; view.index = 0; updateSourceViewer(id);
      }
      if (event.target.id === "pw-guide-search") {
        guideQuery = event.target.value; updateGuideContent();
      }
    });
    section.addEventListener("click", event => window.StudyDiagrams?.handleClick(event.target));
    section.addEventListener("submit", event => {
      if (event.target.id !== "pw-outline-form") return;
      event.preventDefault();
      const title = outline.title.trim();
      const content = outline.content.trim();
      if (!title || !content || !event.target.reportValidity()) return;
      const alternate = outlineOtherLanguage();
      saveOutlinePoint(outline.editId, {
        title, content, source_id: outline.formSource || null, parent_id: outline.parentId || null,
        [`title_${alternate}`]: outline.alternateTitle.trim(), [`content_${alternate}`]: outline.alternateContent.trim(),
        [`title_${outline.formLanguage}`]: "", [`content_${outline.formLanguage}`]: "",
      }, true);
    });
    section.addEventListener("change", event => {
      if (event.target.id === "pw-outline-material") openOutlineFile(event.target.value);
      if (event.target.id === "pw-outline-page-picker") openOutlinePage(event.target.value, false);
      if (event.target.id === "pw-outline-link") outline.formSource = event.target.value;
      if (event.target.id === "pw-outline-parent") outline.parentId = event.target.value;
      if (event.target.id === "pw-sharing") changeSharing(event.target.checked);
      if (event.target.id === "pw-files" && !readOnlyId) uploadFiles([...event.target.files]);
      if (event.target.dataset.sourceSelect) {
        const id = event.target.dataset.sourceSelect;
        sourceView(id).index = Number(event.target.value); updateSourceViewer(id);
      }
    });
    section.addEventListener("toggle", event => {
      if (event.target.dataset.sourceMaterial) sourceView(event.target.dataset.sourceMaterial).open = event.target.open;
      if (event.target.dataset.guideSection) {
        const id = event.target.dataset.guideSection;
        if (event.target.open) { guideExpanded.add(id); guideCollapsed.delete(id); }
        else { guideExpanded.delete(id); guideCollapsed.add(id); }
      }
    }, true);
    document.addEventListener("smartstudy-language-changed", () => {
      if (!outline.editId && !outline.title && !outline.content && !outline.alternateTitle && !outline.alternateContent) {
        outline.formLanguage = window.SiteI18n.language;
      }
      if (user) render();
    });
    document.addEventListener("smartstudy-api-saved", () => { if (user) render(); });
    window.addEventListener("popstate", syncOutlineMapHistory);
    section.addEventListener("dragover", event => {
      if (event.target.closest(".pw-dropzone")) { event.preventDefault(); event.target.closest(".pw-dropzone").classList.add("pw-dragging"); }
    });
    section.addEventListener("dragleave", event => event.target.closest(".pw-dropzone")?.classList.remove("pw-dragging"));
    section.addEventListener("drop", event => {
      if (!event.target.closest(".pw-dropzone")) return;
      event.preventDefault(); event.target.closest(".pw-dropzone").classList.remove("pw-dragging");
      uploadFiles([...event.dataTransfer.files]);
    });
    $("pw-course-form").addEventListener("submit", createCourse);
    $("pw-profile-form").addEventListener("submit", saveProfile);
    $("pw-course-name").addEventListener("input", updateCourseNameHints);
    $("pw-profile-major").addEventListener("input", updateMajorNameHints);
    modal.addEventListener("click", event => { if (event.target === modal) closeModal(); });
    profileModal.addEventListener("click", event => { if (event.target === profileModal) closeModal(); });
    document.addEventListener("keydown", event => { if (event.key === "Escape" && (!modal.hidden || !profileModal.hidden)) closeModal(); });
    document.addEventListener("keydown", event => {
      if (event.key !== "Escape") return;
      if (pendingDeletion) cancelDeletion();
      else if ($("pw-course-menu")?.open) {
        $("pw-course-menu").open = false;
        $("pw-course-more")?.focus();
      }
    });
  }

  function abortRequests() {
    if (expandedOutline && window.history.state?.outlineMap?.revision === revision) {
      window.history.replaceState(null, "", window.history.state.outlineMap.returnUrl);
    }
    expandedOutline = false;
    outline = newOutlineView();
    outlineMap = null;
    clearTimeout(poll); poll = null;
    requests.forEach(controller => controller.abort()); requests.clear();
    previews.forEach(item => URL.revokeObjectURL(item.url)); previews.clear(); previewRequests.clear();
    previewViews.clear(); previewErrors.clear();
    briefRequests.clear(); briefErrors.clear();
    figureObserver?.disconnect(); figureObserver = null;
    figureUrls.forEach(url => URL.revokeObjectURL(url)); figureUrls.clear(); figureRequests.clear(); figureErrors.clear();
  }
  async function api(path = "", options = {}) {
    if (readOnlyId && (options.method || "GET").toUpperCase() !== "GET"
        && !(options.method === "POST" && path.endsWith("/outline-candidates/translate"))) throw new Error(copy("workspace.readOnly"));
    const token = readOnlyId ? "" : (local("smartstudy_personal_sessions") || {})[user?.id];
    const prefix = readOnlyId ? `/public/profiles/${encodeURIComponent(readOnlyId)}` : "";
    const controller = new AbortController();
    requests.add(controller);
    const timeout = setTimeout(() => controller.abort(), options.timeoutMs ?? (options.long ? 75000 : 25000));
    try {
      const response = await fetch(`${API_BASE}/api/workspace${prefix}${path}`, {
        ...options, signal: controller.signal,
        headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(options.headers || {}) }
      });
      if (response.ok && options.binary) return await response.blob();
      let body;
      try { body = await response.json(); }
      catch (cause) {
        if (cause.name === "AbortError") throw cause;
        const error = new Error(response.status === 401 ? copy("workspace.signInAgain") :
          response.ok ? copy("workspace.badResponse") :
          copy("workspace.serverStatus", {status: response.status}));
        error.status = response.status;
        throw error;
      }
      if (!response.ok) {
        const error = new Error(typeof body?.detail === "string" ? body.detail : copy("workspace.operationFailed"));
        error.status = response.status;
        throw error;
      }
      return body;
    } catch (error) {
      if (error.name === "AbortError") throw new Error(copy("workspace.requestCanceled"));
      throw error;
    } finally { clearTimeout(timeout); requests.delete(controller); }
  }
  const post = (path, body, long = false) => api(path, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), long
  });
  function modelConfig() {
    const config = state.apiConfig;
    if (!config?.apiKey?.trim() || config.provider === "mock") return {};
    return { model_config_override: { api_key: config.apiKey, api_url: config.apiUrl, model: config.model, use_page_images: Boolean(config.usePageImages) } };
  }

  function modelConnectionInfo() {
    if (readOnlyId) return "";
    const config = state.apiConfig;
    if (!config?.apiKey?.trim() || config.provider === "mock") return `<p class="pw-muted">${copy("workspace.modelMissing")}</p>`;
    let host = copy("workspace.endpointUnknown");
    try {
      const url = new URL(config.apiUrl);
      if (url.protocol === "https:" && !url.username && !url.password && !url.search && !url.hash) host = url.host;
    } catch {}
    return `<p class="pw-muted">${copy("workspace.modelCurrent", {host: escape(host), model: escape(config.model || copy("workspace.modelUnknown"))})}${button("settings", copy("workspace.checkConfig"))}</p>`;
  }

  function activate(profile) {
    init();
    if (readOnlyId) window.history?.replaceState(null, "", window.location.pathname);
    readOnlyId = null; sharingSaving = false;
    document.body.classList.remove("is-readonly");
    const isPersonal = personal(profile);
    document.body.classList.toggle("is-personal", isPersonal);
    abortRequests(); pendingDeletion = null; revision++;
    profileRevision++; profileSaving = false;
    user = isPersonal ? profile : null;
    requiresLogin = isPersonal && (profile.needs_reauthentication || !(local("smartstudy_personal_sessions") || {})[profile.id]);
    courses = []; detail = null; notice = ""; busy = false; questionResult = null; drafts.clear();
    sourceViews.clear();
    guideStarting = false; guideQuery = ""; guideLanguage = "zh"; guideReadingMode = "detail"; guideExpanded.clear(); guideCollapsed.clear();
    closeModal();
    if (isPersonal) {
      diagnosisRequests.cancel(); reportRequests.cancel();
      document.querySelectorAll(".view-section").forEach(node => node.classList.remove("active"));
      $("view-personal").classList.add("active");
      state.activeTab = "personal";
      render(); if (!requiresLogin) refresh();
    } else {
      $("view-personal").classList.remove("active");
      $("view-personal").replaceChildren();
      if (!document.querySelector(".view-section.active")) $("view-home").classList.add("active");
    }
  }

  async function refresh() {
    const version = revision, profileVersion = profileRevision;
    try {
      const data = await api();
      if (version !== revision) return;
      courses = data.courses;
      if (!readOnlyId && profileVersion === profileRevision && !profileSaving && !sharingSaving) syncProfile(data.profile);
      render();
    } catch (error) { if (version === revision) { requiresLogin = error.status === 401; notice = error.message; render(); } }
  }
  async function openCourse(id) {
    abortRequests(); pendingDeletion = null; const version = ++revision;
    busy = false; notice = ""; questionResult = null; detail = null; activeTab = "materials";
    guideStarting = false; guideQuery = ""; guideReadingMode = "detail"; guideExpanded.clear(); guideCollapsed.clear();
    $("view-personal").innerHTML = `<div class="pw-loading" role="status">${copy("workspace.openingCourse")}</div>`;
    try {
      const data = await api(`/courses/${encodeURIComponent(id)}`);
      if (version !== revision) return;
      detail = data; render(); schedulePoll();
    } catch (error) { if (version === revision) { notice = error.message; render(); } }
  }
  function courseAnalysisRunning(course) {
    return course?.guide?.status === "generating"
      || course?.materials.some(item => item.status === "analyzing" || documentBusy(item));
  }
  function studyOutlineStatus(course) {
    return JSON.stringify(course.materials.map(item => [
      item.id, item.study_outline?.status, item.study_outline?.done, item.study_outline?.total,
      item.study_outline?.translation_target, item.study_outline?.translation_done, item.study_outline?.translation_total,
    ]));
  }
  async function refreshCourse(studyOnly = false) {
    if (!detail) return;
    const version = revision, id = detail.course.id, refreshVersion = ++detailRefresh;
    const data = await api(`/courses/${encodeURIComponent(id)}`);
    if (version !== revision || refreshVersion !== detailRefresh) return;
    const changed = !studyOnly || courseAnalysisRunning(data) || studyOutlineStatus(detail) !== studyOutlineStatus(data);
    detail = data;
    if (changed) render();
    schedulePoll();
  }
  function pausePoll() {
    clearTimeout(poll); poll = null; detailRefresh++;
  }
  function schedulePoll() {
    clearTimeout(poll);
    const analysisRunning = courseAnalysisRunning(detail);
    const studyRunning = detail?.materials.some(item => item.study_outline?.status === "generating");
    if (!readOnlyId && !busy && !requiresLogin && (analysisRunning || studyRunning)) {
      const version = revision;
      poll = setTimeout(() => refreshCourse(!analysisRunning).catch(error => {
        if (version === revision) { requiresLogin = error.status === 401; notice = error.message; render(); schedulePoll(); }
      }), 2000);
    }
  }
  function renderSidebar() {
    $("pw-side-count").textContent = requiresLogin ? "—" : courses.length;
    document.querySelector('.pw-side-add').disabled = requiresLogin || Boolean(readOnlyId);
    document.querySelector('.pw-side-add').hidden = Boolean(readOnlyId);
    const homeLabel = document.querySelector(".pw-side-home span");
    if (homeLabel) homeLabel.textContent = readOnlyId ? copy("workspace.profileCourses") : copy("workspace.myCourses");
    $("pw-course-nav").innerHTML = courses.map(course => `<button type="button" class="pw-side-course${detail?.course.id === course.id ? " active" : ""}" data-pw="course" data-id="${escape(course.id)}"><span class="pw-color-dot ${escape(course.color)}"></span><span>${escape(courseLabel(course))}</span></button>`).join("");
  }
  function render() {
    if (!user) return;
    const focused = document.activeElement;
    const selectedInput = ["pw-outline-search", "pw-outline-title", "pw-outline-content",
      "pw-outline-alternate-title", "pw-outline-alternate-content"].includes(focused?.id) ? focused.id : "";
    const selection = selectedInput ? [focused.selectionStart, focused.selectionEnd] : null;
    rememberOutlineViewport();
    renderSidebar();
    const header = readOnlyId
      ? `<div class="pw-topline"><span class="pw-space-label">${copy("workspace.publicViewing", {name: escape(user.name)})}</span>${button("exit-public", copy("workspace.backToProfiles"))}</div>`
      : `<div class="pw-topline"><span class="pw-space-label"><span class="pw-color-dot green"></span><span>${escape(majorLabel(user))} ${copy("workspace.studySpaceSuffix")}</span></span><div class="pw-profile-actions">${requiresLogin ? "" : button("edit-profile", copy("workspace.editMajor"), false, profileSaving ? "disabled" : "")}<span class="pw-local-note">${copy("workspace.privateRecord")} ${user.is_public ? copy("workspace.contentPublic") : copy("workspace.contentPrivate")}</span></div></div>${requiresLogin ? "" : sharingPanel()}`;
    const showExpanded = expandedOutline && !requiresLogin && outlineMaterial();
    const alert = notice ? `<div class="pw-notice" role="status">${escape(typeof notice === "function" ? notice() : notice)} ${button("dismiss", copy("workspace.close"))}</div>` : "";
    $("view-personal").innerHTML = showExpanded
      ? `<div class="pw-outline-expanded">${alert}${outlinePage(true)}</div>`
      : header + alert + (requiresLogin ? recoveryPage() : detail ? coursePage() : homePage()) + deletionDialog();
    window.StudyMath?.render($("view-personal"));
    if (readOnlyId) {
      $("view-personal").querySelectorAll(".pw-dropzone, .pw-guide-management, .pw-new-course, #pw-files").forEach(node => node.hidden = true);
      document.querySelector(".pw-sidebar-label").textContent = copy("workspace.publicCourses");
      document.querySelector(".pw-side-note").textContent = copy("workspace.publicReadOnly");
    } else {
      document.querySelector(".pw-sidebar-label").textContent = copy("workspace.myWorkspace");
      document.querySelector(".pw-side-note").textContent = copy("workspace.coursePrivacy");
    }
    queueNoteFigures();
    if (!requiresLogin && activeTab === "outline") {
      mountOutlineMap();
      loadOutlineSlide();
    }
    if (selectedInput && $(selectedInput)) {
      $(selectedInput).focus({ preventScroll: true });
      $(selectedInput).setSelectionRange(...selection);
    }
  }
  function sharingPanel() {
    const url = user.is_public && user.public_id ? `/?public=${encodeURIComponent(user.public_id)}` : "";
    return `<section class="pw-sharing" aria-label="${copy("workspace.sharingTitle")}"><label><input type="checkbox" id="pw-sharing" ${user.is_public ? "checked" : ""} ${sharingSaving || profileSaving ? "disabled" : ""}> ${copy("workspace.publishProfile")}</label><p>${copy("workspace.sharingHelp")}</p>${url ? `<a href="${escape(url)}">${copy("workspace.previewProfile")}</a>` : ""}${sharingSaving ? `<span role="status">${copy("workspace.savingSharing")}</span>` : ""}</section>`;
  }
  async function changeSharing(isPublic) {
    if (!user || readOnlyId || requiresLogin || sharingSaving || profileSaving) return;
    const owner = user.id, version = revision;
    sharingSaving = true; render();
    try {
      const data = await api("/sharing", {method:"PATCH", headers:{"Content-Type":"application/json"}, body:JSON.stringify({is_public:isPublic})});
      if (version !== revision || user?.id !== owner) return;
      profileRevision++;
      syncProfile(data.profile);
      window.PublicStudyProfiles?.refresh();
      notice = isPublic ? localizedNotice("workspace.published") : localizedNotice("workspace.unpublished");
    } catch (error) { if (version === revision && user?.id === owner) notice = error.message; }
    finally { if (version === revision && user?.id === owner) { sharingSaving = false; render(); } }
  }
  async function openPublic(publicId) {
    init(); abortRequests(); revision++; profileRevision++;
    readOnlyId = publicId; sharingSaving = false; requiresLogin = false; profileSaving = false;
    courses = []; detail = null; notice = ""; busy = false; pendingDeletion = null; drafts.clear(); sourceViews.clear();
    questionResult = null; guideStarting = false; guideQuery = ""; guideLanguage = "zh"; guideExpanded.clear(); guideCollapsed.clear();
    user = {name:copy("workspace.publicProfile"), major:"", id:publicId};
    window.history?.replaceState(null, "", `${window.location.pathname}?public=${encodeURIComponent(publicId)}`);
    document.body.classList.add("is-personal", "is-readonly");
    switchRootView("workspace");
    state.activeTab = "public";
    renderSidebar();
    $("view-personal").innerHTML = `<p role="status">${copy("workspace.openingPublic")}</p>`;
    const version = revision;
    try {
      const data = await api();
      if (version !== revision) return;
      user = {...data.profile, id:publicId}; courses = data.courses;
      render();
    } catch (error) {
      if (version !== revision) return;
      $("view-personal").innerHTML = `<div class="pw-empty"><h1>${copy("workspace.publicFailed")}</h1><p>${escape(error.message)}</p>${button("exit-public", copy("workspace.backToProfiles"))}</div>`;
    }
  }
  function exitPublic() {
    if (!readOnlyId) return;
    abortRequests(); revision++; profileRevision++;
    readOnlyId = null; user = null; courses = []; detail = null;
    document.body.classList.remove("is-readonly", "is-personal");
    window.history?.replaceState(null, "", `${window.location.pathname}#public-student-profiles`);
    switchRootView("portal");
    $("public-student-profiles")?.scrollIntoView({block:"start"});
  }

  function recoveryPage() {
    return `<div class="pw-empty"><div class="pw-upload-icon">${icon("book")}</div><p class="pw-kicker">RESTORE YOUR PERSONAL SPACE</p><h1>${copy("workspace.restoreName", {name: escape(user.name)})}</h1><p>${copy("workspace.restoreHelp")}<br>${copy("workspace.restoreCredentials")}</p>${button("reauth", copy("workspace.restoreProfile"), true)}</div>`;
  }
  function homePage() {
    const materialCount = courses.reduce((sum, item) => sum + item.material_count, 0);
    const exerciseCount = courses.reduce((sum, item) => sum + item.exercise_count, 0);
    if (readOnlyId) return `<header class="pw-hero"><div><p class="pw-kicker">PUBLIC LEARNING PROFILE · READ ONLY</p><h1>${copy("workspace.publicName", {name: escape(user.name)})}</h1><p>${escape(majorLabel(user))} · ${copy("workspace.profileStats", {courses: courses.length, materials: materialCount, exercises: exerciseCount})}</p></div></header>${courses.length ? `<div class="pw-course-grid">${courses.map(course => `<button type="button" class="pw-course-card ${escape(course.color)}" data-pw="course" data-id="${escape(course.id)}"><h2>${escape(courseLabel(course))}</h2><p>${escape(course.goal)}</p><span>${copy("workspace.browseCourse")}</span></button>`).join("")}</div>` : `<p class="pw-muted">${copy("workspace.emptyProfile")}</p>`}`;
    return `<header class="pw-hero"><div><p class="pw-kicker">YOUR OWN LEARNING SPACE</p><h1>${escape(user.name)}，${courses.length ? copy("workspace.studyPrompt") : copy("workspace.firstPrompt")}</h1><p>${copy("workspace.workspaceIntro")}</p></div>${button("add-course", `${icon("add")} ${copy("workspace.addCourse")}`, true)}</header>
      <div class="pw-stats"><div><span>${copy("workspace.myCourses")}</span><strong>${courses.length}</strong></div><div><span>${copy("workspace.uploadedMaterials")}</span><strong>${materialCount}</strong></div><div><span>${copy("workspace.examplesFromSlides")}</span><strong>${exerciseCount}</strong></div></div>
      ${courses.length ? `<div class="pw-section-heading"><h2>${copy("workspace.myCourses")}</h2><span>${copy("workspace.learnAtPace")}</span></div><div class="pw-course-grid">${courses.map(course => `<button type="button" class="pw-course-card ${escape(course.color)}" data-pw="course" data-id="${escape(course.id)}"><div class="pw-course-icon">${icon("book")}</div><h3>${escape(courseLabel(course))}</h3><p>${escape(course.goal || copy("workspace.notesGoal"))}</p><div class="pw-course-meta"><span>${copy("workspace.materialCount", {materials: course.material_count, exercises: course.exercise_count})}</span>${icon("arrow")}</div></button>`).join("")}<button type="button" class="pw-new-course" data-pw="add-course">${icon("add")}<strong>${copy("workspace.nextCourse")}</strong><span>${copy("workspace.yourSchedule")}</span></button></div>` : `<div class="pw-empty"><div class="pw-empty-visual"><span class="pw-floating-page">${icon("file")}</span><span class="pw-floating-spark">${icon("spark")}</span><span class="pw-empty-book">${icon("book")}</span></div><p class="pw-kicker">A FRESH START</p><h2>${copy("workspace.emptyHeading")}</h2><p>${copy("workspace.emptyCourses")}<br>${copy("workspace.emptyStart")}</p>${button("add-course", `${icon("add")} ${copy("workspace.addFirstCourse")}`, true)}<div class="pw-start-steps"><span><b>01</b> ${copy("workspace.addCourse")}</span><i>→</i><span><b>02</b> ${copy("workspace.uploadSlides")}</span><i>→</i><span><b>03</b> ${copy("workspace.learnPractice")}</span></div></div>`}`;
  }
  function coursePage() {
    const { course, materials, attempts } = detail;
    const pages = materials.reduce((sum, item) => sum + item.readable_pages, 0);
    const exerciseCount = practiceExercises().length;
    const exerciseIds = new Set(practiceExercises().map(exercise => exercise.id));
    const answeredCount = new Set(attempts.filter(item => exerciseIds.has(item.exercise_id)).map(item => item.exercise_id)).size;
    const tabs = [["materials", copy("workspace.materials"), materials.length], ["outline", copy("workspace.outline"), ""], ["plan", copy("workspace.plan"), ""], ["practice", copy("workspace.practice"), exerciseCount], ["ask", copy("workspace.ask"), ""]].filter(([key]) => !readOnlyId || key !== "ask");
    const actions = readOnlyId ? "" : `<div class="pw-material-actions">
      ${button("upload", `${icon("upload")} ${copy("workspace.addMaterials")}`, true, busy || detail.guide?.status === "generating" ? "disabled" : "")}
      <details class="pw-course-menu" id="pw-course-menu">
        <summary id="pw-course-more" aria-label="${copy("workspace.courseMoreActions")}">${copy("workspace.courseMore")}</summary>
        <div class="pw-course-menu-panel">
          ${button("edit-course-names", copy("workspace.editCourseNames"), false, busy ? "disabled" : "")}
          ${button("delete-course", copy("workspace.deleteWholeCourse"), false, courseDeletionBlocked()
            ? `disabled title="${escape(copy("workspace.courseDeletionBlocked"))}"` : "")}
        </div>
      </details>
    </div>`;
    return `<div class="pw-course-content"><button type="button" class="pw-breadcrumb" data-pw="home">← ${readOnlyId ? copy("workspace.profileCourses") : copy("workspace.myCourses")}</button><header class="pw-hero pw-course-hero"><div><p class="pw-kicker">LEARN FROM YOUR MATERIALS</p><h1>${escape(courseLabel(course))}</h1><p>${escape(course.goal || copy("workspace.courseGoal"))}</p></div>${actions}</header>
      <div class="pw-course-summary"><span>${icon("file")} ${copy("workspace.courseMaterialCount", {count: materials.length})}</span><span>${icon("layers")} ${copy("workspace.textPages", {count: pages})}</span><span>${icon("check")} ${readOnlyId ? copy("workspace.publicExampleCount", {count: exerciseCount}) : copy("workspace.answeredExampleCount", {done: answeredCount, total: exerciseCount})}</span></div>
      <div class="pw-tabs" role="tablist" aria-label="${copy("workspace.tabsLabel")}">${tabs.map(([key, label, badge]) => `<button type="button" role="tab" aria-selected="${activeTab === key}" class="${activeTab === key ? "active" : ""}" data-pw="tab" data-id="${key}">${label}${badge !== "" ? `<span>${badge}</span>` : ""}</button>`).join("")}</div>
      <input id="pw-files" type="file" accept=".pptx,.pdf,.docx,.txt,.md" multiple hidden>
      <div class="pw-tab-panel" role="tabpanel">${activeTab === "materials" ? materialsPage() : activeTab === "outline" ? outlinePage() : activeTab === "plan" ? planPage() : activeTab === "practice" ? practicePage() : askPage()}</div></div>`;
  }
  function materialsPage() {
    return `<div class="pw-dropzone" role="group" aria-label="${copy("workspace.uploadLabel")}"><div class="pw-upload-icon">${icon("upload")}</div><div><h2>${busy ? copy("workspace.reading") : copy("workspace.dropTitle")}</h2><p>${copy("workspace.fileTypes")}</p><small>${copy("workspace.outlineUploadHelp")}</small></div>${button("upload", copy("workspace.chooseFiles"), false, busy ? "disabled" : "")}</div>
      ${!detail.materials.length ? `<div class="pw-mini-empty"><h3>${copy("workspace.emptyLibrary")}</h3><p>${copy("workspace.firstMaterialHelp")}</p></div>` : `<div class="pw-section-heading"><h2>${copy("workspace.courseMaterials")}</h2><div class="pw-material-actions">${button("clear-materials", copy("workspace.clearMaterials"), false, busy || detail.guide?.status === "generating" || detail.materials.some(item => item.status === "analyzing") ? "disabled" : "")}</div></div>${detail.materials.map(material => `<article class="pw-material-card"><div class="pw-material-top"><span class="pw-file-icon">${icon("file")}</span><div class="pw-material-name"><h3>${escape(material.filename)}</h3><p>${copy("workspace.slideStats", {readable: material.readable_pages, total: material.page_count, figures: material.figure_count || 0, exercises: material.exercises.length})}</p></div></div>${understandingPanel(material)}${material.warnings.map(warning => `<p class="pw-warning">${escape(materialMessage(warning))}</p>`).join("")}<div class="pw-material-actions">${button("outline-file", copy("workspace.openOutline"), false, `data-id="${escape(material.id)}"`)}${button("delete-material", copy("workspace.deleteMaterial"), false, `data-id="${escape(material.id)}" ${busy || material.status === "analyzing" || detail.guide?.status === "generating" ? "disabled" : ""}`)}</div>${sourceViewer(material)}</article>`).join("")}`}`;
  }
  function understandingPanel(material) {
    if (readOnlyId) return "";
    if (!/\.(pdf|pptx|docx)$/i.test(material.filename) || !material.has_source) return "";
    const state = material.understanding || {}, working = documentBusy(material);
    const labels = { queued: copy("workspace.parseQueued"), parsing: copy("workspace.parseRunning"), ready: copy("workspace.parseReady"), failed: copy("workspace.parseFailed") };
    return `<section class="pw-understanding" aria-label="${copy("workspace.understandingLabel")}" role="status"><strong>${escape(labels[state.status] || copy("workspace.parseUpgrade"))}${state.engine ? ` · ${escape(state.engine === "mineru" ? "MinerU" : "Docling")}` : ""}</strong>
      <p>${escape(state.message ? materialMessage(state.message) : copy("workspace.parseHelp"))}</p>
      ${state.status === "ready" ? `<p>${copy("workspace.parserCounts", {blocks: Number(state.block_count || 0), formulas: Number(state.formula_count || 0), review: Number(state.review_blocks || 0), seconds: Number(state.elapsed_seconds || 0)})}</p><small>${copy("workspace.parseChecked")}</small>` : ""}
      ${state.engine === "docling" ? `<p class="pw-warning">${copy("workspace.doclingFormula")}</p>` : ""}${button("understand", working ? copy("workspace.parseBusy") : copy("workspace.parseAgain"), false, `data-id="${escape(material.id)}" ${working || busy || material.status === "analyzing" || detail.guide?.status === "generating" ? "disabled" : ""}`)}${!working && !busy && material.status !== "analyzing" && detail.guide?.status !== "generating" ? `<details class="pw-parser-options"><summary>${copy("workspace.parseMethod")}</summary><p>${copy("workspace.parseMethodHelp")}</p>${["docling", "mineru"].map(engine => button("understand", engine === "docling" ? copy("workspace.useDocling") : copy("workspace.useMineru"), false, `data-id="${escape(material.id)}" data-engine="${engine}"`)).join(" ")}</details>` : ""}</section>`;
  }
  async function understandDocument(id, engine = "") {
    if (busy || !detail) return;
    abortRequests();
    const version = ++revision, courseId = detail.course.id;
    busy = true; pausePoll();
    try {
      await post(`/courses/${encodeURIComponent(courseId)}/materials/${encodeURIComponent(id)}/understand${engine ? `?engine=${encodeURIComponent(engine)}` : ""}`, {});
      if (version !== revision) return;
      notice = localizedNotice("workspace.parsingStarted");
      await refreshCourse();
    } catch (error) { if (version === revision) notice = error.message; }
    finally { if (version === revision) { busy = false; render(); schedulePoll(); } }
  }
  function sourceView(id) {
    if (!sourceViews.has(id)) sourceViews.set(id, { open: false, query: "", index: 0 });
    return sourceViews.get(id);
  }
  function newOutlineView(materialId = "", mode = "list") {
    return {
      materialId, mode, pageId: "", query: "", title: "", content: "", formSource: "", parentId: "",
      editId: null, formOpen: false, saving: false, selected: "", showSuggestions: null, expansion: new Map(), viewport: null,
      mapView: null, generatingStudy: false, alternateTitle: "", alternateContent: "", formLanguage: window.SiteI18n.language,
      candidateTranslations: {}, candidateRequests: new Set(), candidateErrors: new Set(),
    };
  }
  function outlineMaterial() {
    return detail?.materials.find(item => item.id === outline.materialId) || detail?.materials[0];
  }
  function hasSlidePreview(material) {
    return material.has_source && /\.(pdf|pptx)$/i.test(material.filename);
  }
  function outlinePages(material) {
    if (!hasSlidePreview(material)) return material.pages;
    const found = new Map(material.pages.map(page => [page.number, page]));
    const kind = /\.pptx$/i.test(material.filename) ? "slide" : "page";
    return Array.from({ length: material.page_count }, (_, index) =>
      found.get(index + 1) || { id: `${material.id}:p${index + 1}`, number: index + 1, kind, title: "", text: "" });
  }
  function currentOutlinePage(pages) {
    return pages.find(page => page.id === outline.pageId) || pages[0];
  }
  function openOutlineFile(id) {
    if (outline.saving || !detail?.materials.some(item => item.id === id)) return;
    outline = newOutlineView(id, outline.mode);
    outlineMap = null;
    activeTab = "outline";
    render();
    $("pw-outline-search")?.focus();
  }
  function openOutlinePage(id, focus = true) {
    const material = outlineMaterial();
    if (outline.saving || !material || activeTab !== "outline") return;
    const pages = outlinePages(material);
    const index = pages.findIndex(page => page.id === id);
    if (index < 0) return;
    const page = pages[index];
    outline.pageId = id;
    if (!outline.editId) outline.formSource = id;
    $("pw-outline-page-picker").value = id;
    const sourceSelect = $("pw-outline-link");
    if (sourceSelect && !outline.editId) sourceSelect.value = id;
    for (const [control, destination] of [
      ["pw-outline-prev", pages[index - 1]], ["pw-outline-next", pages[index + 1]], ["pw-outline-use-page", page],
    ]) {
      const button = $(control);
      if (!button) continue;
      button.dataset.id = destination?.id || "";
      button.disabled = !destination;
    }
    for (const link of $("view-personal").querySelectorAll(".pw-outline-source-links [data-pw='outline-page']")) {
      link.setAttribute("aria-current", String(link.dataset.id === id));
    }
    const source = $("pw-outline-source").firstElementChild;
    if (source) source.id = "pw-source-" + id;
    if (hasSlidePreview(material)) {
      const frame = $("pw-outline-slide");
      if (frame.dataset.page !== id) paintOutlineSlide(frame, page);
      $("pw-outline-caption").textContent = material.filename + " · " + pageLabel(page);
      void loadOutlineSlide();
    } else if (source) {
      source.textContent = page.text;
    }
    updateOutlineBrief(material, page);
    if (focus) $("pw-outline-reader")?.focus();
  }
  function resetOutlineForm() {
    Object.assign(outline, { title: "", content: "", alternateTitle: "", alternateContent: "",
      formLanguage: window.SiteI18n.language, parentId: "", editId: null, formOpen: false, formSource: outline.pageId });
  }
  function outlineOtherLanguage() {
    return outline.formLanguage === "en" ? "zh" : "en";
  }
  function editOutlinePoint(id) {
    const point = outlineMaterial()?.outline_points?.find(item => item.id === id);
    if (!point || outline.saving) return;
    const formLanguage = point.title_en || point.content_en ? "zh" : point.title_zh || point.content_zh ? "en"
      : /\p{Script=Han}/u.test(point.title + (point.content || "")) ? "zh" : "en";
    const alternate = formLanguage === "en" ? "zh" : "en";
    Object.assign(outline, {
      title: point.title, content: point.content || "", editId: id, formOpen: true,
      formLanguage, alternateTitle: point[`title_${alternate}`] || "", alternateContent: point[`content_${alternate}`] || "",
      parentId: point.parent_id || "", formSource: point.source_id || "",
    });
    render();
    $("pw-outline-title")?.focus();
  }
  function outlineCandidates(material) {
    if (readOnlyId || !(outline.showSuggestions ?? !material.outline_points?.length)) return [];
    return window.OutlineMap?.suggestions(material, candidateTranslations(material), window.SiteI18n.language) || [];
  }
  function candidateTranslations(material, view = outline) {
    const saved = material.outline_candidate_translations;
    const local = view.candidateTranslations[material.id];
    return { zh: { ...saved?.zh, ...local?.zh }, en: { ...saved?.en, ...local?.en } };
  }
  function outlineMapLanguage(material) {
    const language = window.SiteI18n.language;
    const study = studyMap(material);
    return window.OutlineMap?.localizeMap(
      study, material.outline_points || [], study ? [] : outlineCandidates(material),
      candidateTranslations(material)[language], language,
    );
  }
  function candidateTranslationStatus(material, localized) {
    const remaining = localized?.missing.size;
    if (!remaining) return "";
    const failed = outline.candidateErrors.has(material.id + ":" + window.SiteI18n.language);
    return `<p class="pw-muted" role="status"><span id="pw-outline-translation-message">${copy(failed
      ? "workspace.outlineCandidateTranslationFailed" : "workspace.outlineCandidateTranslating", { remaining })}</span>
      ${failed ? button("outline-retry-candidates", copy("workspace.outlineCandidateRetry")) : ""}</p>`;
  }
  async function translateOutlineMap(material) {
    const view = outline, language = window.SiteI18n.language;
    const key = material.id + ":" + language;
    if (view.candidateRequests.has(key) || view.candidateErrors.has(key)) return;
    const visible = () => outline === view && activeTab === "outline" && outline.mode === "map"
      && outlineMaterial()?.id === material.id && window.SiteI18n.language === language && !requiresLogin;
    if (!visible() || !outlineMapLanguage(material)?.missing.size) return;
    view.candidateRequests.add(key);
    const path = `/courses/${encodeURIComponent(detail.course.id)}/materials/${encodeURIComponent(material.id)}/outline-candidates/translate`;
    let batchSize = 4;
    let changed = false;
    try {
      while (visible()) {
        const batch = Array.from(outlineMapLanguage(outlineMaterial()).missing).slice(0, batchSize);
        if (!batch.length) break;
        let result;
        try {
          result = await api(path, {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ language, entries: batch.map(([, entry]) => entry) }),
            timeoutMs: 120000,
          });
        } catch (error) {
          if (error.status !== 503 || batch.length === 1) throw error;
          batchSize = Math.floor(batch.length / 2);
          continue;
        }
        const cached = (view.candidateTranslations[material.id] ||= {});
        const cache = (cached[language] ||= {});
        batch.forEach(([source], index) => { cache[source] = result.entries[index]; });
        changed = true;
        if (visible()) {
          const { missing } = outlineMapLanguage(outlineMaterial());
          if (missing.has(batch[0][0])) throw new Error("Incomplete outline translation");
          const message = $("pw-outline-translation-message");
          if (message && missing.size) {
            message.textContent = copy("workspace.outlineCandidateTranslating", { remaining: missing.size });
          }
        }
      }
    } catch {
      view.candidateErrors.add(key);
      changed = true;
    } finally {
      view.candidateRequests.delete(key);
      if (visible() && changed) render();
    }
  }
  function studyMap(material) {
    return outline.mapView !== "index" && material.study_outline?.nodes?.length ? material.study_outline : null;
  }
  function setOutlineMapView(view) {
    Object.assign(outline, { mapView: view, selected: "", viewport: null });
    outlineMap = null;
    render();
  }
  async function generateStudyOutline() {
    const material = outlineMaterial();
    if (!material || readOnlyId || outline.generatingStudy || material.study_outline?.status === "generating") return;
    const view = outline, version = revision;
    const path = `/courses/${encodeURIComponent(detail.course.id)}/materials/${encodeURIComponent(material.id)}/study-outline`;
    pausePoll();
    view.generatingStudy = true;
    view.mapView = null;
    notice = "";
    render();
    try {
      const state = await post(path + "?language=" + window.SiteI18n.language, {});
      if (version !== revision) return;
      const current = detail.materials.find(item => item.id === material.id);
      if (current) current.study_outline = state;
    } catch (error) {
      if (version === revision) notice = error.message;
    } finally {
      if (version === revision) {
        view.generatingStudy = false;
        render();
        schedulePoll();
      }
    }
  }
  function selectedOutlinePoint(material, localized = outlineMapLanguage(material)) {
    if (!localized || localized.missing.size) return null;
    const study = localized.study;
    if (study) {
      const item = study.nodes.find(node => "study:" + node.id === outline.selected);
      if (!item) return null;
      const pages = new Map(outlinePages(material).map(page => [page.number, page]));
      const sources = item.pages.map(number => pages.get(number)).filter(Boolean);
      const branch = study.nodes.some(node => node.parent_id === item.id);
      const trail = [];
      for (let parent = item.parent_id; parent;) {
        const node = study.nodes.find(candidate => candidate.id === parent);
        if (!node) break;
        trail.unshift(localizedText(node, "title"));
        parent = node.parent_id;
      }
      const saved = (material.outline_points || []).find(point =>
        point.title === item.title && sources.some(page => page.id === point.source_id));
      return { ...item, id: saved?.id || outline.selected, source_id: sources[0]?.id, sources, trail,
        branch, mastered: saved?.mastered, suggested: !saved && !branch };
    }
    return localized.points.find(point => point.id === outline.selected)
      || localized.candidates.find(point => point.id === outline.selected);
  }
  function openExpandedOutline() {
    if (expandedOutline || activeTab !== "outline" || outline.mode !== "map" || !outlineMaterial()) return;
    const { pathname, search, hash } = window.location;
    window.history.pushState({ outlineMap: { revision, returnUrl: pathname + search + hash } }, "", pathname + search + "#mind-map");
    syncOutlineMapHistory();
  }
  function syncOutlineMapHistory() {
    const open = Boolean(user && !requiresLogin && outlineMaterial() && window.history.state?.outlineMap?.revision === revision);
    if (open === expandedOutline) return;
    expandedOutline = open;
    if (open) {
      activeTab = "outline";
      outline.mode = "map";
    }
    render();
    if (open) {
      window.scrollTo(0, 0);
      $("pw-outline-expanded-title")?.focus({ preventScroll: true });
    } else {
      $("pw-outline-open-map")?.focus();
    }
  }
  function rememberOutlineViewport() {
    if (!outlineMap) return;
    const panel = outlineMap.view.e_panel;
    outline.viewport = { left: panel.scrollLeft, top: panel.scrollTop, zoom: outlineMap.view.zoom_current };
    outlineMap = null;
  }
  function focusOutlineNode(id, reveal = false) {
    const node = Array.from($("pw-outline-map")?.querySelectorAll("jmnode") ?? [])
      .find(item => item.getAttribute("nodeid") === id);
    if (reveal) node?.scrollIntoView({ block: "nearest", inline: "nearest" });
    node?.focus({ preventScroll: true });
  }
  function mountOutlineMap() {
    const container = $("pw-outline-map"), material = outlineMaterial();
    if (!container || outline.mode !== "map" || !material) return;
    if (!window.jsMind || !window.OutlineMap) {
      container.textContent = copy("workspace.outlineMapUnavailable");
      return;
    }
    const localized = outlineMapLanguage(material);
    if (localized.missing.size) {
      void translateOutlineMap(material);
      return;
    }
    const { study, points, candidates } = localized;
    const { mind, labels } = study ? window.OutlineMap.studyData(study, material.filename, outline.expansion) : window.OutlineMap.dataFor(
      material.filename, points, candidates, outline.expansion, copy("workspace.outlineSuggestions"),
    );
    outlineMap = window.OutlineMap.mount(container, labels, mind, id => {
      if (outline.saving) return;
      outline.selected = id;
      const point = selectedOutlinePoint(material, localized);
      if (point?.source_id && !point.branch) openOutlinePage(point.source_id, false);
      const target = $("pw-outline-map-detail");
      const activePage = currentOutlinePage(outlinePages(material));
      target.innerHTML = outlineMapDetailContent(point, "", activePage?.id, study);
      window.StudyMath?.render(target);
      outlineMap.select_node(id);
      for (const node of container.querySelectorAll("jmnode[nodeid]")) {
        node.setAttribute("aria-pressed", String(node.getAttribute("nodeid") === id));
      }
      if (study && point && !point.branch && window.matchMedia("(max-width: 760px)").matches) {
        $("pw-outline-reader")?.scrollIntoView({ block: "start" });
        $("pw-outline-reader")?.focus({ preventScroll: true });
      } else {
        focusOutlineNode(id);
      }
    }, (id, expanded) => outline.expansion.set(id, expanded), outline.selected, Boolean(study));
    if (outline.viewport) {
      outlineMap.view.set_zoom(outline.viewport.zoom);
      outlineMap.view.e_panel.scrollLeft = outline.viewport.left;
      outlineMap.view.e_panel.scrollTop = outline.viewport.top;
    }
  }
  function outlineMapDetailContent(point, disabled, activePage, study) {
    if (point) return outlineMapDetails(point, disabled, activePage);
    return study ? `<div class="pw-study-outline-overview">
      <h2>${copy("workspace.studyMapOverview")}</h2><p>${copy("workspace.studyMapHint")}</p>
    </div>` : "";
  }
  function outlineMapDetails(point, disabled, activePage) {
    if (!point) return "";
    const action = point.branch ? "" : point.suggested
      ? button("outline-add-suggestion", copy("workspace.outlineAddSuggestion"), true, disabled)
      : outlinePointActions(point, disabled);
    return `<div class="pw-outline-map-detail" aria-live="polite">
      ${point.trail?.length ? `<p class="pw-study-outline-trail">${point.trail.map(escape).join(" › ")}</p>` : ""}
      <h3>${escape(localizedText(point, "title"))}</h3>
      ${point.content ? `<p>${escape(localizedText(point, "content"))}</p>` : point.branch ? "" : `<p>${copy("workspace.outlineExistingContent")}</p>`}
      <div class="pw-outline-source-links">${(point.sources || []).map(page =>
        button("outline-page", pageLabel(page), false,
          `data-id="${escape(page.id)}" aria-current="${page.id === activePage}" ${disabled}`)).join("")}${action}
        ${point.trail && !point.branch ? button("outline-focus-map", copy("workspace.studyMapBackToNode")) : ""}
      </div></div>`;
  }
  function outlinePointActions(point, disabled) {
    const attrs = `data-id="${escape(point.id)}" ${disabled}`;
    return `${button("outline-edit", copy("workspace.outlineEdit"), false, attrs)}
      ${button("outline-master", copy(point.mastered ? "workspace.outlineMastered" : "workspace.outlineMark"), false,
        `${attrs} data-mastered="${Boolean(point.mastered)}" aria-pressed="${Boolean(point.mastered)}"`)}`;
  }
  function outlineResults(material) {
    const query = searchText(outline.query);
    if (!query) return "";
    const results = material.pages.filter(page => searchText(page.title + " " + page.text).includes(query));
    if (!results.length) return `<p class="pw-muted" role="status">${copy("workspace.noMatches")}</p>`;
    return `<p class="pw-muted" role="status">${copy("workspace.pageMatches", { count: results.length, total: material.page_count })}</p>
      <ul class="pw-outline-results">${results.map(page => {
        const text = page.text.replace(/\s+/g, " ");
        const index = searchText(text).indexOf(query);
        const start = Math.max(index - 48, 0);
        const excerpt = (start ? "…" : "") + text.slice(start, start + 145) + (text.length > start + 145 ? "…" : "");
        return `<li>${button("outline-page", `${pageLabel(page)} · ${escape(page.title.slice(0, 90))}`, false,
          `data-id="${escape(page.id)}"`)}<p>${escape(excerpt)}</p></li>`;
      }).join("")}</ul>`;
  }
  function outlineSlideImage(page) {
    const key = "outline:" + page.id;
    const image = previews.get(key);
    if (image) {
      return `<a href="${escape(image.url)}" target="_blank" rel="noopener noreferrer"
        aria-label="${copy("workspace.outlineEnlarge")}"><img src="${escape(image.url)}" alt="${escape(pageLabel(page))}"></a>`;
    }
    const error = previewErrors.get(key);
    if (error) return `<div class="pw-slide-placeholder"><p role="status">${escape(error)}</p>
      ${button("outline-retry-slide", copy("workspace.outlineRetrySlide"))}</div>`;
    return `<div class="pw-slide-placeholder" role="status">${copy("workspace.outlineLoadingSlide")}</div>`;
  }
  function paintOutlineSlide(frame, page) {
    const previous = frame.querySelector("img");
    if (previous?.naturalWidth && previous.naturalHeight) {
      frame.style.aspectRatio = `${previous.naturalWidth} / ${previous.naturalHeight}`;
    }
    frame.dataset.page = page.id;
    frame.innerHTML = outlineSlideImage(page);
    const image = frame.querySelector("img");
    const releaseSpace = () => {
      if (frame.contains(image)) frame.style.aspectRatio = "";
    };
    if (image?.naturalWidth) releaseSpace();
    else image?.addEventListener("load", releaseSpace, { once: true });
  }
  async function loadOutlineSlide() {
    if (activeTab !== "outline" || !detail) return;
    const material = outlineMaterial();
    if (!material || !hasSlidePreview(material)) return;
    const page = currentOutlinePage(outlinePages(material));
    if (!page) return;
    const key = "outline:" + page.id;
    if (previews.has(key) || previewErrors.has(key) || previewRequests.has(key)) return;
    const version = revision;
    previewRequests.add(key);
    try {
      const path = `/courses/${encodeURIComponent(detail.course.id)}/materials/${encodeURIComponent(material.id)}/pages/${page.number}/preview`;
      const blob = await api(path, { binary: true, long: true });
      if (version === revision) previews.set(key, { url: URL.createObjectURL(blob) });
    } catch (error) {
      if (version === revision) previewErrors.set(key, error.message);
    } finally {
      if (version === revision) {
        previewRequests.delete(key);
        const frame = $("pw-outline-slide");
        if (frame?.dataset.page === page.id) paintOutlineSlide(frame, page);
      }
    }
  }
  function outlineBriefPanel(page, material) {
    if (readOnlyId) return "";
    const language = window.SiteI18n.language;
    const key = `${page.id}:${language}`;
    const brief = material.slide_briefs?.[page.number]?.[language];
    if (brief) return `<section class="pw-slide-brief">
      <h3>${copy("workspace.outlineSummary")}</h3><p>${escape(brief.summary)}</p>
      ${brief.understanding ? `<h3>${copy("workspace.outlineUnderstanding")}</h3><p>${escape(brief.understanding)}</p>` : ""}
    </section>`;
    const config = modelConfig().model_config_override;
    const pending = briefRequests.has(key);
    const needsImage = hasSlidePreview(material) && (config?.use_page_images || !page.text.trim());
    return `<section class="pw-slide-brief">
      <div class="pw-slide-brief-heading">
        <h3>${copy("workspace.outlineBrief")}</h3>
        ${config ? button("outline-generate-brief", copy(pending ? "workspace.outlineBriefLoading" : "workspace.outlineGenerateBrief"), true, pending ? "disabled" : "")
          : button("settings", copy("workspace.openApi"))}
      </div>
      <p class="pw-muted">${copy(config ? (needsImage ? "workspace.outlineBriefImageHint" : "workspace.outlineBriefHint") : "workspace.outlineBriefSetup")}</p>
      ${briefErrors.has(key) ? `<p class="pw-error" role="alert">${escape(briefErrors.get(key))}</p>` : ""}
    </section>`;
  }
  function updateOutlineBrief(material, page) {
    const target = $("pw-outline-brief");
    if (!target) return;
    target.innerHTML = outlineBriefPanel(page, material);
    window.StudyMath?.render(target);
  }
  async function generateOutlineBrief() {
    const material = outlineMaterial();
    if (readOnlyId || requiresLogin || !material) return;
    const page = currentOutlinePage(outlinePages(material));
    if (!page) return;
    const language = window.SiteI18n.language;
    const key = `${page.id}:${language}`;
    const config = modelConfig();
    if (!config.model_config_override || briefRequests.has(key) || material.slide_briefs?.[page.number]?.[language]) return;
    const version = revision;
    briefRequests.add(key); briefErrors.delete(key); updateOutlineBrief(material, page);
    try {
      const path = `/courses/${encodeURIComponent(detail.course.id)}/materials/${encodeURIComponent(material.id)}/pages/${page.number}/brief`;
      const brief = await post(path, { ...config, language }, true);
      if (version !== revision) return;
      const current = detail.materials.find(item => item.id === material.id);
      if (!current) return;
      current.slide_briefs ||= {};
      current.slide_briefs[page.number] ||= {};
      current.slide_briefs[page.number][language] = brief;
    } catch (error) {
      if (version === revision) briefErrors.set(key, error.message);
    } finally {
      if (version === revision) {
        briefRequests.delete(key);
        const current = outlineMaterial();
        if (activeTab === "outline" && current?.id === material.id && window.SiteI18n.language === language
            && currentOutlinePage(outlinePages(current))?.id === page.id) {
          updateOutlineBrief(current, page);
        }
      }
    }
  }
  function outlinePage(expanded = false) {
    const material = outlineMaterial();
    if (!material) return noMaterials();
    const pages = outlinePages(material);
    const byId = new Map(pages.map(page => [page.id, page]));
    const page = currentOutlinePage(pages);
    const pageIndex = pages.indexOf(page);
    const points = material.outline_points || [];
    const mastered = points.filter(item => item.mastered).length;
    const disabled = outline.saving ? "disabled" : "";
    const pageOptions = (value) => pages.map(item =>
      `<option value="${escape(item.id)}" ${item.id === value ? "selected" : ""}>${pageLabel(item)}${item.title ? " · " + escape(item.title.slice(0, 80)) : ""}</option>`
    ).join("");
    const mapMode = outline.mode === "map";
    const study = studyMap(material);
    const studyStatus = material.study_outline?.status;
    const translationTarget = material.study_outline?.translation_target;
    const generatingStudy = outline.generatingStudy || studyStatus === "generating";
    const done = translationTarget ? material.study_outline.translation_done : material.study_outline?.done;
    const total = translationTarget ? material.study_outline.translation_total : material.study_outline?.total;
    const studyProgress = total ? ` · ${done} / ${total}` : "";
    const showingSuggestions = !readOnlyId && (outline.showSuggestions ?? !points.length);
    const parentOptions = points.filter(point => point.id !== outline.editId).map(point =>
      `<option value="${escape(point.id)}" ${point.id === outline.parentId ? "selected" : ""}>${escape(localizedText(point, "title"))}</option>`
    ).join("");
    const primaryLanguage = copy(`workspace.outlineLanguage.${outline.formLanguage}`);
    const alternateLanguage = copy(`workspace.outlineLanguage.${outlineOtherLanguage()}`);
    const form = !readOnlyId && (!mapMode || outline.formOpen || outline.title) ? `<form id="pw-outline-form">
      <label for="pw-outline-title">${copy("workspace.outlinePoint")} · ${primaryLanguage}</label>
      <input id="pw-outline-title" class="form-input" required maxlength="160" value="${escape(outline.title)}" ${disabled}>
      <label for="pw-outline-content">${copy("workspace.outlineContent")} · ${primaryLanguage}</label>
      <textarea id="pw-outline-content" class="form-input" required rows="3" maxlength="1200"
        placeholder="${copy("workspace.outlineContentHint")}" ${disabled}>${escape(outline.content)}</textarea>
      <details class="pw-outline-alternate" ${outline.alternateTitle || outline.alternateContent ? "open" : ""}>
        <summary>${copy("workspace.outlineAlternate", {language: alternateLanguage})}</summary>
        <label for="pw-outline-alternate-title">${copy("workspace.outlinePoint")} · ${alternateLanguage}</label>
        <input id="pw-outline-alternate-title" class="form-input" maxlength="160" value="${escape(outline.alternateTitle)}" ${disabled}>
        <label for="pw-outline-alternate-content">${copy("workspace.outlineContent")} · ${alternateLanguage}</label>
        <textarea id="pw-outline-alternate-content" class="form-input" rows="3" maxlength="1200" ${disabled}>${escape(outline.alternateContent)}</textarea>
      </details>
      ${parentOptions ? `<label for="pw-outline-parent">${copy("workspace.outlineParent")}</label>
        <select id="pw-outline-parent" class="form-input" ${disabled}>
          <option value="">${copy("workspace.outlineTopLevel")}</option>${parentOptions}</select>` : ""}
      <label for="pw-outline-link">${copy("workspace.outlineSource")}</label>
      <select id="pw-outline-link" class="form-input" ${disabled}><option value="">${copy("workspace.outlineUnlinked")}</option>${pageOptions(outline.formSource)}</select>
      <div class="pw-material-actions">
        <button type="submit" class="pw-btn pw-primary" ${disabled}>${copy(outline.editId ? "workspace.outlineSave" : "workspace.outlineAdd")}</button>
        ${outline.editId || mapMode ? button("outline-cancel", copy("workspace.cancel"), false, disabled) : ""}
      </div>
    </form>` : "";
    const localizedMap = mapMode ? outlineMapLanguage(material) : null;
    const pendingMap = Boolean(localizedMap?.missing.size);
    const mapDetails = mapMode ? `<div id="pw-outline-map-detail">${pendingMap ? "" : outlineMapDetailContent(
      selectedOutlinePoint(material, localizedMap), disabled, page?.id, study,
    )}</div>` : "";
    const studyBranches = new Set(study?.nodes.map(node => node.parent_id).filter(Boolean));
    const studyCounts = study ? copy("workspace.studyMapCounts", {
      branches: study.nodes.filter(node => !node.parent_id).length,
      points: study.nodes.length - studyBranches.size,
    }) : "";
    return `<div class="pw-outline-toolbar">
      ${expanded ? `<div class="pw-outline-expanded-heading">
        ${button("outline-close-map", "‹ " + copy("workspace.outlineCloseMap"))}
        <h1 id="pw-outline-expanded-title" tabindex="-1">${copy("workspace.outlineMap")}</h1>
      </div>` : ""}
      <div class="pw-outline-picker">
      <label for="pw-outline-material">${copy("workspace.outlineMaterial")}</label>
      <select id="pw-outline-material" class="form-input" ${disabled}>${detail.materials.map(item =>
        `<option value="${escape(item.id)}" ${item.id === material.id ? "selected" : ""}>${escape(item.filename)}</option>`
      ).join("")}</select>
    </div><div class="pw-outline-modes" role="group" aria-label="${copy("workspace.outline")}">
      ${expanded ? "" :
      ["list", "map"].map(mode => button("outline-mode", copy(mode === "map" ? "workspace.outlineMap" : "workspace.outlineList"),
        outline.mode === mode, `data-id="${mode}" aria-pressed="${outline.mode === mode}"`)).join("")}
      ${button("outline-language", copy("workspace.outlineSwitchLanguage"), false, `id="pw-outline-language" aria-label="${copy("site.switchLanguage")}"`)}
    </div></div>
    <div class="pw-outline-layout${mapMode ? " pw-outline-layout-map" : ""}">
      <section class="pw-outline-panel" aria-labelledby="${expanded ? "pw-outline-expanded-title" : "pw-outline-heading"}">
        ${expanded ? "" : `<h2 id="pw-outline-heading">${copy("workspace.outline")}</h2>`}
        ${readOnlyId || expanded ? "" : `<p class="pw-muted">${copy("workspace.outlineProgress", { mastered, total: points.length })}</p>
          ${points.length ? `<progress max="${points.length}" value="${mastered}" aria-label="${copy("workspace.outlineMastery")}" ></progress>` : ""}`}
        ${expanded ? "" : form}
        ${mapMode ? `<div class="pw-outline-map-controls">
          ${material.study_outline?.nodes?.length ? `
            ${button("outline-map-view", copy("workspace.studyMap"), Boolean(study), `data-id="study" aria-pressed="${Boolean(study)}"`)}
            ${button("outline-map-view", copy("workspace.studyMapIndex"), !study, `data-id="index" aria-pressed="${!study}"`)}` : ""}
          ${studyStatus === "ready" || translationTarget ? "" : button("outline-generate-study", copy(generatingStudy ? "workspace.studyMapGenerating" :
              studyStatus === "failed" || studyStatus === "interrupted" ? "workspace.studyMapRetry" : "workspace.studyMapGenerate"),
              true, generatingStudy ? "disabled" : "")}
          ${button("outline-zoom", "−", false, `data-id="out" aria-label="${copy("workspace.outlineZoomOut")}"`)}
          ${button("outline-zoom", "+", false, `data-id="in" aria-label="${copy("workspace.outlineZoomIn")}"`)}
          ${button("outline-new", copy("workspace.outlineAdd"), false, disabled)}
          ${study ? "" : button("outline-toggle-suggestions", copy(showingSuggestions ? "workspace.outlineHideSuggestions" : "workspace.outlineShowSuggestions"))}
          ${expanded ? "" : button("outline-open-map", icon("expand") + copy("workspace.outlineOpenMap"), true, 'id="pw-outline-open-map"')}
        </div>
        ${generatingStudy ? `<p class="pw-muted" role="status">${copy(translationTarget ? "workspace.studyMapTranslating" : "workspace.studyMapBackground")}${studyProgress}</p>`
          : study && studyStatus !== "ready" && !translationTarget ? `<p class="pw-muted" role="status">${copy("workspace.studyMapPartial")}${studyProgress}</p>` : ""}
        ${studyStatus === "failed" ? `<p class="pw-error" role="status">${copy(material.study_outline.error === "model" ? "workspace.studyMapModelError" : "workspace.studyMapStructureError")}</p>` : ""}
        ${study ? `<p class="pw-muted pw-study-outline-status">${studyCounts}</p>` : ""}
        ${candidateTranslationStatus(material, localizedMap)}
        <div id="pw-outline-map" ${pendingMap ? "hidden" : ""} class="pw-outline-map${study ? " pw-study-outline-map" : ""}" role="group" aria-label="${copy(study ? "workspace.studyMap" : "workspace.outlineMap")}"></div>
        <p class="pw-muted">${copy(study ? "workspace.studyMapHint" : showingSuggestions && !outlineCandidates(material).length ? "workspace.outlineSuggestionEmpty" : "workspace.outlineMapHint")}</p>
        ${expanded || study ? "" : mapDetails}` : points.length ? `<ol class="pw-outline-points">${points.map(point => {
          const source = byId.get(point.source_id);
          const parent = points.find(item => item.id === point.parent_id);
          return `<li><strong>${escape(localizedText(point, "title"))}</strong>
          ${parent ? `<small class="pw-outline-parent">${escape(localizedText(parent, "title"))}</small>` : ""}
          ${point.content ? `<p class="pw-outline-point-text">${escape(localizedText(point, "content"))}</p>` : ""}
          <div class="pw-material-actions">
            ${source ? button("outline-page", pageLabel(source), false, `data-id="${escape(source.id)}"`) : `<span class="pw-muted">${copy("workspace.outlineUnlinked")}</span>`}
            ${outlinePointActions(point, disabled)}
          </div></li>`;
        }).join("")}</ol>` : `<p class="pw-muted">${copy(readOnlyId ? "workspace.outlinePublicEmpty" : "workspace.outlineEmpty")}</p>`}
      </section>
      <section class="pw-outline-panel" id="pw-outline-reader" tabindex="-1" aria-labelledby="pw-outline-reader-heading">
        ${expanded ? form : ""}${expanded || (mapMode && study) ? mapDetails : ""}
        <h2 id="pw-outline-reader-heading">${copy("workspace.outlineRead")}</h2>
        <label for="pw-outline-search">${copy("workspace.searchMaterial")}</label>
        <input id="pw-outline-search" class="form-input" type="search" maxlength="200" value="${escape(outline.query)}" placeholder="${copy("workspace.outlineSearchHint")}">
        <div id="pw-outline-results">${outlineResults(material)}</div>
        ${page ? `<div class="pw-outline-navigation">
          <div><label for="pw-outline-page-picker">${copy("workspace.jumpTo")}</label>
          <select id="pw-outline-page-picker" class="form-input" ${disabled}>${pageOptions(page.id)}</select></div>
          ${[-1, 1].map(offset => {
            const adjacent = pages[pageIndex + offset];
            return button("outline-page", copy(offset < 0 ? "workspace.prevPage" : "workspace.nextPage"), false,
              `id="pw-outline-${offset < 0 ? "prev" : "next"}" data-id="${escape(adjacent?.id)}" ${adjacent ? disabled : "disabled"}`);
          }).join("")}
          ${button("outline-use-page", copy("workspace.outlineUsePage"), false, `id="pw-outline-use-page" data-id="${escape(page.id)}" ${disabled}`)}
        </div>
        <div id="pw-outline-source">${hasSlidePreview(material) ? `<figure class="pw-original-slide" id="pw-source-${escape(page.id)}">
          <div id="pw-outline-slide" data-page="${escape(page.id)}">${outlineSlideImage(page)}</div>
          <figcaption id="pw-outline-caption">${escape(material.filename)} · ${pageLabel(page)}</figcaption>
        </figure>` : `<pre class="pw-outline-source-text" id="pw-source-${escape(page.id)}">${escape(page.text)}</pre>`}</div>
        <div id="pw-outline-brief">${outlineBriefPanel(page, material)}</div>` : `<p class="pw-muted">${copy("workspace.noMatches")}</p>`}
      </section>
    </div>`;
  }
  async function saveOutlinePoint(id, values, resetForm = false) {
    const material = outlineMaterial();
    if (outline.saving || readOnlyId || requiresLogin || !material) return;
    const view = outline, version = revision;
    const base = `/courses/${encodeURIComponent(detail.course.id)}/materials/${encodeURIComponent(material.id)}/outline`;
    pausePoll();
    view.saving = true;
    render();
    try {
      const point = await api(id ? base + "/" + encodeURIComponent(id) : base, {
        method: id ? "PATCH" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(values),
      });
      if (version !== revision || outline !== view) return;
      const updated = detail.materials.find(item => item.id === material.id);
      if (!updated) return;
      updated.outline_points ||= [];
      const index = updated.outline_points.findIndex(item => item.id === point.id);
      if (index >= 0) updated.outline_points[index] = point;
      else updated.outline_points.push(point);
      if (resetForm) {
        if (outline.mode !== "map" || !studyMap(updated)) outline.selected = point.id;
        resetOutlineForm();
      }
    } catch (error) {
      if (version === revision && outline === view) notice = error.message;
    } finally {
      if (version === revision && outline === view) { view.saving = false; render(); schedulePoll(); }
    }
  }
  function sourceMatches(material) {
    const view = sourceView(material.id), query = searchText(view.query);
    const pages = query ? material.pages.filter(page => searchText(page.title + " " + page.text).includes(query)) : material.pages;
    view.index = Math.max(0, Math.min(view.index, pages.length - 1));
    return pages;
  }
  function sourceViewer(material) {
    const view = sourceView(material.id), quality = material.quality;
    return `<details class="pw-source-details" data-source-material="${escape(material.id)}" ${view.open ? "open" : ""}><summary>${copy("workspace.browsePages", {count: material.page_count})}</summary>
      ${quality ? `<p class="pw-source-quality">${copy("workspace.ocrDetails", {method: quality.ocr_used ? copy("workspace.ocrUsed") : copy("workspace.textLayer"), count: quality.unresolved_symbols || 0})}</p>` : ""}
      <label class="pw-source-search">${copy("workspace.searchMaterial")}<input class="form-input" type="search" maxlength="200" data-source-search="${escape(material.id)}" placeholder="${copy("workspace.searchExample")}" value="${escape(view.query)}"></label>
      <div id="pw-source-viewer-${escape(material.id)}">${sourceViewerBody(material)}</div></details>`;
  }
  function sourceViewerBody(material) {
    const view = sourceView(material.id), pages = sourceMatches(material);
    if (!pages.length) return `<p class="pw-muted" role="status">${copy("workspace.noMatches")}</p>`;
    return `<div class="pw-source-toolbar">${button("source-prev", copy("workspace.prevPage"), false, `data-id="${escape(material.id)}" ${view.index === 0 ? "disabled" : ""}`)}
      <label>${copy("workspace.jumpTo")}<select data-source-select="${escape(material.id)}" aria-label="${copy("workspace.jumpLabel")}">${pages.map((page, index) => `<option value="${index}" ${view.index === index ? "selected" : ""}>${pageLabel(page)} · ${escape(page.title.slice(0, 55))}</option>`).join("")}</select></label>
      ${button("source-next", copy("workspace.nextPage"), false, `data-id="${escape(material.id)}" ${view.index === pages.length - 1 ? "disabled" : ""}`)}<span role="status">${view.query ? copy("workspace.pageMatches", {count: pages.length, total: material.page_count}) : copy("workspace.pageTotal", {count: material.page_count})}</span></div>${sourceBlock(pages[view.index], material)}`;
  }
  function updateSourceViewer(id) {
    const material = detail?.materials.find(item => item.id === id), target = $("pw-source-viewer-" + id);
    if (material && target) { target.innerHTML = sourceViewerBody(material); window.StudyMath?.render(target); }
  }
  function previewControl(page, material, key = page.id) {
    if (!material.has_source || page.kind !== "page") return "";
    const visible = previewViews.has(key), pending = previewRequests.has(page.id), cached = previews.get(page.id);
    return `${button("preview-page", previewLabel(page.id, key), false, `data-id="${escape(material.id)}" data-page="${page.number}" data-source="${escape(page.id)}" data-preview-key="${escape(key)}" aria-expanded="${visible}" aria-controls="pw-preview-${escape(key)}" ${pending ? "disabled" : ""}`)}<div class="pw-original-preview" id="pw-preview-${escape(key)}" ${visible ? "" : "hidden"}>${cached ? previewImage(cached.url, page.number) : pending ? copy("workspace.loadingPdf") : escape(previewErrors.get(page.id) || "")}</div>`;
  }
  function previewLabel(source, key) {
    return previewRequests.has(source) ? copy("workspace.loadingPage") : previewErrors.has(source) ? copy("workspace.retryPage") : previewViews.has(key) ? copy("workspace.collapsePage") : copy("workspace.checkPage");
  }
  function sourceBlock(page, material) {
    const quality = page.quality;
    const qualityNote = quality?.structured ? (quality.unresolved_symbols ? copy("workspace.blocksUncertain") : copy("workspace.blocksReady")) : quality?.unresolved_symbols ? copy("workspace.symbolsUnclear") :
      quality?.recovered_symbols ? copy("workspace.recoveredSymbols", {count: quality.recovered_symbols}) :
      quality?.formula_layout ? copy("workspace.checkMath") : "";
    return `<article class="pw-source" id="pw-source-${escape(page.id)}"><div class="pw-source-heading"><span class="pw-source-label">${escape(material.filename)} · ${pageLabel(page)}</span></div><h4>${escape(page.title)}</h4>${qualityNote ? `<p class="pw-source-quality">${escape(qualityNote)}</p>` : ""}${previewControl(page, material)}${(page.figures || []).length ? `<details class="pw-source-figures"><summary>${copy("workspace.figuresFound", {count: (page.figures || []).length})}</summary>${page.figures.map(figure => figureMarkup(`${material.id}:${figure.id}`)).join("")}</details>` : ""}${page.blocks?.length ? structuredBlocks(page, material) : `<pre>${escape(page.text)}</pre>`}</article>`;
  }
  function structuredBlocks(page, material) {
    const names = { title: copy("workspace.blockTitle"), section_header: copy("workspace.blockSection"), text: copy("workspace.blockText"), list_item: copy("workspace.blockList"), formula: copy("workspace.blockFormula"), table: copy("workspace.blockTable"), picture: copy("workspace.blockFigure"), caption: copy("workspace.blockCaption"), footnote: copy("workspace.blockFootnote"), page_header: copy("workspace.blockHeader"), page_footer: copy("workspace.blockFooter") };
    const renderBlock = block => {
      const key = block.id, cached = previews.get(key), pending = previewRequests.has(key), visible = previewViews.has(key);
      const preview = material.filename.toLowerCase().endsWith(".pdf") && block.box ? `${button("preview-page", previewLabel(key, key), false,
        `data-id="${escape(material.id)}" data-page="${page.number}" data-source="${escape(key)}" data-block="${escape(key)}" data-preview-key="${escape(key)}" aria-expanded="${visible}" ${pending ? "disabled" : ""}`)}<div class="pw-original-preview" id="pw-preview-${escape(key)}" ${visible ? "" : "hidden"}>${cached ? previewImage(cached.url, page.number) : pending ? copy("workspace.loadingRegion") : escape(previewErrors.get(key) || "")}</div>` : "";
      return `<article class="pw-document-block" id="pw-block-${escape(key)}"><div><span class="pw-tag">${escape(names[block.kind] || block.kind)}</span><small>${block.needs_review ? copy("workspace.recognitionUncertain") : copy("workspace.parserTranscription")}</small></div>${block.kind === "formula" ? mathFormula(block.text) : block.kind === "picture" ? `<p class="pw-muted">${copy("workspace.originalFigure")}</p>` : `<p class="pw-block-text">${escape(block.text)}</p>`}${preview}</article>`;
    };
    const inline = page.blocks.filter(block => block.inline);
    return `<div class="pw-document-blocks">${page.blocks.filter(block => !block.inline).map(renderBlock).join("")}${inline.length ? `<details><summary>${copy("workspace.inlineCount", {count: inline.length})}</summary>${inline.map(renderBlock).join("")}</details>` : ""}</div>`;
  }
  function previewImage(url, number) {
    return `<span class="pw-source-label">${copy("workspace.pdfLabel", {number})}</span><img src="${escape(url)}" alt="${copy("workspace.pdfAltTemplate")}" loading="lazy">`;
  }
  function syncPreviews(source) {
    document.querySelectorAll('[data-pw="preview-page"]').forEach(node => {
      if (node.dataset.source !== source) return;
      const key = node.dataset.previewKey, target = $("pw-preview-" + key);
      if (!target) return;
      const visible = previewViews.has(key), cached = previews.get(source);
      node.disabled = previewRequests.has(source);
      node.textContent = previewLabel(source, key);
      node.setAttribute("aria-expanded", String(visible));
      target.hidden = !visible;
      target.innerHTML = cached ? previewImage(cached.url, Number(node.dataset.page)) : previewRequests.has(source) ? copy("workspace.loadingPdf") : escape(previewErrors.get(source) || "");
    });
  }
  async function previewPage(node) {
    const version = revision, source = node.dataset.source, key = node.dataset.previewKey;
    if (previewRequests.has(source)) return;
    if (previewViews.has(key) && !previewErrors.has(source)) {
      previewViews.delete(key); syncPreviews(source); return;
    }
    previewViews.add(key);
    if (previews.has(source)) { syncPreviews(source); return; }
    previewErrors.delete(source); previewRequests.add(source); syncPreviews(source);
    try {
      const path = node.dataset.block ? `blocks/${encodeURIComponent(node.dataset.block)}/preview` : `pages/${node.dataset.page}/preview`;
      const blob = await api(`/courses/${encodeURIComponent(detail.course.id)}/materials/${encodeURIComponent(node.dataset.id)}/${path}`, { binary: true });
      if (version !== revision) return;
      previews.set(source, { url: URL.createObjectURL(blob) });
    } catch (error) {
      if (version === revision) previewErrors.set(source, error.message + " " + copy("workspace.clickRetry"));
    } finally {
      if (version === revision) { previewRequests.delete(source); syncPreviews(source); }
    }
  }
  function noMaterials(additionalAction = "") {
    return `<div class="pw-mini-empty"><div class="pw-upload-icon">${icon("file")}</div><h3>${copy("workspace.emptyMaterials")}</h3><p>${copy("workspace.emptyMaterialsHelp")}</p>${button("upload", copy("workspace.addMaterials"), true)} ${additionalAction}</div>`;
  }
  function courseDeletionBlocked() {
    return busy || guideStarting || detail.guide?.status === "generating" ||
      detail.materials.some(item => item.status === "analyzing" || documentBusy(item));
  }
  function requestDeletion(id, wholeCourse = false) {
    if (readOnlyId || !detail || busy || guideStarting || detail.guide?.status === "generating") return;
    const selected = id ? detail.materials.filter(item => item.id === id) : detail.materials;
    if (wholeCourse ? courseDeletionBlocked() : !selected.length || selected.some(item => item.status === "analyzing")) return;
    const exercises = practiceExercises();
    const affectedExercises = wholeCourse ? exercises : exercises.filter(exercise =>
      (exercise.source_ids || [exercise.source_id]).some(source => selected.some(material => material.pages.some(page => page.id === source))));
    pendingDeletion = { id, wholeCourse, courseId: detail.course.id, course: detail.course,
      names: selected.map(item => item.filename), exerciseIds: affectedExercises.map(exercise => exercise.id) };
    render(); $("pw-cancel-deletion")?.focus();
  }
  function reviewCourseDeletion() {
    if (!pendingDeletion?.wholeCourse || pendingDeletion.expectedName !== undefined || courseDeletionBlocked()) return;
    pendingDeletion.expectedName = courseLabel(pendingDeletion.course).trim();
    pendingDeletion.typedName = "";
    render();
    $("pw-delete-name-input")?.focus();
  }
  function courseNameConfirmed(selection) {
    return selection.expectedName !== undefined && selection.typedName.trim() === selection.expectedName;
  }
  function cancelDeletion() {
    if (!pendingDeletion || busy) return;
    const { wholeCourse } = pendingDeletion;
    pendingDeletion = null;
    render();
    if (wholeCourse) $("pw-course-more")?.focus();
  }
  function deletionDialog() {
    if (!pendingDeletion) return "";
    const { wholeCourse, id, course, names, expectedName, typedName } = pendingDeletion;
    const finalStep = wholeCourse && expectedName !== undefined;
    const action = copy(wholeCourse ? "workspace.deleteWholeCourse" : id ? "workspace.deleteMaterial" : "workspace.clearMaterials");
    const title = finalStep ? copy("workspace.confirmWholeCourseDeletion") : action;
    const files = wholeCourse ? "" : `<p>${copy("workspace.deleteCount", {count: names.length})}</p><ul>${names.map(name => `<li>${escape(name)}</li>`).join("")}</ul>`;
    const effects = copy(wholeCourse ? "workspace.deleteWholeCourseEffects" : "workspace.deleteEffects");
    const input = finalStep ? `<label for="pw-delete-name-input">${copy("workspace.typeCourseNameToDelete")}</label>
      <input id="pw-delete-name-input" class="form-input" type="text" autocomplete="off" autocapitalize="off"
        spellcheck="false" aria-describedby="pw-delete-course-name" value="${escape(typedName)}" ${busy ? "disabled" : ""}>` : "";
    let confirmLabel = `${copy("workspace.confirm")}${action}`;
    if (wholeCourse) confirmLabel = copy(finalStep ? "workspace.permanentlyDeleteCourse" : "workspace.reviewCourseDeletion");
    if (busy) confirmLabel = copy("workspace.deleting");
    const confirmDisabled = busy || (wholeCourse && (courseDeletionBlocked() || (finalStep && !courseNameConfirmed(pendingDeletion))));
    const confirmAction = wholeCourse && !finalStep ? "review-deletion" : "confirm-deletion";
    return `<div class="modal-overlay pw-modal pw-delete-modal active">
      <div class="modal-card" role="dialog" aria-modal="true" aria-labelledby="pw-delete-title" aria-describedby="pw-delete-course-name pw-delete-effects">
        <div class="modal-header"><h2 id="pw-delete-title">${title}</h2></div>
        <div class="modal-body">
          <p id="pw-delete-course-name">${copy("workspace.deleteCourse", {name: escape(expectedName ?? courseLabel(course))})}</p>
          ${files}<p id="pw-delete-effects" class="pw-warning">${effects}</p>${input}
        </div>
        <div class="modal-footer">
          ${button("cancel-deletion", copy("workspace.cancel"), false, `id="pw-cancel-deletion" ${busy ? "disabled" : ""}`)}
          ${button(confirmAction, confirmLabel, true, `id="pw-confirm-deletion" ${confirmDisabled ? "disabled" : ""}`)}
        </div>
      </div>
    </div>`;
  }
  async function confirmDeletion() {
    if (!pendingDeletion || !detail || busy || readOnlyId || pendingDeletion.courseId !== detail.course.id) return;
    const selection = pendingDeletion;
    if (selection.wholeCourse && (courseDeletionBlocked() || !courseNameConfirmed(selection))) return;
    abortRequests(); const version = ++revision;
    busy = true; notice = ""; render();
    try {
      const path = `/courses/${encodeURIComponent(selection.courseId)}`;
      const suffix = selection.wholeCourse ? "" : `/materials${selection.id ? "/" + encodeURIComponent(selection.id) : ""}`;
      const data = await api(path + suffix, { method: "DELETE" });
      if (version !== revision) return;
      pendingDeletion = null; questionResult = null; sourceViews.clear();
      selection.exerciseIds.forEach(id => drafts.delete(id));
      if (selection.wholeCourse) {
        detail = null;
        drafts.delete(selection.courseId + ":question");
        courses = courses.filter(course => course.id !== selection.courseId);
        notice = localizedNotice("workspace.deletedWholeCourse", {name: courseLabel(selection.course)});
        return;
      }
      detail = data;
      const current = courses.find(item => item.id === selection.courseId);
      if (current) Object.assign(current, { material_count: data.materials.length,
        page_count: data.materials.reduce((sum, item) => sum + item.readable_pages, 0),
        exercise_count: practiceExercises().length, attempt_count: data.attempts.length });
      notice = selection.id ? localizedNotice("workspace.deletedMaterial", {name: selection.names[0]}) : localizedNotice("workspace.cleared");
    } catch (error) {
      if (version === revision) {
        pendingDeletion = null;
        notice = selection.wholeCourse && error.status === 409 ? localizedNotice("workspace.courseDeletionBlocked") : error.message;
      }
    }
    finally { if (version === revision) { busy = false; render(); schedulePoll(); } }
  }
  function guideBilingual(zh, en, corePending = false) {
    if (corePending) return `<div class="pw-bilingual pw-guide-bilingual pw-core-preview"><section><span class="pw-language">中文核心精讲 · 待复核</span>${zh}</section>${guideLanguage !== "zh" ? '<p class="pw-muted" role="status">英文对照尚未生成，先展示已有中文讲解。</p>' : ''}</div>`;
    return `<div class="pw-bilingual pw-guide-bilingual">${guideLanguage !== "en" ? `<section><span class="pw-language">中文精讲</span>${zh}</section>` : ""}${guideLanguage !== "zh" ? `<section lang="en"><span class="pw-language">ENGLISH GUIDE</span>${en}</section>` : ""}</div>`;
  }
  function guideSections(guide) {
    const sections = guide.sections || [], ids = new Set(sections.map(section => section.id));
    const drafts = (guide.draft_sections || []).filter(section => !ids.has(section.id));
    drafts.forEach(section => ids.add(section.id));
    return [...sections, ...drafts, ...(guide.core_previews || []).filter(section => !ids.has(section.id))]
      .sort((left, right) => Number(left.id.split("_").pop()) - Number(right.id.split("_").pop()));
  }
  function layoutPendingIds(section) {
    return [...new Set(section.layout_review_source_ids || [])];
  }
  function guidePerformance(guide) {
    const metrics = guide.performance;
    if (!metrics?.measured_requests) return "";
    const elapsed = value => value == null ? guide.status === "ready" ? "本轮未新增或未记录" : "等待本轮完成" : `${Number(value).toFixed(1)} 秒`;
    const core = metrics.first_core_seconds == null ? "" : `首份核心讲解：${elapsed(metrics.first_core_seconds)} · `;
    return `<section class="pw-guide-progress" aria-label="生成速度实测"><strong>本轮速度实测</strong><p>${core}首份完整草稿：${elapsed(metrics.first_draft_seconds)} · 首批新复核：${elapsed(metrics.first_review_seconds)} · 首个模块完成复核：${elapsed(metrics.first_module_seconds)} · 已返回 ${Number(metrics.measured_requests)} 次请求 · 峰值 ${Number(metrics.peak_concurrency)} 批并行</p>${guide.status === "ready" ? `<p>实际总用时 ${elapsed(metrics.elapsed_seconds)}；将本轮同一组请求按实测耗时串行相加约 ${elapsed(metrics.serial_equivalent_seconds)}，并行重叠系数 ${Number(metrics.overlap_factor || 0).toFixed(2)}×。</p><p class="pw-muted">串行值是同一组请求的耗时重放估算，未重复调用模型；不代表与旧版本或其他 Agent 的直接对照。</p>` : '<p class="pw-muted">完成后显示总耗时与同组请求的串行耗时对比；进行中的请求暂未计入。</p>'}</section>`;
  }
  function curriculumPanel(guide) {
    const modules = guide.curriculum?.modules || [];
    if (!modules.length) return "";
    const sections = guideSections(guide), names = new Map(modules.map(module => [module.id, module]));
    const label = module => guideLanguage === "en" ? module.title_en : module.title_zh;
    return `<details class="pw-curriculum" data-language="${guideLanguage}" aria-label="课程知识路线"><summary>课程知识路线 · ${modules.length} 个模块</summary><header><p class="pw-kicker">YOUR LEARNING ROUTE</p><h3>先看知识主线，再读模块精讲</h3><p>按概念关系整理为 ${modules.length} 个模块。路线用于组织学习，知识内容请结合各段原文引用核对。</p></header><ol>${modules.map((module, index) => {
      const target = sections.find(section => section.module_id === module.id);
      const body = language => `<p class="pw-curriculum-goal">${escape(module["objective_" + language])}</p>${module["bridge_" + language] ? `<p>${escape(module["bridge_" + language])}</p>` : ""}<div class="pw-terms">${(module.concepts || []).map(concept => `<span>${escape(concept["title_" + language])}</span>`).join("")}</div>`;
      return `<li><div class="pw-curriculum-heading"><span>${String(index + 1).padStart(2, "0")}</span><h4>${escape(label(module))}</h4>${target ? button("guide-section", "阅读精讲 →", false, `data-id="${escape(target.id)}"`) : `<small>${escape(guideModuleState(module).label)}</small>`}</div>${guideBilingual(body("zh"), body("en"))}${module.prerequisites?.length ? `<p class="pw-muted">${guideLanguage === "en" ? "Builds on" : "前置模块"}：${module.prerequisites.map(id => escape(names.has(id) ? label(names.get(id)) : id)).join("、")}</p>` : ""}</li>`;
    }).join("")}</ol></details>`;
  }
  function curriculumModuleIntro(section, previousModuleId) {
    if (!section.module_id || section.module_id === previousModuleId) return "";
    const module = detail.guide?.curriculum?.modules?.find(item => item.id === section.module_id);
    if (!module) return "";
    const body = language => `<h3>${escape(module["title_" + language])}</h3><p>${escape(module["objective_" + language])}</p>${module["bridge_" + language] ? `<p class="pw-muted">${escape(module["bridge_" + language])}</p>` : ""}`;
    return `<section class="pw-curriculum-module">${guideBilingual(body("zh"), body("en"))}</section>`;
  }
  function guideModuleState(module) {
    const guide = detail.guide || {};
    const progress = (guide.module_progress || []).find(item => item.id === module.id);
    const sections = guideSections(guide).filter(section => section.module_id === module.id);
    const count = sections.reduce((sum, section) => sum + section.points.length, 0);
    const running = guideStarting || guide.status === "generating";
    const indices = module.batch_indexes || [];
    const completed = new Set(guide.completed_batch_indexes || []);
    const complete = indices.length && indices.every(index => completed.has(index));
    const hasDraft = sections.some(section => section.review_pending);
    const state = progress?.state || (complete || guide.status === "ready" && sections.length ? count ? "ready" : "non_content"
      : hasDraft ? "draft" : sections.length ? "partial" : running ? "pending" : "paused");
    const labels = {
      ready: `${count} 个知识点`, non_content: "已检查 · 仅导入或参考资料", examples: "已整理 · 例题与来源说明",
      core_ready: "核心可读 · 其余待补充与复核", enriching: "核心可读 · 正在补充英文、图解与例题",
      needs_review: "来源待核验", failed: "本批校验失败 · 可重试", reviewing: "正在复核", generating: "正在生成",
      draft: readOnlyId ? "部分精讲已公开 · 其余待复核" : "草稿待复核", partial: running ? "部分完成 · 其余排队中" : "部分完成 · 生成已暂停",
      pending: "等待生成", paused: "未生成 · 本轮已暂停"
    };
    return {state, label: state === "ready" ? labels.ready : `${count ? count + " 个知识点 · " : ""}${labels[state] || labels.paused}`};
  }
  function guideCoverageNotice(guide) {
    if (!guide.status) return "";
    const running = guideStarting || guide.status === "generating";
    const modules = guide.curriculum?.modules || [];
    const complete = modules.filter(module => ["ready", "non_content", "examples", "needs_review"].includes(guideModuleState(module).state)).length;
    const paused = !running && guide.status !== "ready";
    const currentPages = (detail.materials || []).reduce((sum, material) => sum + (material.page_count || material.pages?.length || 0), 0) || guide.available_pages || 0;
    const summary = `${guide.completed_batches || 0} / ${guide.total_batches || 0} 批已复核${modules.length ? ` · ${complete} / ${modules.length} 个模块已处理` : ""}`;
    return `<div class="pw-guide-alert" role="status"><strong>${paused ? "生成已暂停，尚未完成全部精讲" : running ? "正在生成，已完成内容可先阅读" : "本轮资料已整理完成"}</strong><span>${summary}</span>${paused ? `<p>${readOnlyId ? "档案主人尚未完成生成；当前仅展示已公开的成果，未完成模块需要由本人继续生成。" : escape(guide.message || "已完成内容与草稿均已保留，请继续生成未完成部分。")}</p>` : ""}${guide.stale ? `<p>资料范围已变化：当前笔记记录 ${guide.total_pages || 0} 页，本课程现有 ${currentPages} 页资料${readOnlyId ? "，需要由档案主人更新笔记。" : "；更新时保留未变化资料的已完成精讲与草稿。"}</p>` : ""}${paused && !readOnlyId ? button("generate-guide", guide.stale ? "更新资料并继续生成" : "继续生成未完成精讲", true, running || busy || !guide.available_pages ? "disabled" : "") : ""}</div>`;
  }
  function guidePage() {
    const localHost = ["localhost", "127.0.0.1", "[::1]"].includes(window.location?.hostname);
    const pptxLink = localHost && !readOnlyId
      ? `<a class="pw-btn" href="http://127.0.0.1:8010/" target="_blank" rel="noopener noreferrer" title="${escape(copy("workspace.pptxExtractHelp"))}">${copy("workspace.pptxExtract")} ↗</a>`
      : "";
    if (!detail.materials.length) return noMaterials(pptxLink);
    const guide = detail.guide || {}, sections = guideSections(guide);
    const running = guideStarting || guide.status === "generating";
    const model = modelConfig().model_config_override;
    const count = sections.reduce((sum, section) => sum + section.points.length, 0);
    const completed = guide.completed_batches || 0, total = guide.total_batches || guide.available_batches || 0;
    const draftCount = (guide.draft_sections || []).length, coreCount = (guide.core_previews || []).length;
    const layoutPages = new Set(sections.flatMap(layoutPendingIds)).size;
    const progress = guide.status === "ready" ? 100 : total ? Math.round((completed * 2 + draftCount) / (total * 2) * 90) : 0;
    const concurrency = running ? guide.concurrency || 1 : guide.available_concurrency || 4;
    const seconds = guideStarting ? 0 : running && guide.created_at ? Math.max(0, Math.floor((Date.now() - Date.parse(guide.created_at)) / 1000)) : guide.run_elapsed_seconds;
    const duration = Number.isFinite(seconds) ? ` · 本轮用时 ${Math.floor(seconds / 60)} 分 ${Math.round(seconds % 60)} 秒` : "";
    const processed = guide.processed_pages || 0;
    const label = running ? "正在生成…" : guide.stale ? "更新新增资料笔记" : guide.status === "ready" ? "重新生成知识点大全" : sections.length || guide.status ? "继续生成知识点大全" : "生成知识点大全";
    const upgrade = guide.curriculum_upgrade_available;
    const action = upgrade ? "generate-guide-fresh" : "generate-guide";
    const actionLabel = upgrade ? "按知识模块重新生成" : label;
    const records = readOnlyId ? "" : `      ${guide.status ? `<details class="pw-source-details" ${running ? "open" : ""}><summary>生成进度与记录 · ${completed} / ${total} 批</summary><section class="pw-guide-progress" role="status"><div><strong>${running ? guide.phase === "planning" ? "正在规划课程知识主线" : guide.phase === "summarizing" ? "正在汇总课程总览" : guide.phase === "reviewing" ? "正在复核本批公式与解答" : guide.phase === "processing" ? "正在并行整理与复核" : "正在逐批整理教学内容" : guide.status === "ready" ? "本次资料整理完成" : "生成暂停，已完成内容已保留"}</strong><span>${completed} / ${total} 批已复核 · ${draftCount} 批完整草稿待复核 · ${coreCount} 批核心可读 · ${processed} 页已处理 · ${count} 个知识点${duration}</span></div><progress max="100" value="${progress}" aria-label="知识点生成进度">${progress}%</progress><p>${escape(guide.message)}</p>${(guide.active_batches || []).length ? `<p class="pw-muted">${guide.active_batches.map(batch => `第 ${Number(batch.index)} 批：${batch.phase === "reviewing" ? "复核公式与解答" : batch.phase === "core" ? "生成中文核心讲解" : batch.phase === "enriching" ? "补充英文、图解与例题" : "整理概念与例题"}`).join(" · ")}</p>` : ""}${guide.model_name ? `<small>已生成内容所用模型：${escape(guide.model_name)}</small>` : ""}</section>` : ""}
      ${guidePerformance(guide)}${guide.status ? "</details>" : ""}
`;
    return `<section class="pw-guide-heading" aria-label="知识笔记"><div><h2>知识笔记</h2><p class="pw-guide-stats">${count} 个知识点 <span>·</span> ${guide.curriculum?.modules?.length || sections.length} 个模块 <span>·</span> ${guide.available_pages || 0} 页资料</p></div><div class="pw-guide-heading-actions">${button("tab", "前往例题练习 →", false, 'data-id="practice"')}${pptxLink}${button(action, running ? "正在生成…" : actionLabel, true, running || busy || !guide.available_pages ? "disabled" : "")}</div></section>
      <details class="pw-guide-management"><summary>设置与记录</summary><div class="pw-guide-management-body"><h3>生成设置与资料范围</h3><p class="pw-muted">${model ? `本次使用：${escape(model.model)}` : "请先配置并保存自己的模型 API"} · 最多 ${concurrency} 批并行 · 预计 ${guide.available_batches || 0} 批整理和复核。</p><p class="pw-muted">调用 API 设置中的模型，由本地后端转发。生成结果保存在当前课程；API Key 不写入课程数据库。</p><p class="pw-muted">PDF 原页辅助识别：${model?.use_page_images ? "已开启，相关原页图片将随请求发往当前模型。" : "未开启；若资料含分式、上下标等布局，请配置支持图片的模型后在 API 设置中开启。"}</p>${modelConnectionInfo()}${button("settings", "配置我的 API Key")}
      ${upgrade ? '<p class="pw-muted">按知识模块重新生成将调用你的 API，重新规划知识主线并生成模块精讲。</p>' : ""}
      ${guide.reading_edited_at ? '<p class="pw-reading-edited-note">已按原讲解整理为清晰版 · 原生成讲解可展开对照 · 公式核验限制仍适用</p>' : ""}
      ${sections.length && !guide.teaching_schema_version ? '<p class="pw-muted pw-teaching-upgrade">现有讲解已按模块知识卡呈现。重新生成后，AI 会围绕公式补充符号含义、用途与概念联系，并安排在对应讲解段落中。</p>' : ""}
      ${guide.upgrade_available ? `<p class="pw-muted">继续生成会保留已完成内容和有效草稿，使用更新后的调度；共 ${guide.available_batches} 批，草稿通过校验后逐步增加至最多四批并行。</p>` : ""}
      ${sections.length ? curriculumPanel(guide) : ""}
      ${!running ? records : ""}</div></details>
      ${guideCoverageNotice(guide)}
      ${layoutPages ? `<div class="pw-guide-alert" role="status"><span>${layoutPages} 页公式布局待核验，请对照原页。</span></div>` : ""}
      ${running && !readOnlyId ? records : ""}
      ${readOnlyId && sections.length ? curriculumPanel(guide) : ""}
      ${!sections.length ? curriculumPanel(guide) : ""}
      ${!sections.length ? `<div class="pw-mini-empty"><div class="pw-upload-icon">${icon("book")}</div><h3>${readOnlyId ? "档案主人尚未生成可浏览的知识笔记" : running ? "正在阅读你的资料，首批知识点完成后自动显示" : "资料已就绪，开始生成你的知识点大全"}</h3><p>每个知识点提供核心结论、分条解释、易混提醒和课件页码，可随时切换中英文。长课件会分批处理，刷新页面后可继续查看进度。</p></div>` : `<div class="pw-guide-tools"><label for="pw-guide-search">查找知识点<input id="pw-guide-search" type="search" class="form-input" maxlength="200" placeholder="搜索概念、中英术语或讲解内容" value="${escape(guideQuery)}"></label><div class="pw-guide-languages" role="group" aria-label="精讲显示语言">${[["zh", "中文"], ["both", "中英对照"], ["en", "English"]].map(([id, text]) => button("guide-language", text, guideLanguage === id, `data-id="${id}" aria-pressed="${guideLanguage === id}"`)).join("")}</div></div><div id="pw-guide-content" class="pw-guide-content" data-language="${guideLanguage}">${guideContent()}</div>`}
      ${(guide.skipped_sources || []).length ? `<details class="pw-source-details"><summary>有 ${guide.skipped_sources.length} 页未纳入总结，查看原因与原文</summary>${guide.skipped_sources.map(source => `<p class="pw-muted">${escape(source.filename)} · 第 ${source.number} 页 / 段落组：${escape(source.reason)} ${button("source", "核对原文 ↗", false, `data-id="${escape(source.id)}"`)}</p>`).join("")}</details>` : ""}`;
  }
  const mathFormula = (latex, display = true) => window.StudyMath?.formula(latex, display) || `<code class="pw-math-fallback">${escape(latex)}</code>`;
  const formulaKey = latex => String(latex || "").replace(/\s+/g, "").replace(/\\displaystyle/g, "");
  function sourceFormulas(section) {
    // Read current parser evidence without changing paid notes or treating an old
    // needs_review placeholder as an equation. Exercise formulas stay in practice.
    const ids = new Set([...(section.source_ids || []), ...(section.coverage || []).map(item => item.source_id),
      ...(section.points || []).flatMap(point => point.source_ids || [])]);
    const excluded = new Set((section.coverage || []).filter(item => ["exercise", "non_content"].includes(item.disposition)).map(item => item.source_id));
    const used = new Set((section.formulas || []).filter(item => item.evidence !== "needs_review").map(item => formulaKey(item.latex)));
    const result = [];
    for (const material of detail.materials) {
      if (documentBusy(material)) continue;
      const exercises = new Set((material.exercises || []).map(item => item.source_id));
      for (const page of material.pages) {
        if (!ids.has(page.id) || excluded.has(page.id) || exercises.has(page.id) || !page.quality?.structured) continue;
        for (const block of page.blocks || []) {
          if (block.kind !== "formula" || block.needs_review || !block.text.trim() || block.text.includes("�")) continue;
          if (block.inline && !/=|\\(?:sim|approx|equiv|propto)\b/.test(block.text)) continue;
          // Standalone labels and incomplete continuations remain in the source
          // viewer; a teaching formula card needs both sides of a relation.
          const relation = /[=<>]|\\(?:sim|approx|equiv|propto|leq?|geq?|neq?|in)\b/.exec(block.text);
          if (!relation || !block.text.slice(0, relation.index).trim() ||
              !block.text.slice(relation.index + relation[0].length).trim()) continue;
          const key = formulaKey(block.text);
          if (used.has(key)) continue;
          used.add(key); result.push({ page, block });
        }
      }
    }
    return result;
  }
  function formulaCards(section) {
    const formulas = section.formulas || [];
    if (!formulas.length) return "";
    if (section.currentFormulas?.length && formulas.every(item => item.evidence === "needs_review" && !item.latex?.trim())) {
      return `<details class="pw-source-details"><summary>旧版讲解的公式核验记录 / Earlier formula review</summary>${formulaCards({formulas})}</details>`;
    }
    return `<section class="pw-formula-section"><div class="pw-section-heading"><h3>公式与符号 / Formulas & symbols</h3></div>${formulas.map(item => `<article class="pw-formula-card"><div class="pw-material-top"><h4>${escape(guideLanguage === "en" ? item.name_en || item.name_zh : item.name_zh)}</h4><span class="pw-tag">${item.evidence === "needs_review" ? "原式待核对" : item.evidence === "page_image" ? "依据 PDF 原页" : item.evidence === "structured" ? "结构化公式转写 · 可对照原页" : "依据原文文字"}</span></div>${item.evidence === "needs_review" ? '<p class="pw-warning">原式尚不能可靠辨认，请核对原页；此处不补写不确定的公式。</p>' : mathFormula(item.latex)}${guideBilingual(`<p>${escape(item.meaning_zh)}</p><h4>适用条件</h4><p>${escape(item.conditions_zh)}</p>`, `<p>${escape(item.meaning_en)}</p><h4>Conditions</h4><p>${escape(item.conditions_en)}</p>`, !item.name_en)}${item.symbols?.length ? `<div class="pw-symbol-table"><table><caption>符号释义 / Symbol glossary</caption><thead><tr><th scope="col">符号</th><th scope="col">含义 / Meaning</th></tr></thead><tbody>${item.symbols.map(symbol => `<tr><td>${mathFormula(symbol.latex, false)}</td><td>${guideLanguage !== "en" ? `<p>${escape(symbol.meaning_zh)}</p>` : ""}${guideLanguage !== "zh" ? `<p lang="en">${escape(symbol.meaning_en)}</p>` : ""}</td></tr>`).join("")}</tbody></table></div>` : ""}<div class="pw-guide-citations">${(item.source_block_ids?.length ? item.source_block_ids : item.source_ids).map(sourceButton).join("")}</div></article>`).join("")}</section>`;
  }
  function exampleCards(section) {
    const examples = section.worked_examples || [];
    if (!examples.length) return "";
    return `<section class="pw-worked-examples"><div class="pw-section-heading"><h3>AI 整理的参考讲解</h3><span class="pw-tag">AI 编写解答，结合原题核对</span></div>${examples.map((example, index) => example.status === "needs_review" ? `<p class="pw-warning">本题原文条件或公式布局待核验，暂不提供确定解答。${example.source_ids.map(sourceButton).join(" ")}</p>` : `<article class="pw-worked-example"><p class="pw-kicker">WORKED EXAMPLE ${String(index + 1).padStart(2, "0")}${example.status === "needs_review" ? " · 信息待核对" : ""}</p>${guideBilingual(`<h4>题目与已知条件</h4><p>${escape(example.problem_zh)}</p>`, `<h4>Problem & given conditions</h4><p>${escape(example.problem_en)}</p>`)}<details class="pw-worked-solution"><summary>完整解答与结果检查 / Solution & checks</summary><ol class="pw-solution-steps">${example.steps.map(step => `<li>${guideBilingual(`<h4>${escape(step.title_zh)}</h4><p>${escape(step.explanation_zh)}</p>`, `<h4>${escape(step.title_en)}</h4><p>${escape(step.explanation_en)}</p>`)}${step.equation_latex && example.status !== "needs_review" ? mathFormula(step.equation_latex) : ""}</li>`).join("")}</ol>${guideBilingual(`<h4>${example.status === "needs_review" ? "尚不能确定答案" : "最终结果"}</h4><p>${escape(example.answer_zh)}</p><h4>代回、条件或单位检查</h4><p>${escape(example.check_zh)}</p>`, `<h4>${example.status === "needs_review" ? "Answer requires review" : "Result"}</h4><p>${escape(example.answer_en)}</p><h4>Substitution, conditions or units</h4><p>${escape(example.check_en)}</p>`)}</details><div class="pw-guide-citations">${example.source_ids.map(sourceButton).join("")}</div></article>`).join("")}</section>`;
  }
  function reviewCard(section) {
    const review = section.review;
    if (!review) return section.review_pending ? '<p class="pw-draft-notice">待完成模型复核，当前内容为教学草稿。</p>' : "";
    const names = { source_alignment: "来源对应", symbols: "公式与符号", solution_steps: "解答步骤", learning_path: "学习路径" };
    return `<details class="pw-model-review"><summary>${section.reading_edited_at ? "整理前的模型复核记录" : "查看模型复核摘要"} · ${review.checks.filter(check => ["source_alignment", "symbols"].includes(check.aspect) && check.result === "needs_review").length} 项待核对</summary>${section.reading_edited_at ? '<p class="pw-muted">以下记录对应整理前内容；清晰化后的文字尚未重新进行模型复核，公式与例题的核验状态不变。</p>' : ""}${guideBilingual(`<p>${escape(review.summary_zh)}</p>`, `<p>${escape(review.summary_en)}</p>`)}<div class="pw-review-checks">${review.checks.filter(check => ["source_alignment", "symbols"].includes(check.aspect)).map(check => `<article class="${check.result === "needs_review" ? "pw-warning" : "pw-muted"}"><strong>${escape(names[check.aspect] || check.aspect)} · ${check.result === "needs_review" ? "待核对" : check.result === "not_applicable" ? "不适用" : "模型检查未发现问题"}</strong>${guideBilingual(`<p>${escape(check.note_zh)}</p>`, `<p>${escape(check.note_en)}</p>`)}</article>`).join("")}</div><p class="pw-muted">这是模型对照资料的复核结果，不是权威验算、内部思维记录或模型训练过程。</p></details>`;
  }
  // Break legacy prose only at sentence boundaries, keeping all text and math intact.
  function guideSentences(text) {
    const tokens = String(text || "").match(/\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]|\$\$[\s\S]*?\$\$|\$(?:\\.|[^$])+\$|[^]/g) || [];
    const parts = []; let current = "";
    tokens.forEach((token, index) => {
      current += token;
      if (token.length === 1 && (/[。！？\n]/.test(token) || /[.!?]/.test(token) && /\s/.test(tokens[index + 1] || "") && /^[A-Z]/.test(tokens[index + 2] || ""))) {
        if (current.trim()) parts.push(current.trim()); current = "";
      }
    });
    if (current.trim()) parts.push(current.trim());
    return parts;
  }
  function guideSourceButton(id) {
    const match = page => page.id === id || page.blocks?.some(block => block.id === id);
    const material = detail.materials.find(item => item.pages.some(match));
    const page = material?.pages.find(match);
    return page ? button("source", `${pageLabel(page)}${page.id === id ? '' : ' · 原文区域'} ↗`, false, `data-id="${escape(id)}" title="${escape(material.filename)} · ${pageLabel(page)}" aria-label="查看 ${escape(material.filename)} · ${pageLabel(page)} 原文"`) : sourceButton(id);
  }
  function teachingPlan(section) {
    const points = section.points || [], plan = points.map(() => new Map()), used = new Set();
    const formulas = section.formulas || [];
    const add = (pointIndex, blockIndex, item) => {
      if (!plan[pointIndex].has(blockIndex)) plan[pointIndex].set(blockIndex, []);
      plan[pointIndex].get(blockIndex).push(item); used.add(formulaKey(item.latex));
    };
    const accepted = item => item && item.evidence !== 'needs_review' && item.latex?.trim();
    // New notes specify the paragraph that teaches each equation. Never bypass
    // the evidence gate, even when a paragraph still references a gated formula.
    points.forEach((point, pointIndex) => (point.reading_blocks || []).forEach((block, blockIndex) => {
      for (const index of [...new Set(block.formula_indices || [])]) {
        const formula = formulas[index];
        if (Number.isInteger(index) && accepted(formula) && (formula.source_ids || []).every(id => point.source_ids.includes(id))) add(pointIndex, blockIndex, formula);
      }
    }));
    // Legacy notes have page citations but no paragraph links. Place each
    // expression once, with the narrowest supporting concept in this module.
    const candidates = [...formulas.filter(accepted), ...(section.currentFormulas || []).map(({page, block}) => ({
      latex: block.text, source_ids: [page.id], source_block_ids: [block.id],
      sourceFormulaId: block.id, evidence: 'structured', sourceOnly: true
    }))];
    const words = text => new Set(String(text || '').toLowerCase().match(/[a-z]{3,}|[\u4e00-\u9fff]{2}/g) || []);
    for (const item of candidates) {
      if (used.has(formulaKey(item.latex))) continue;
      const hints = words(`${item.name_zh || ''} ${item.name_en || ''} ${item.meaning_zh || ''} ${item.meaning_en || ''}`);
      const ranked = points.map((point, index) => {
        const pages = item.source_ids.filter(id => (point.source_ids || []).includes(id)).length;
        const blocks = (item.source_block_ids || []).filter(id => (point.source_block_ids || []).includes(id)).length;
        const title = words(`${point.title_zh} ${point.title_en}`);
        const overlap = [...hints].filter(word => title.has(word)).length;
        return {index, score: pages ? blocks * 100 + pages * 10 + overlap * 3 + 1 / point.source_ids.length : 0};
      }).filter(match => match.score).sort((a,b) => b.score - a.score || a.index - b.index);
      if (!ranked.length) continue;
      const pointIndex = ranked[0].index, blocks = points[pointIndex].reading_blocks || [];
      const preferred = /[<>]|\\(?:leq?|geq?)\b/.test(item.latex) && !/=/.test(item.latex) ? 'conditions' : 'definition';
      let blockIndex = blocks.findIndex(block => block.kind === preferred);
      if (blockIndex < 0) blockIndex = 0;
      add(pointIndex, blockIndex, item);
    }
    return plan;
  }
  function teachingFormula(item, language) {
    const meaning = item['meaning_' + language], conditions = item['conditions_' + language];
    return `<div class="pw-teaching-equation${item.sourceOnly ? " pw-slide-equation" : ""}" ${item.sourceFormulaId ? `data-source-formula="${escape(item.sourceFormulaId)}"` : ''}>${mathFormula(item.latex)}${meaning ? `<p class="pw-equation-reading">${escape(meaning)}</p>` : ''}${item.symbols?.length ? `<dl class="pw-equation-symbols" aria-label="${language === 'zh' ? '符号释义' : 'Symbol meanings'}">${item.symbols.map(symbol => `<div><dt>${mathFormula(symbol.latex, false)}</dt><dd>${escape(symbol['meaning_' + language])}</dd></div>`).join('')}</dl>` : ''}${conditions ? `<p class="pw-equation-conditions"><strong>${language === 'zh' ? '适用条件：' : 'Conditions: '}</strong>${escape(conditions)}</p>` : ''}<div class="pw-equation-source"><span>${item.sourceOnly ? language === 'zh' ? '课件表达 · 对照原文' : 'Slide expression · check source' : language === 'zh' ? '公式依据' : 'Formula source'}</span>${(item.source_block_ids?.length ? item.source_block_ids : item.source_ids || []).map(guideSourceButton).join('')}</div></div>`;
  }
  function moduleIntro(section) {
    if (section.teaching_schema_version) return guideBilingual(`<p class="pw-module-intro">${escape(section.summary_zh)}</p>`, `<p class="pw-module-intro">${escape(section.summary_en)}</p>`, section.content_stage === "core");
    // Earlier summaries describe OCR limitations rather than a learning path.
    // Keep those records in source review, and introduce the module's concepts.
    return `<div class="pw-module-route"><span>${guideLanguage === 'en' ? 'LEARNING PATH' : '本卡学习主线'}</span><ol>${section.points.map(point => `<li>${escape(guideLanguage === 'en' ? point.title_en : point.title_zh)}</li>`).join('')}</ol></div>`;
  }
  function pointExplanation(point, language, equations = new Map()) {
    const names = language === "zh" ? {definition: "是什么", intuition: "怎么理解", application: "什么时候用", conditions: "适用条件", connection: "与其他概念的联系"}
      : {definition: "Definition", intuition: "Intuition", application: "When to use it", conditions: "Conditions", connection: "Connections"};
    const blocks = point.reading_blocks || [];
    if (blocks.length) return `<div class="pw-teaching-blocks">${blocks.map((block, index) => `<section class="pw-teaching-block" data-reading-kind="${escape(block.kind)}"><h4>${escape(names[block.kind] || block.kind)}</h4><p>${escape(block["text_" + language])}</p>${(equations.get(index) || []).map(item => teachingFormula(item, language)).join('')}</section>`).join("")}</div>`;
    return `<div class="pw-point-prose">${guideSentences(point["explanation_" + language]).map((sentence, index) => `<p>${escape(sentence)}</p>${index === 0 ? (equations.get(0) || []).map(item => teachingFormula(item, language)).join('') : ''}`).join("")}</div>`;
  }
  function figureEntry(key) {
    for (const material of detail?.materials || []) {
      for (const page of material.pages) {
        const figure = (page.figures || []).find(item => `${material.id}:${item.id}` === key);
        if (figure) return { material, page, figure };
      }
    }
  }
  function figureBody(key) {
    const entry = figureEntry(key);
    if (!entry) return '<p class="pw-muted">原图当前不可用，请核对资料。</p>';
    const url = figureUrls.get(key), loading = figureRequests.has(key), error = figureErrors.get(key);
    return `${url ? `<img src="${escape(url)}" alt="${escape(entry.material.filename)} · ${pageLabel(entry.page)} · 提取的原图区域，需结合原页阅读" loading="lazy">` : `<p class="pw-muted">${escape(error || (loading ? '原图载入中…' : '原图将在阅读到这里时自动载入。'))}</p>${button('load-figure', loading ? '正在载入…' : error ? '重试加载原图' : '加载课件原图', false, `data-id="${escape(key)}" ${loading ? 'disabled' : ''}`)}`}<div class="pw-visual-source">${guideSourceButton(entry.page.id)}</div>`;
  }
  function figureMarkup(key) {
    return `<div class="pw-source-artwork" data-note-figure="${escape(key)}">${figureBody(key)}</div>`;
  }
  function syncNoteFigure(key) {
    document.querySelectorAll('[data-note-figure]').forEach(node => {
      if (node.dataset.noteFigure === key) node.innerHTML = figureBody(key);
    });
  }
  async function loadNoteFigure(key) {
    const entry = figureEntry(key), version = revision;
    if (!entry || figureUrls.has(key) || figureRequests.has(key)) return;
    figureRequests.add(key); figureErrors.delete(key); syncNoteFigure(key);
    try {
      const blob = await api(`/courses/${encodeURIComponent(detail.course.id)}/materials/${encodeURIComponent(entry.material.id)}/figures/${encodeURIComponent(entry.figure.id)}`, { binary: true });
      if (version !== revision) return;
      figureUrls.set(key, URL.createObjectURL(blob));
    } catch (error) { if (version === revision) figureErrors.set(key, error.message); }
    finally { if (version === revision) { figureRequests.delete(key); syncNoteFigure(key); } }
  }
  function queueNoteFigures() {
    figureObserver?.disconnect();
    if (!window.IntersectionObserver) return;
    figureObserver = new window.IntersectionObserver(entries => entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      figureObserver.unobserve(entry.target);
      const key = entry.target.dataset.noteFigure;
      if (!figureErrors.has(key)) loadNoteFigure(key);
    }), { rootMargin: '180px' });
    document.querySelectorAll('[data-note-figure]').forEach(node => {
      if (!figureUrls.has(node.dataset.noteFigure)) figureObserver.observe(node);
    });
  }
  function pointDiagrams(point, id) {
    return (point.diagrams || []).map((diagram, index) => {
      let source = '';
      if (diagram.kind === 'source_figure') {
        const material = detail.materials.find(material => material.pages.some(page => diagram.source_ids.includes(page.id) && (page.figures || []).some(figure => figure.id === diagram.figure_id)));
        source = material ? figureMarkup(`${material.id}:${diagram.figure_id}`) : '<p class="pw-muted">原图当前不可用，请核对引用页。</p>';
      }
      return window.StudyVisuals?.render(diagram, `${user.id}:${detail.course.id}:${id}:${index}`, guideLanguage, source) || '';
    }).join('');
  }
  function knowledgeCard(point, id, number, diagramMode, equations) {
    const body = language => `<div class="pw-point-takeaway"><span>${language === "zh" ? "核心结论" : "KEY IDEA"}</span><p>${escape(point["takeaway_" + language])}</p></div><div class="pw-point-detail" ${guideReadingMode === "overview" ? "hidden" : ""}><h4>${language === "zh" ? "概念讲解" : "UNDERSTAND IT"}</h4>${pointExplanation(point, language, equations)}<aside class="pw-point-pitfall"><h4>${language === "zh" ? "易混与边界" : "PITFALLS & LIMITS"}</h4><p>${escape(point["pitfalls_" + language])}</p></aside>${point.reading_edited ? `<details class="pw-point-original"><summary>${language === "zh" ? "对照原生成讲解" : "Compare the original generated explanation"}</summary><p>${escape(point["explanation_" + language])}</p>${point.reading_original?.["pitfalls_" + language] ? `<p>${escape(point.reading_original["pitfalls_" + language])}</p>` : ""}</details>` : ""}</div>`;
    return `<article class="pw-knowledge-point pw-clear-point" id="${escape(id)}" tabindex="-1"><header class="pw-point-heading"><span class="pw-point-number">${number}</span><div><h3>${escape(guideLanguage === "en" ? point.title_en || point.title_zh : point.title_zh)}</h3>${guideLanguage !== "en" && point.title_en ? `<p lang="en">${escape(point.title_en)}</p>` : ""}</div></header>${guideBilingual(guideLanguage === "both" ? `<h4 class="pw-point-language-title">${escape(point.title_zh)}</h4>${body("zh")}` : body("zh"), guideLanguage === "both" ? `<h4 class="pw-point-language-title">${escape(point.title_en)}</h4>${body("en")}` : body("en"), point.content_stage === "core")}${pointDiagrams(point, id)}${diagramMode && !(point.diagrams || []).length ? window.StudyDiagrams.panel(`${user.id}:${detail.course.id}:${id}`, diagramMode, guideLanguage) : ""}<footer class="pw-guide-citations"><span>课件原文</span>${(point.source_block_ids?.length ? point.source_block_ids : point.source_ids).map(guideSourceButton).join("")}</footer></article>`;
  }
  function guideSectionCard(section, diagramPlacements) {
    const title = item => escape(guideLanguage === "en" ? item.title_en || item.title_zh : item.title_zh);
    const query = searchText(guideQuery);
    return `<details class="pw-guide-section pw-module-card" id="pw-guide-${escape(section.id)}" data-guide-section="${escape(section.id)}" ${query || guideExpanded.has(section.id) || !guideCollapsed.has(section.id) ? "open" : ""}><summary><span class="pw-chapter-number">${String(section.sectionNumber).padStart(2, "0")}</span><span>${title(section)}<small>${section.points.length} 个知识点${section.content_stage === "core" ? " · 核心可读" : section.review_pending ? " · 草稿待复核" : ""}</small></span></summary>${section.content_stage === 'core' ? '<p class="pw-draft-notice" role="status">中文核心讲解已通过来源引用校验，尚未完成模型复核；英文、图解与例题待补充。暂停后可继续。</p>' : section.review_pending ? '<p class="pw-draft-notice" role="status">本节为草稿，尚待模型复核，完成后可能修订。</p>' : ""}${layoutPendingIds(section).length ? '<p class="pw-section-layout-note" role="status">现有讲解的公式布局待核验；原文转写公式可对照课件核对，解答仍需复核。 / Existing notes need formula review; compare source transcriptions with the original slides.</p>' : ""}${moduleIntro(section)}${section.points.map(point => knowledgeCard(point, point.anchor, String(point.number).padStart(2, "0"), diagramPlacements.get(point.anchor), point.teachingEquations)).join("")}${section.formulas?.some(item => item.evidence === "needs_review") ? `<details class="pw-source-details pw-module-evidence"><summary>公式核验记录 / Formula review</summary>${formulaCards({...section, currentFormulas: [], formulas: section.formulas.filter(item => item.evidence === "needs_review")})}</details>` : ""}${reviewCard(section)}<details class="pw-guide-coverage"><summary>来源覆盖与核验记录</summary>${!section.teaching_schema_version ? guideBilingual(`<p>${escape(section.summary_zh)}</p>`, `<p>${escape(section.summary_en)}</p>`) : ""}${section.coverage.map(item => `<p>${escape(guideLanguage === "en" ? item.note_en || item.note_zh : item.note_zh)} ${sourceButton(item.source_id)}</p>`).join("")}</details></details>`;
  }
  function moduleReader(sections, diagramPlacements) {
    const guide = detail.guide, modules = guide.curriculum.modules;
    const query = searchText(guideQuery), courseId = detail.course.id;
    let selected = modules.find(item => item.id === selectedGuideModules.get(courseId)) || modules[0];
    selectedGuideModules.set(courseId, selected.id);
    const label = item => escape(guideLanguage === "en" ? item.title_en || item.title_zh : item.title_zh);
    const inModule = item => sections.filter(section => section.module_id === item.id);
    // Incrementally retained older sections must remain reachable even if their
    // old curriculum no longer accompanies newly uploaded source batches.
    const unmatched = sections.filter(section => !modules.some(item => item.id === section.module_id));
    const showUnmatched = selected.id === modules[0].id;
    const visible = query ? sections : [...inModule(selected), ...(showUnmatched ? unmatched : [])];
    const index = modules.indexOf(selected), first = inModule(selected)[0];
    const names = new Map(modules.map(module => [module.id, module]));
    const navigation = `<nav class="pw-module-nav" aria-label="模块目录"><p class="pw-kicker">LEARNING CHAPTERS</p><h3>知识主线</h3><ol>${modules.map((module, i) => {
      const progress = guideModuleState(module);
      return `<li>${button("guide-module", `<span class="pw-module-index">${String(i + 1).padStart(2, "0")}</span><span><strong>${label(module)}</strong><small>${escape(progress.label)}</small></span>`, !query && selected.id === module.id, `data-id="${escape(module.id)}" ${!query && selected.id === module.id ? 'aria-current="step"' : ''}`)}</li>`;
    }).join("")}</ol></nav>`;
    const intro = query ? `<header class="pw-reader-heading"><h3>全课程搜索结果</h3><p>${sections.reduce((sum, section) => sum + section.points.length, 0)} 个匹配知识点 · 点击左侧模块可返回逐章阅读</p></header>` : `<header class="pw-reader-heading" tabindex="-1" id="pw-reader-heading"><p class="pw-kicker">MODULE ${String(index + 1).padStart(2, "0")} / ${modules.length}</p>${first ? curriculumModuleIntro(first) : guideBilingual(`<h3>${escape(selected.title_zh)}</h3><p>${escape(selected.objective_zh)}</p>`, `<h3>${escape(selected.title_en)}</h3><p>${escape(selected.objective_en)}</p>`)}<div class="pw-module-concepts"><span>本章概念</span>${(selected.concepts || []).map(concept => `<span>${label(concept)}</span>`).join("")}</div>${selected.prerequisites?.length ? `<div class="pw-prerequisite-links"><span>先修知识</span>${selected.prerequisites.filter(id => names.has(id)).map(id => button("guide-module", label(names.get(id)), false, `data-id="${escape(id)}"`)).join("")}</div>` : ""}</header>`;
    const next = modules[index + 1], previous = modules[index - 1];
    const toolbar = `<div class="pw-reading-toolbar"><p>${query ? "搜索全部模块" : "按章阅读 · 概念、公式与条件"}</p><div role="group" aria-label="阅读方式">${[["detail", "完整精讲"], ["overview", "要点速览"]].map(([id, text]) => button("guide-reading", text, guideReadingMode === id, `data-id="${id}" aria-pressed="${guideReadingMode === id}"`)).join("")}</div></div>`;
    const running = guideStarting || guide.status === "generating";
    return `${toolbar}<div class="pw-module-reader">${navigation}<main class="pw-reading-main">${intro}${visible.length ? visible.map(section => guideSectionCard(section, diagramPlacements)).join("") : `<div class="pw-mini-empty" role="status"><h3>${query ? "未找到匹配知识点，请换个关键词。" : running ? "本模块正在生成或等待处理" : "本模块精讲尚未完成"}</h3><p>${query ? "搜索会覆盖所有模块的中英文讲解。" : readOnlyId ? "档案主人尚未完成本模块精讲，公开浏览仅展示已有成果。" : running ? "当前任务正在运行，本模块完成整理与复核后会显示在这里。" : "本轮生成已暂停，大纲不代表精讲已完成。请点击上方继续生成，已有内容和有效草稿会保留。"}</p></div>`}${!query ? `<footer class="pw-chapter-pagination">${previous ? button("guide-module", `← ${label(previous)}`, false, `data-id="${escape(previous.id)}"`) : "<span></span>"}${next ? button("guide-module", `下一章：${label(next)} →`, true, `data-id="${escape(next.id)}"`) : button("tab", "进入例题练习 →", true, 'data-id="practice"')}</footer>` : ""}</main></div>`;
  }
  function guideContent() {
    const guide = detail.guide || {}, query = searchText(guideQuery);
    const diagramPlacements = window.StudyDiagrams?.placements(guideSections(guide).filter(section => !section.visual_schema_version)) || new Map();
    let ordinal = 0;
    const sections = guideSections(guide).map((section, sectionIndex) => {
      const currentFormulas = sourceFormulas(section);
      const matchesSection = searchText([section.title_zh, section.title_en, JSON.stringify(section.formulas || []), ...currentFormulas.map(item => item.block.text)].join(" ")).includes(query);
      const placements = teachingPlan({...section, currentFormulas});
      const numbered = section.points.map((point, index) => ({ ...point, content_stage: section.content_stage, teachingEquations: placements[index], anchor: `pw-point-${section.id}-${index + 1}`, number: ++ordinal }));
      const points = query && !matchesSection ? numbered.filter(point => searchText(JSON.stringify(point)).includes(query)) : numbered;
      return { ...section, currentFormulas, sectionNumber: sectionIndex + 1, points, visible: !query || matchesSection || points.length > 0 };
    }).filter(section => section.visible);
    if (guide.curriculum?.modules?.length) return moduleReader(sections, diagramPlacements);
    const title = section => escape(guideLanguage === "en" ? section.title_en || section.title_zh : section.title_zh);
    return `<div class="pw-reading-toolbar"><p>${query ? `找到 ${sections.reduce((sum, section) => sum + section.points.length, 0)} 个知识点` : "按模块建立知识体系 · 概念、公式与条件连贯阅读"}</p><div role="group" aria-label="阅读方式">${[["detail", "完整精讲"], ["overview", "要点速览"]].map(([id, text]) => button("guide-reading", text, guideReadingMode === id, `data-id="${id}" aria-pressed="${guideReadingMode === id}"`)).join("")}</div></div>
      ${!sections.length ? '<p class="pw-muted" role="status">未找到匹配知识点，请换个关键词。</p>' : `<div class="pw-reading-layout"><nav class="pw-guide-toc pw-reading-nav" aria-label="知识点目录"><h3>知识点目录 <small>CONTENTS</small></h3>${sections.map(section => `<details open><summary>${String(section.sectionNumber).padStart(2, "0")} · ${title(section)}</summary><ol>${section.points.map(point => `<li>${button("guide-point", `<span>${String(point.number).padStart(2, "0")}</span>${escape(guideLanguage === "en" ? point.title_en || point.title_zh : point.title_zh)}`, false, `data-id="${escape(point.anchor)}" data-section="${escape(section.id)}"`)}</li>`).join("")}</ol>${!section.points.length ? button("guide-section", "查看知识卡", false, `data-id="${escape(section.id)}"`) : ""}</details>`).join("")}</nav><div class="pw-reading-main">${sections.map((section, index) => `${curriculumModuleIntro(section, sections[index - 1]?.module_id)}${guideSectionCard(section, diagramPlacements)}`).join("")}</div></div>`}`;
  }
  function sourceButton(id) {
    const match = page => page.id === id || page.blocks?.some(block => block.id === id);
    const material = detail.materials.find(item => item.pages.some(match));
    const page = material?.pages.find(match);
    return page ? button("source", `${escape(material.filename)} · ${pageLabel(page)}${id === page.id ? "" : " · 原文区域"} ↗`, false, `data-id="${escape(id)}"`) : '<span class="pw-warning">引用资料当前不可用</span>';
  }
  function updateGuideContent() {
    const target = $("pw-guide-content");
    if (target) { target.dataset.language = guideLanguage; target.innerHTML = guideContent(); window.StudyMath?.render(target); queueNoteFigures(); }
  }
  const guidePriorityUpdates = new Map();
  async function prioritizeGuideModule(moduleId) {
    if (readOnlyId || detail?.guide?.status !== "generating" || !detail.guide.generation_id) return;
    const courseId = detail.course.id, generationId = detail.guide.generation_id, version = revision;
    const key = `${version}:${courseId}:${generationId}`;
    const update = guidePriorityUpdates.get(key) || { desired: moduleId, running: false };
    update.desired = moduleId; guidePriorityUpdates.set(key, update);
    if (update.running) return;
    update.running = true;
    try {
      let sent;
      while (version === revision && !readOnlyId && detail?.course.id === courseId &&
             detail.guide?.generation_id === generationId && sent !== update.desired) {
        sent = update.desired;
        await post(`/courses/${courseId}/guide/priority`, { generation_id: generationId, module_id: sent });
      }
    } catch (error) {
      if (version === revision && detail?.course.id === courseId && detail.guide?.generation_id === generationId) {
        notice = `章节已切换，优先生成设置未更新：${error.message}`; render();
      }
    } finally { guidePriorityUpdates.delete(key); }
  }
  async function generateGuide(forceRestart = false) {
    if (!detail || busy || guideStarting || detail.guide?.status === "generating") return;
    const config = modelConfig();
    if (!config.model_config_override?.api_key) {
      notice = "请先填写自己的 API Key、接口地址和模型名称，保存后再生成知识点大全。";
      render(); $("api-settings-btn").click(); return;
    }
    const version = revision, courseId = detail.course.id;
    pausePoll(); guideStarting = true; notice = ""; render();
    try {
      const guide = await post(`/courses/${courseId}/guide`, { ...config, progressive: true, priority_module_id: selectedGuideModules.get(courseId) || "", restart: forceRestart || detail.guide?.status === "ready" && !detail.guide?.stale });
      if (version !== revision) return;
      detail.guide = guide;
      await refreshCourse();
    } catch (error) {
      if (version === revision) {
        notice = error.message;
        try { await refreshCourse(); } catch { /* A later refresh can recover an accepted background task. */ }
      }
    }
    finally { if (version === revision) { guideStarting = false; render(); schedulePoll(); } }
  }
  function planPage() {
    if (!detail.materials.length) return noMaterials();
    const exercises = practiceExercises();
    const answered = new Set(detail.attempts.map(item => item.exercise_id));
    return `<div class="pw-section-heading"><div><h2>${copy("workspace.planHeading")}</h2><p>${copy("workspace.planIntro")}</p></div><span class="pw-status">${copy("workspace.planCount", {count: detail.materials.length})}</span></div>
      ${detail.course.goal ? `<div class="pw-goal"><span>${copy("workspace.learningGoal")}</span><p>${escape(detail.course.goal)}</p></div>` : ""}
      <div class="pw-plan-list">${detail.materials.map((material, index) => {
        const pages = new Set(material.pages.map(page => page.id));
        const steps = (detail.plan || []).filter(step => pages.has(step.source_id));
        const ready = material.lessons_stale || documentBusy(material) ? 0 : new Set(steps.filter(step => step.ai_ready).map(step => step.source_id)).size;
        const questions = exercises.filter(item => item.material_id === material.id);
        const completed = questions.filter(item => answered.has(item.id)).length;
        const pending = documentBusy(material);
        return `<article class="pw-plan-step pw-plan-material" data-material-id="${escape(material.id)}"><span class="pw-step-number">${String(index + 1).padStart(2, "0")}</span><div><small>${copy("workspace.lessonNum", {lesson: index + 1, count: material.pages.length})}</small><h3>${escape(material.filename)}</h3><p>${pending ? copy("workspace.planParsing") : !material.pages.length ? copy("workspace.planUnreadable") : copy("workspace.planAction")}</p><div class="pw-plan-meta"><span class="pw-tag">${copy("workspace.pageNotesProgress", {ready, total: material.pages.length})}</span>${questions.length ? `<span class="pw-tag">${readOnlyId ? copy("workspace.lessonPracticeCount", {count: questions.length}) : copy("workspace.lessonPracticeDone", {done: completed, total: questions.length})}</span>` : `<span class="pw-tag">${copy("workspace.readAndExplain")}</span>`}</div>${material.lessons_stale ? `<p class="pw-warning">${copy("workspace.planStale")}</p>` : ""}${steps.length && !pending ? `<details class="pw-plan-pages"><summary>${copy("workspace.planPages", {count: steps.length})}</summary><ol>${steps.map(step => `<li><div class="pw-plan-page-heading"><h4>${copy("workspace.planPageTitle", {number: step.number, title: escape(step.title)})}</h4>${button("source", copy("workspace.originalLink"), false, `data-id="${escape(step.source_id)}"`)}</div><p>${escape(materialMessage(step.action))}</p>${step.tasks.length ? `<ul class="pw-study-tasks">${step.tasks.map(task => `<li>${escape(task)}</li>`).join("")}</ul>` : ""}</li>`).join("")}</ol></details>` : ""}</div>${material.pages.length ? button("source", copy("workspace.lessonMaterials"), false, `data-id="${escape(material.pages[0].id)}"`) : button("tab", copy("workspace.goLibrary"), false, 'data-id="materials"')}</article>`;
      }).join("")}</div>`;
  }
  function analysisActionLabel(material, fallback) {
    const pending = material.analysis_remaining_pages ??
      (material.analyzed_pages > 0 && material.analyzed_pages < material.readable_pages);
    return copy(!material.lessons_stale && pending && ["partial", "interrupted"].includes(material.status)
      ? "workspace.notesContinue" : fallback);
  }
  function lessonsPage() {
    if (!detail.materials.length) return noMaterials();
    const readyCount = detail.materials.reduce((sum, item) => sum + item.lessons.length, 0);
    const configured = Boolean(modelConfig().model_config_override) && !readOnlyId;
    const generating = detail.materials.some(item => item.status === "analyzing");
    const emptyTitle = readOnlyId ? "workspace.notesWaitingPublic" : generating ? "workspace.notesGenerating" : "workspace.notesWaiting";
    const emptyHelp = configured ? "workspace.notesStartWithConfiguredModel" : "workspace.notesApi";
    return `<div class="pw-section-heading"><div><h2>${copy("workspace.notesHeading")}</h2><p>${copy("workspace.notesIntro")}</p></div><span class="pw-tag">${copy("workspace.notesPages", {total: readyCount})}</span></div>${modelConnectionInfo()}
      ${!readyCount ? `<div class="pw-ai-empty" role="status">${icon("spark")}<div><h3>${copy(emptyTitle)}</h3>${!readOnlyId && !generating ? `<p>${copy(emptyHelp)}</p>` : ""}<div>${!configured && !generating ? button("settings", copy("workspace.openApi"), true) : ""}${button("tab", copy("workspace.viewOriginal"), false, 'data-id="materials"')}</div>${!readOnlyId && !configured && !generating ? `<small>${copy("workspace.notesNeedModel")}</small>` : ""}</div></div>` : ""}
      ${detail.materials.map(material => `<section class="pw-lesson-group"><div class="pw-material-top"><h3>${escape(material.filename)}</h3><span class="pw-status ${escape(material.status)}">${escape(statuses[material.status] ? copy(statuses[material.status]) : material.status)} · ${material.analyzed_pages}/${material.readable_pages}</span></div><p class="pw-analysis-note">${escape(materialMessage(material.analysis_note))}</p>${understandingPanel(material)}${["needs_model", "partial", "interrupted"].includes(material.status) ? button("settings", copy("workspace.checkApi")) : ""}${material.status !== "analyzing" ? button("analyze", `${icon("spark")} ${analysisActionLabel(material, "workspace.notesRegenerate")}`, false, `data-id="${escape(material.id)}"`) : ""}${material.lessons_stale ? `<p class="pw-warning">${copy("workspace.notesStale")}</p>` : ""}${material.lessons.map(lesson => `<article class="pw-lesson"><div class="pw-lesson-source"><span>${copy("workspace.aiGenerated", {model: escape(lesson.model_name || material.model_name || "")})}</span>${button("source", copy("workspace.openSourcePage", {number: escape(lesson.source_id.split(":p")[1])}), false, `data-id="${escape(lesson.source_id)}"`)}</div><div class="pw-bilingual"><section><span class="pw-language">中文讲解</span><h3>${escape(lesson.title_zh)}</h3><p>${escape(lesson.explanation_zh)}</p></section><section lang="en"><span class="pw-language">ENGLISH EXPLANATION</span><h3>${escape(lesson.title_en)}</h3><p>${escape(lesson.explanation_en)}</p></section></div><div class="pw-terms">${lesson.key_terms.map(term => `<span>${escape(term)}</span>`).join("")}</div></article>`).join("")}</section>`).join("")}`;
  }
  function practiceExercises() {
    const items = detail.practice_exercises || detail.materials.flatMap(material => material.exercises.map(exercise => ({ ...exercise, material_id: material.id, filename: material.filename })));
    return items.map(exercise => ({ ...exercise, material: detail.materials.find(material => material.id === exercise.material_id) })).filter(exercise => exercise.material);
  }
  function practicePage() {
    if (readOnlyId) return `<div class="pw-section-heading"><h2>${copy("workspace.practicePublic")}</h2><p>${copy("workspace.practicePublicHelp")}</p></div>${practiceExercises().map(exercise => `<article class="pw-exercise"><div class="pw-exercise-prompt">${escape(exercise.prompt)}</div>${exercise.prompt_en ? `<p lang="en">${escape(exercise.prompt_en)}</p>` : ""}${(exercise.source_ids || []).map(sourceButton).join(" ")}${exampleCards({worked_examples: exercise.guide_examples || []})}</article>`).join("") || `<p class="pw-muted">${copy("workspace.noExamples")}</p>`}`;
    if (!detail.materials.length) return noMaterials();
    const exercises = practiceExercises();
    if (!exercises.length) return `<div class="pw-mini-empty"><h3>${copy("workspace.practiceEmpty")}</h3><p>${copy("workspace.practiceEmptyHelp")}</p>${button("tab", copy("workspace.viewMaterials"), false, 'data-id="materials"')}</div>`;
    return `<div class="pw-section-heading"><div><h2>${copy("workspace.practiceHeading")}</h2><p>${copy("workspace.practiceHelp")}</p></div><span class="pw-tag">${copy("workspace.questionCount", {count: exercises.length})}</span></div>${exercises.map((exercise, index) => {
      const attempt = [...detail.attempts].reverse().find(item => item.exercise_id === exercise.id);
      const draft = drafts.has(exercise.id) ? drafts.get(exercise.id) : attempt?.answer || "";
      const page = exercise.material.pages.find(item => item.id === exercise.source_id);
      return `<article class="pw-exercise"><div class="pw-exercise-top"><span class="pw-kicker">PRACTICE ${String(index + 1).padStart(2, "0")}</span>${button("source", `${escape(exercise.filename)} ${copy("workspace.sourceInline")}`, false, `data-id="${escape(exercise.source_id)}"`)}</div><div class="pw-exercise-prompt">${escape(exercise.prompt)}</div>${exercise.prompt_en ? `<p lang="en">${escape(exercise.prompt_en)}</p>` : ""}${exercise.needs_review ? `<p class="pw-warning">${copy("workspace.exampleUncertain")}</p>` : ""}${(exercise.source_ids || []).filter(id => id !== exercise.source_id).map(sourceButton).join(" ")}${page ? previewControl(page, exercise.material, exercise.id) : ""}<label for="pw-answer-${escape(exercise.id)}">${copy("workspace.yourAnswer")}</label><textarea class="form-input" id="pw-answer-${escape(exercise.id)}" data-draft="${escape(exercise.id)}" rows="4" maxlength="4000" placeholder="${copy("workspace.answerPlaceholder")}">${escape(draft)}</textarea><div class="pw-exercise-footer"><span>${exercise.needs_review ? copy("workspace.practiceReview") : exercise.has_reference_answer ? copy("workspace.practiceHasAnswer") : copy("workspace.practiceNoAnswer")}</span>${button("answer", attempt ? copy("workspace.submitAgain") : copy("workspace.submitAnswer"), true, `data-id="${escape(exercise.id)}" ${busy ? "disabled" : ""}`)}</div>${exampleCards({worked_examples: exercise.guide_examples || []})}${attempt ? `<div class="pw-feedback ${attempt.verdict}"><strong>${attempt.verdict === "correct" ? copy("workspace.answerSupported") : attempt.verdict === "insufficient_evidence" ? copy("workspace.answerUngraded") : copy("workspace.answerReview")}</strong><p>${escape(attempt.feedback_zh)}</p><p lang="en">${escape(attempt.feedback_en)}</p>${attempt.reference_answer ? `<details><summary>${copy("workspace.referenceAnswer")}</summary><div class="pw-exercise-reference">${escape(attempt.reference_answer)}</div></details>` : ""}</div>` : ""}</article>`;
    }).join("")}`;
  }
  function askPage() {
    if (!detail.materials.length) return noMaterials();
    const concepts = [...new Set(detail.materials.flatMap(material => material.lessons.flatMap(lesson => lesson.key_terms)))];
    return `<div class="pw-section-heading"><div><h2>${copy("workspace.askHeading")}</h2><p>${copy("workspace.askIntro")}</p></div><span class="pw-tag">${copy("workspace.courseSearch")}</span></div>${concepts.length ? `<div class="pw-terms pw-concept-list">${concepts.slice(0, 30).map(term => `<span>${escape(term)}</span>`).join("")}</div>` : ""}<div class="pw-ask-box"><label for="pw-question">${copy("workspace.askPrompt")}</label><textarea id="pw-question" class="form-input" data-draft="${escape(detail.course.id)}:question" rows="3" maxlength="1000" placeholder="${copy("workspace.askExample")}">${escape(drafts.get(detail.course.id + ":question") || "")}</textarea><div>${button("ask", `${icon("spark")} ${copy("workspace.askSearch")}`, true, busy ? "disabled" : "")}</div></div>${questionResult ? `<article class="pw-answer"><span class="pw-status">${questionResult.mode === "ai" ? copy("workspace.citedAnswer") : questionResult.mode === "no_evidence" ? copy("workspace.noEvidence") : copy("workspace.retrievalOnly")}</span><p>${escape(questionResult.answer_zh)}</p><p lang="en">${escape(questionResult.answer_en)}</p>${questionResult.sources.map(source => `<details class="pw-source-details"><summary>${copy("workspace.askSource", {file: escape(source.filename), number: source.number, title: escape(source.title)})}</summary><pre>${escape(source.text)}</pre></details>`).join("")}</article>` : `<div class="pw-ask-note">${icon("layers")} ${copy("workspace.questionScope", {course: escape(courseLabel(detail.course))})}</div>`}`;
  }

  function updateNameHint(original, targetLanguage, example) {
    const suggestion = window.SiteI18n.suggestedAcademicName($(original).value, targetLanguage);
    $(original + "-" + targetLanguage).placeholder = suggestion || copy(example);
  }
  function updateCourseNameHints() {
    updateNameHint("pw-course-name", "zh", "workspace.chineseCourseExample");
    updateNameHint("pw-course-name", "en", "workspace.englishCourseExample");
  }
  function updateMajorNameHints() {
    updateNameHint("pw-profile-major", "zh", "workspace.chineseMajorExample");
    updateNameHint("pw-profile-major", "en", "workspace.englishMajorExample");
  }
  function openModal(course = null) {
    if ($("pw-create-course-btn").disabled) return;
    editingCourseEnglishName = course?.id || null;
    $("pw-course-form").reset();
    const title = $("pw-course-dialog-title");
    title.dataset.i18n = course ? "workspace.editCourseNames" :
      courses.length ? "workspace.newCourse" : "workspace.firstCourse";
    title.textContent = copy(title.dataset.i18n);
    const submit = $("pw-course-submit-label");
    submit.dataset.i18n = course ? "workspace.saveCourseNames" : "workspace.createCourse";
    submit.textContent = copy(submit.dataset.i18n);
    $("pw-course-name").readOnly = Boolean(course);
    $("pw-course-name").value = course?.name || "";
    $("pw-course-name-en").value = course?.name_en || "";
    $("pw-course-name-zh").value = course?.name_zh || "";
    updateCourseNameHints();
    $("pw-course-creation-fields").hidden = Boolean(course);
    $("pw-course-error").textContent = "";
    $("pw-course-modal").hidden = false;
    $(course ? "pw-course-name-" + window.SiteI18n.language : "pw-course-name").focus();
  }
  function closeModal() {
    ["pw-course-modal", "pw-profile-modal"].forEach(id => { if ($(id)) $(id).hidden = true; });
  }
  function openProfileModal() {
    if (sharingSaving) return;
    if (profileSaving) return;
    $("pw-profile-major").value = user.major === "自主学习" ? "" : user.major || "";
    $("pw-profile-major-en").value = user.major_en || "";
    $("pw-profile-major-zh").value = user.major_zh || "";
    updateMajorNameHints();
    $("pw-profile-error").textContent = "";
    $("pw-save-profile-btn").disabled = false;
    $("pw-save-profile-btn").textContent = copy("workspace.saveMajor");
    $("pw-profile-modal").hidden = false;
    $("pw-profile-major").focus();
  }
  async function saveProfile(event) {
    event.preventDefault();
    if (profileSaving || sharingSaving || readOnlyId || requiresLogin || !user) return;
    const major = $("pw-profile-major").value.trim();
    if (!major || major.length > 120) {
      $("pw-profile-error").textContent = copy("workspace.majorValidation");
      $("pw-profile-major").focus(); return;
    }
    const enteredEnglishName = $("pw-profile-major-en").value.trim();
    const enteredChineseName = $("pw-profile-major-zh").value.trim();
    const majorEn = major !== user.major && enteredEnglishName === user.major_en ? "" : enteredEnglishName;
    const majorZh = major !== user.major && enteredChineseName === user.major_zh ? "" : enteredChineseName;
    const version = ++profileRevision, owner = user.id;
    profileSaving = true;
    $("pw-save-profile-btn").disabled = true;
    $("pw-save-profile-btn").textContent = copy("workspace.saving");
    $("pw-profile-error").textContent = "";
    try {
      const data = await api("/profile", { method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ major, major_en: majorEn, major_zh: majorZh }) });
      if (version !== profileRevision || user?.id !== owner) return;
      syncProfile(data.profile);
      closeModal(); notice = localizedNotice("workspace.majorSaved");
    } catch (error) {
      if (version !== profileRevision || user?.id !== owner) return;
      $("pw-profile-error").textContent = error.message;
      if (error.status === 401) { requiresLogin = true; notice = error.message; closeModal(); }
    } finally {
      if (version === profileRevision && user?.id === owner) {
        profileRevision++; profileSaving = false;
        $("pw-save-profile-btn").disabled = false;
        $("pw-save-profile-btn").textContent = copy("workspace.saveMajor");
        render();
      }
    }
  }
  async function createCourse(event) {
    event.preventDefault();
    const version = revision;
    const name = $("pw-course-name").value.trim();
    if (!name) { $("pw-course-name").focus(); return; }
    if (readOnlyId || requiresLogin || $("pw-create-course-btn").disabled) return;
    const names = { name_en: $("pw-course-name-en").value.trim(), name_zh: $("pw-course-name-zh").value.trim() };
    const courseId = editingCourseEnglishName;
    $("pw-create-course-btn").disabled = true;
    try {
      if (courseId) {
        const updated = await api(`/courses/${encodeURIComponent(courseId)}/names`, {
          method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(names)
        });
        if (version !== revision || detail?.course.id !== courseId) return;
        detailRefresh++;
        detail.course = updated;
        courses = courses.map(course => course.id === updated.id
          ? {...course, name_en: updated.name_en, name_zh: updated.name_zh} : course);
        closeModal();
        notice = localizedNotice("workspace.courseNamesSaved");
        render();
        schedulePoll();
        return;
      }
      const course = await post("/courses", { name, ...names, goal: $("pw-course-goal").value.trim(), color: ["blue", "violet", "green", "amber"][courses.length % 4] });
      if (version !== revision) return;
      closeModal(); $("pw-course-form").reset();
      const data = await api();
      if (version !== revision) return;
      courses = data.courses;
      await openCourse(course.id);
    } catch (error) { if (version === revision) $("pw-course-error").textContent = error.message; }
    finally { $("pw-create-course-btn").disabled = false; }
  }

  async function uploadFiles(files) {
    if (!detail || busy || !files.length) return;
    if (detail.guide?.status === "generating") {
      notice = localizedNotice("workspace.uploadBlocked"); render(); return;
    }
    pausePoll();
    const courseId = detail.course.id, version = revision;
    busy = true; const errors = []; let uploaded = 0, lastMaterialId = "";
    try {
      for (let index = 0; index < files.length; index++) {
        if (version !== revision) return;
        const file = files[index];
        notice = localizedNotice("workspace.readingFile", {number: index + 1, total: files.length, name: file.name}); render();
        if (file.size > 12 * 1024 * 1024) { errors.push(copy("workspace.tooLarge", {name: file.name})); continue; }
        try {
          const uploadedMaterial = await api(`/courses/${courseId}/materials?filename=${encodeURIComponent(file.name)}&quick=true`, {
            method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: file
          });
          if (version !== revision) return;
          uploaded++; lastMaterialId = uploadedMaterial.id;
        } catch (error) { if (version !== revision) return; errors.push(`${file.name}：${error.message}`); }
      }
      if (version !== revision) return;
      await refreshCourse();
      if (version !== revision) return;
      if (uploaded) {
        outline.materialId = lastMaterialId;
        activeTab = "outline";
        notice = localizedNotice("workspace.outlineUploaded");
      } else notice = localizedNotice("workspace.uploadFailed");
      if (errors.length) notice += " " + errors.join("；");
      const data = await api();
      if (version === revision) courses = data.courses;
    } catch (error) { if (version === revision) notice = error.message; }
    finally { if (version === revision) { busy = false; render(); schedulePoll(); } }
  }
  async function analyze(id) {
    const version = revision, courseId = detail.course.id;
    const material = detail.materials.find(item => item.id === id);
    if (material?.status === "analyzing") return;
    if (material) { material.status = "analyzing"; material.analysis_note = copy("workspace.analysisPreparing"); render(); }
    try {
      await post(`/courses/${courseId}/materials/${id}/analyze`, modelConfig());
      if (version === revision) await refreshCourse();
    } catch (error) { if (version === revision) { notice = error.message; if (material) material.status = "interrupted"; render(); } }
  }
  async function answer(id) {
    if (busy) return;
    const answer = $("pw-answer-" + id)?.value.trim();
    if (!answer) { $("pw-answer-" + id)?.focus(); return; }
    const version = revision, courseId = detail.course.id;
    pausePoll(); busy = true; notice = localizedNotice("workspace.answerChecking"); render();
    try {
      const result = await post(`/courses/${courseId}/practice`, { ...modelConfig(), exercise_id: id, answer }, true);
      if (version !== revision) return;
      detail.attempts.push(result); notice = localizedNotice("workspace.answerSaved");
    } catch (error) { if (version === revision) notice = error.message; }
    finally { if (version === revision) { busy = false; render(); schedulePoll(); } }
  }
  async function ask() {
    if (busy) return;
    const question = $("pw-question")?.value.trim();
    if (!question) { $("pw-question")?.focus(); return; }
    const version = revision, courseId = detail.course.id;
    pausePoll(); busy = true; notice = localizedNotice("workspace.searchingSources"); render();
    try {
      const result = await post(`/courses/${courseId}/ask`, { ...modelConfig(), question }, true);
      if (version !== revision) return;
      questionResult = result; notice = "";
    } catch (error) { if (version === revision) notice = error.message; }
    finally { if (version === revision) { busy = false; render(); schedulePoll(); } }
  }
  function showSource(id) {
    const match = page => page.id === id || page.blocks?.some(block => block.id === id);
    const material = detail?.materials.find(item => item.pages.some(match));
    if (!material) return;
    Object.assign(sourceView(material.id), { open: true, query: "", index: material.pages.findIndex(match) });
    activeTab = "materials"; render();
    const node = $(id.includes(":b") ? "pw-block-" + id : "pw-source-" + id);
    if (node) {
      node.closest("details").open = true;
      node.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }
  async function handleAction(action, node) {
    if (!user || node.disabled) return;
    if (action === "exit-public") { exitPublic(); return; }
    if (action === "reauth") {
      openAuthModal("login");
      $("auth-username-input").value = user.name;
      $("auth-password-input").focus();
      return;
    }
    if (requiresLogin || (readOnlyId && !readingActions.has(action))) return;
    if (action === "edit-profile") openProfileModal();
    else if (action === "close-profile") closeModal();
    else if (action === "add-course") openModal();
    else if (action === "edit-course-names" && detail) openModal(detail.course);
    else if (action === "close-course") closeModal();
    else if (action === "home") { abortRequests(); pendingDeletion = null; revision++; detail = null; notice = ""; busy = false; render(); refresh(); }
    else if (action === "course") openCourse(node.dataset.id);
    else if (action === "upload") $("pw-files")?.click();
    else if (action === "tab" && ["materials", "outline", "plan", "practice", "ask"].includes(node.dataset.id)) {
      activeTab = node.dataset.id; render();
    }
    else if (action === "outline-file") openOutlineFile(node.dataset.id);
    else if (action === "outline-map-view") setOutlineMapView(node.dataset.id);
    else if (action === "outline-language") {
      applyLanguage(window.SiteI18n.language === "en" ? "zh" : "en");
      $("pw-outline-language")?.focus({ preventScroll: true });
    }
    else if (action === "outline-focus-map") focusOutlineNode(outline.selected, true);
    else if (action === "outline-generate-study") generateStudyOutline();
    else if (action === "outline-retry-candidates") {
      const material = outlineMaterial();
      if (material) outline.candidateErrors.delete(material.id + ":" + window.SiteI18n.language);
      render();
    }
    else if (action === "outline-open-map") openExpandedOutline();
    else if (action === "outline-close-map" && expandedOutline) window.history.back();
    else if (action === "outline-mode" && ["list", "map"].includes(node.dataset.id)) {
      outline.mode = node.dataset.id; render();
    }
    else if (action === "outline-zoom" && outlineMap) {
      if (node.dataset.id === "in") outlineMap.view.zoom_in();
      else outlineMap.view.zoom_out();
    }
    else if (action === "outline-new" && !outline.saving) {
      const material = outlineMaterial();
      if (!material) return;
      resetOutlineForm();
      const point = selectedOutlinePoint(material);
      Object.assign(outline, {
        formOpen: true,
        parentId: point && !point.suggested ? point.id : "",
        formSource: currentOutlinePage(outlinePages(material))?.id || "",
      });
      render();
      $("pw-outline-title")?.focus();
    }
    else if (action === "outline-toggle-suggestions") {
      const material = outlineMaterial();
      outline.showSuggestions = !(outline.showSuggestions ?? !material?.outline_points?.length);
      if (!outline.showSuggestions && outline.selected.startsWith("suggest:")) outline.selected = "";
      render();
    }
    else if (action === "outline-add-suggestion") {
      const material = outlineMaterial(), point = material && selectedOutlinePoint(material);
      if (point?.suggested) {
        outline.showSuggestions = true;
        const parent = material.outline_points?.find(item => point.section
          && (window.OutlineMap.conceptLabel(item.title) || item.title) === point.section);
        saveOutlinePoint(null, {
          title: point.title.slice(0, 160), content: point.content, source_id: point.source_id, parent_id: parent?.id || null,
          ...Object.fromEntries(["title_en", "title_zh", "content_en", "content_zh"]
            .filter(key => point[key]).map(key => [key, point[key]])),
        }, true);
      }
    }
    else if (action === "outline-page") openOutlinePage(node.dataset.id, !["pw-outline-prev", "pw-outline-next"].includes(node.id));
    else if (action === "outline-generate-brief") generateOutlineBrief();
    else if (action === "outline-retry-slide") {
      const material = outlineMaterial();
      const page = material && currentOutlinePage(outlinePages(material));
      const frame = $("pw-outline-slide");
      if (page && frame) {
        previewErrors.delete("outline:" + page.id);
        paintOutlineSlide(frame, page);
        void loadOutlineSlide();
      }
    }
    else if (action === "outline-edit") editOutlinePoint(node.dataset.id);
    else if (action === "outline-cancel") { resetOutlineForm(); render(); }
    else if (action === "outline-use-page") {
      outline.formSource = node.dataset.id;
      render();
      $("pw-outline-title")?.focus();
    }
    else if (action === "outline-master") saveOutlinePoint(node.dataset.id, { mastered: node.dataset.mastered !== "true" });
    else if (action === "guide-language") { guideLanguage = node.dataset.id; render(); }
    else if (action === "guide-reading") { guideReadingMode = node.dataset.id; updateGuideContent(); }
    else if (action === "guide-module") {
      if (!detail.guide?.curriculum?.modules?.some(item => item.id === node.dataset.id)) return;
      selectedGuideModules.set(detail.course.id, node.dataset.id); guideQuery = "";
      prioritizeGuideModule(node.dataset.id);
      const search = $("pw-guide-search"); if (search) search.value = "";
      updateGuideContent(); $("pw-reader-heading")?.focus({ preventScroll: true });
      $("pw-guide-content")?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    else if (action === "guide-point") {
      const section = $("pw-guide-" + node.dataset.section), target = $(node.dataset.id);
      if (section && target) { section.open = true; guideExpanded.add(node.dataset.section); guideCollapsed.delete(node.dataset.section); target.focus({ preventScroll: true }); target.scrollIntoView({ behavior: "smooth", block: "start" }); }
    }
    else if (action === "guide-section") {
      const section = guideSections(detail.guide).find(item => item.id === node.dataset.id);
      if (section?.module_id) { selectedGuideModules.set(detail.course.id, section.module_id); guideQuery = ""; updateGuideContent(); }
      guideExpanded.add(node.dataset.id);
      const target = $("pw-guide-" + node.dataset.id);
      if (target) { target.open = true; target.scrollIntoView({ behavior: "smooth", block: "start" }); }
    }
    else if (action === "answer") answer(node.dataset.id);
    else if (action === "ask") ask();
    else if (action === "source") showSource(node.dataset.id);
    else if (action === "preview-page") previewPage(node);
    else if (action === "load-figure") loadNoteFigure(node.dataset.id);
    else if (action === "understand") understandDocument(node.dataset.id, node.dataset.engine || "");
    else if (action === "source-prev" || action === "source-next") {
      sourceView(node.dataset.id).index += action === "source-prev" ? -1 : 1;
      updateSourceViewer(node.dataset.id);
    }
    else if (action === "settings") $("api-settings-btn").click();
    else if (action === "dismiss") { notice = ""; render(); }
    else if (action === "delete-course") requestDeletion(null, true);
    else if (action === "delete-material" || action === "clear-materials") requestDeletion(action === "delete-material" ? node.dataset.id : null);
    else if (action === "cancel-deletion") cancelDeletion();
    else if (action === "review-deletion") reviewCourseDeletion();
    else if (action === "confirm-deletion") confirmDeletion();

  }
  window.openPublicStudyProfile = openPublic;
  window.closePublicStudyProfile = exitPublic;
  return { activate, remember, profiles, renderProfiles };
})();

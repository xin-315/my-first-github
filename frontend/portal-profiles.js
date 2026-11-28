/* The homepage directory reads published profiles without a personal session. */
window.PublicStudyProfiles = (() => {
  const list = document.getElementById("portal-public-profiles");
  const status = document.getElementById("public-profiles-status");
  const refreshButton = document.getElementById("refresh-public-profiles");
  const loginButton = document.getElementById("portal-personal-login");
  let profiles = [], phase = "loading", revision = 0, controller = null;
  const text = key => window.SiteI18n.t(`profiles.${key}`);
  function render() {
    if (!list || !status || !refreshButton) return;
    status.textContent = text(phase === "ready" && !profiles.length ? "empty" : phase);
    refreshButton.textContent = text("refresh");
    refreshButton.disabled = phase === "loading";
    const account = currentPortalAccount();
    document.getElementById("public-profiles-help").textContent = account ? "" : text("help");
    loginButton.textContent = account ? window.SiteI18n.t("auth.profile") : text("login");
    list.replaceChildren();
    for (const profile of profiles) {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "demo-user-card portal-public-profile";
      card.dataset.publicId = profile.public_id;
      for (const [className, value] of [
        ["demo-avatar", profile.avatar || profile.name.charAt(0)], ["demo-name", profile.name],
        ["demo-role", window.SiteI18n.academicName(profile.major, profile.major_en, profile.major_zh)],
        ["demo-subject", text("label")], ["portal-profile-action", text("open")]
      ]) {
        const part = document.createElement("span");
        part.className = className;
        part.textContent = value;
        card.append(part);
      }
      card.addEventListener("click", () => window.openPublicStudyProfile?.(profile.public_id));
      list.append(card);
    }
  }
  async function refresh() {
    if (!list) return;
    const version = ++revision;
    controller?.abort();
    const request = new AbortController();
    controller = request;
    // Do not leave stale public cards visible while rechecking publication.
    profiles = []; phase = "loading"; render();
    const timeout = setTimeout(() => request.abort(), 15000);
    try {
      const response = await fetch(`${API_BASE}/api/workspace/public/profiles`, {signal: request.signal, cache: "no-store"});
      if (!response.ok) throw new Error("Public profiles unavailable");
      const data = await response.json();
      if (version !== revision) return;
      if (!Array.isArray(data.profiles)) throw new Error("Invalid public profile list");
      profiles = data.profiles.filter(profile => typeof profile.public_id === "string" && profile.public_id && typeof profile.name === "string");
      phase = "ready";
    } catch {
      if (version !== revision) return;
      profiles = []; phase = "error";
    } finally {
      clearTimeout(timeout);
      if (version === revision) { controller = null; render(); }
    }
  }
  refreshButton?.addEventListener("click", refresh);
  loginButton?.addEventListener("click", () => {
    if (currentPortalAccount()) enterPortalWorkspace();
    else openAuthModal("login");
  });
  return { refresh, render };
})();

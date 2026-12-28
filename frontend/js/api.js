/* DarkGuard AI REST API client with graceful offline fallback */
(function () {
  const SETTINGS_KEY = "darkguard_settings_v1";

  function getSettings() {
    try {
      return Object.assign(
        { apiBase: "", llmProvider: "auto", llmApiKey: "" },
        JSON.parse(localStorage.getItem(SETTINGS_KEY) || "{}")
      );
    } catch {
      return { apiBase: "", llmProvider: "auto", llmApiKey: "" };
    }
  }

  function saveSettings(next) {
    localStorage.setItem(SETTINGS_KEY, JSON.stringify(next));
  }

  function resolveBase() {
    const { apiBase } = getSettings();
    if (apiBase && apiBase.trim()) return apiBase.trim().replace(/\/+$/, "");
    if (window.location.protocol === "file:") return "http://127.0.0.1:8000";
    return window.location.origin;
  }

  let backendOnline = false;
  let healthInfo = null;

  async function request(path, options = {}) {
    const url = `${resolveBase()}${path}`;
    const resp = await fetch(url, Object.assign({
      headers: { "Content-Type": "application/json" }
    }, options));
    if (!resp.ok) {
      let detail = `Request failed (HTTP ${resp.status})`;
      try {
        const err = await resp.json();
        if (err.detail) detail = err.detail;
      } catch {}
      throw new Error(detail);
    }
    return resp.json();
  }

  async function checkHealth() {
    try {
      healthInfo = await request("/api/health");
      backendOnline = healthInfo && healthInfo.status === "ok";
    } catch {
      backendOnline = false;
      healthInfo = null;
    }
    return { online: backendOnline, info: healthInfo };
  }

  async function getTaxonomy() {
    if (backendOnline) {
      const data = await request("/api/taxonomy");
      return data.categories || [];
    }
    return window.LocalDarkGuard.taxonomy;
  }

  async function analyzeTextOrHtml({ content, sourceType, title, useLlm }) {
    const s = getSettings();
    if (backendOnline) {
      return request("/api/analyze", {
        method: "POST",
        body: JSON.stringify({
          content,
          source_type: sourceType,
          title: title || null,
          use_llm: Boolean(useLlm),
          llm_provider: s.llmProvider || "auto",
          api_key: s.llmApiKey || null,
          save_history: true
        })
      });
    }
    return window.LocalDarkGuard.analyze(content, sourceType, title);
  }

  async function analyzeUrl({ url, useLlm }) {
    if (!backendOnline) {
      throw new Error("Live URL scanning requires the FastAPI backend. Run `python run.py` and refresh.");
    }
    const s = getSettings();
    return request("/api/analyze-url", {
      method: "POST",
      body: JSON.stringify({
        url,
        use_llm: Boolean(useLlm),
        llm_provider: s.llmProvider || "auto",
        api_key: s.llmApiKey || null,
        save_history: true
      })
    });
  }

  async function getHistory() {
    if (backendOnline) return request("/api/history?limit=60");
    return window.LocalDarkGuard.listHistory();
  }

  async function getScan(scanId) {
    if (backendOnline && !scanId.startsWith("loc_")) {
      return request(`/api/history/${encodeURIComponent(scanId)}`);
    }
    return window.LocalDarkGuard.getScan(scanId);
  }

  async function deleteScan(scanId) {
    if (backendOnline && !scanId.startsWith("loc_")) {
      return request(`/api/history/${encodeURIComponent(scanId)}`, { method: "DELETE" });
    }
    return window.LocalDarkGuard.deleteScan(scanId);
  }

  async function clearHistory() {
    if (backendOnline) return request("/api/history", { method: "DELETE" });
    window.LocalDarkGuard.clearAll();
    return { cleared: true };
  }

  async function getStats() {
    if (backendOnline) return request("/api/stats");
    return window.LocalDarkGuard.getStats();
  }

  function exportUrl(scanId, format) {
    return `${resolveBase()}/api/export/${encodeURIComponent(scanId)}?format=${format}`;
  }

  window.DarkGuardAPI = {
    isOnline: () => backendOnline,
    getHealthInfo: () => healthInfo,
    getSettings,
    saveSettings,
    checkHealth,
    getTaxonomy,
    analyzeTextOrHtml,
    analyzeUrl,
    getHistory,
    getScan,
    deleteScan,
    clearHistory,
    getStats,
    exportUrl
  };
})();

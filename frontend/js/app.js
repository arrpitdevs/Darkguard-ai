/* DarkGuard AI Frontend Application Controller */
(function () {
  const state = {
    sourceType: "text",
    currentScan: null,
    severityFilter: "all",
    taxonomy: [],
    historyRows: []
  };

  const $ = (id) => document.getElementById(id);

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(msg) {
    const el = $("toast");
    el.textContent = msg;
    el.classList.remove("hidden");
    clearTimeout(showToast._t);
    showToast._t = setTimeout(() => el.classList.add("hidden"), 2800);
  }

  function showError(msg) {
    const box = $("scanError");
    if (!msg) {
      box.classList.add("hidden");
      box.textContent = "";
      return;
    }
    box.textContent = msg;
    box.classList.remove("hidden");
  }

  function switchView(viewName) {
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      const active = btn.dataset.view === viewName;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-selected", String(active));
    });
    document.querySelectorAll(".view").forEach((sec) => {
      sec.classList.toggle("active", sec.id === `view-${viewName}`);
    });
    if (viewName === "history") loadHistoryView();
    if (viewName === "taxonomy") loadTaxonomyView();
  }

  function switchSource(source) {
    state.sourceType = source;
    document.querySelectorAll(".source-tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.source === source);
    });
    const isUrl = source === "url";
    $("textInputPane").classList.toggle("hidden", isUrl);
    $("urlInputPane").classList.toggle("hidden", !isUrl);
    $("contentInput").placeholder = source === "html"
      ? "Paste raw HTML markup (forms, cookie banners, checkout pages, inline CSS)..."
      : "Paste website copy, modal dialog text, pricing disclosures, or terms here...";
    showError("");
  }

  function updateCounters() {
    const val = $("contentInput").value;
    const words = val.trim() ? val.trim().split(/\s+/).length : 0;
    $("charCounter").textContent = `${val.length.toLocaleString()} characters · ${words.toLocaleString()} words`;
  }

  async function refreshConnection() {
    const pill = $("engineStatus");
    const txt = $("engineStatusText");
    const { online, info } = await window.DarkGuardAPI.checkHealth();
    pill.classList.toggle("online", online);
    pill.classList.toggle("offline", !online);
    if (online) {
      txt.textContent = "Backend Connected";
      const s = window.DarkGuardAPI.getSettings();
      const hasLlm = info?.llm_configured?.gemini || info?.llm_configured?.openai || Boolean(s.llmApiKey);
      $("llmHint").textContent = hasLlm ? "(ready)" : "(needs API key)";
    } else {
      txt.textContent = "Local Preview Mode";
      $("llmHint").textContent = "(requires backend)";
    }
  }

  async function runAnalysis() {
    showError("");
    const btn = $("analyzeBtn");
    const useLlm = $("useLlmToggle").checked;

    btn.disabled = true;
    btn.querySelector("span").textContent = "Analyzing...";

    try {
      let result;
      if (state.sourceType === "url") {
        const url = $("urlInput").value.trim();
        if (!url) throw new Error("Please enter a public website URL to scan.");
        result = await window.DarkGuardAPI.analyzeUrl({ url, useLlm });
      } else {
        const content = $("contentInput").value;
        if (!content.trim()) throw new Error("Please paste UX copy or HTML markup (or choose a sample).");
        result = await window.DarkGuardAPI.analyzeTextOrHtml({
          content,
          sourceType: state.sourceType,
          title: $("scanTitle").value.trim(),
          useLlm
        });
      }

      state.currentScan = result;
      state.severityFilter = "all";
      renderReport(result);
      showToast(`Audit complete — Score ${result.risk_score}/100 (Grade ${result.risk_grade})`);
    } catch (err) {
      showError(err.message || "Scan failed.");
    } finally {
      btn.disabled = false;
      btn.querySelector("span").textContent = "Analyze Now";
    }
  }

  function renderReport(scan) {
    $("emptyState").classList.add("hidden");
    $("summaryContent").classList.remove("hidden");
    $("detailsSection").classList.remove("hidden");

    $("resultMetaKicker").textContent = `${scan.source_type.toUpperCase()} AUDIT · ${scan.word_count} WORDS` +
      (scan.dom_checks_run ? ` · ${scan.dom_checks_run} DOM CHECKS` : "");
    $("resultTitle").textContent = scan.title;
    $("resultEngineBadge").textContent = scan.engine_mode;

    window.DarkGuardCharts.renderGauge($("riskGaugeMount"), scan.risk_score, scan.risk_grade, scan.risk_label);

    $("sevCritical").textContent = scan.severity_counts.critical || 0;
    $("sevHigh").textContent = scan.severity_counts.high || 0;
    $("sevMedium").textContent = scan.severity_counts.medium || 0;
    $("sevLow").textContent = scan.severity_counts.low || 0;

    const barItems = (scan.category_breakdown || []).slice(0, 5).map((b) => ({
      label: `${b.category_name} (×${b.count})`,
      value: b.score_contribution,
      displayValue: `+${b.score_contribution} pts`,
      color: window.DarkGuardCharts.severityColor(b.severity)
    }));
    window.DarkGuardCharts.renderBars($("categoryBarsMount"), barItems, "No manipulative categories detected.");

    // Optional LLM card
    const llm = scan.llm_summary || {};
    const llmCard = $("llmCard");
    if (llm.used) {
      llmCard.classList.remove("hidden");
      $("llmProviderTitle").textContent = `${(llm.provider || "AI").toUpperCase()} Review (${llm.model || "model"})`;
      $("llmExecSummary").textContent = llm.executive_summary || "";
      $("llmErrorNote").classList.add("hidden");

      const notes = llm.additional_notes || [];
      $("llmNotesWrap").classList.toggle("hidden", notes.length === 0);
      $("llmNotesList").innerHTML = notes.map((n) => `<li>${escapeHtml(n)}</li>`).join("");

      $("llmRewriteWrap").classList.toggle("hidden", !llm.overall_rewrite);
      $("llmOverallRewrite").textContent = llm.overall_rewrite || "";
    } else if (llm.error) {
      llmCard.classList.remove("hidden");
      $("llmProviderTitle").textContent = "LLM Enhancement Skipped";
      $("llmExecSummary").textContent = "";
      $("llmNotesWrap").classList.add("hidden");
      $("llmRewriteWrap").classList.add("hidden");
      $("llmErrorNote").textContent = llm.error;
      $("llmErrorNote").classList.remove("hidden");
    } else {
      llmCard.classList.add("hidden");
    }

    renderFilterButtons();
    renderFindings();
    renderHighlightedPreview(scan);
  }

  function renderFilterButtons() {
    document.querySelectorAll("#severityFilter .filter-pill").forEach((pill) => {
      pill.classList.toggle("active", pill.dataset.sev === state.severityFilter);
    });
  }

  function renderFindings() {
    const scan = state.currentScan;
    if (!scan) return;
    const list = $("findingsList");
    const filtered = state.severityFilter === "all"
      ? scan.findings
      : scan.findings.filter((f) => f.severity === state.severityFilter);

    $("findingsCountPill").textContent = filtered.length;

    if (!filtered.length) {
      list.innerHTML = `<div class="hint" style="padding:18px 4px;">${
        scan.findings.length === 0
          ? "Great news! No manipulative dark patterns were detected in this content."
          : "No findings match the selected severity filter."
      }</div>`;
      return;
    }

    list.innerHTML = filtered.map((f) => `
      <article class="finding-card sev-${escapeHtml(f.severity)}" id="finding-${escapeHtml(f.id)}">
        <div class="finding-head">
          <span class="finding-title">${escapeHtml(f.category_name)}</span>
          <div class="finding-badges">
            <span class="sev-badge ${escapeHtml(f.severity)}">${escapeHtml(f.severity)}</span>
            <span class="reg-tag">${Math.round(f.confidence * 100)}% conf</span>
            <span class="reg-tag">${escapeHtml(f.source.toUpperCase())}</span>
          </div>
        </div>
        <div class="finding-match">${escapeHtml(f.matched_text)}</div>
        <p class="finding-desc">${escapeHtml(f.explanation)}</p>
        <div class="finding-rewrite"><strong>Ethical alternative:</strong> ${escapeHtml(f.ethical_rewrite)}</div>
        <div class="finding-regs">
          ${(f.regulations || []).map((r) => `<span class="reg-tag">${escapeHtml(r)}</span>`).join("")}
        </div>
      </article>
    `).join("");
  }

  function renderHighlightedPreview(scan) {
    const mount = $("highlightedPreview");
    $("previewStats").textContent = `${scan.word_count.toLocaleString()} words · ${scan.analyzed_chars.toLocaleString()} chars`;
    const text = scan.raw_excerpt || scan.snippet_preview || "";
    if (!text) {
      mount.textContent = "No text preview available.";
      return;
    }

    const spans = (scan.findings || [])
      .filter((f) => f.source === "text" && Number.isInteger(f.start) && Number.isInteger(f.end) && f.end <= text.length && f.start < f.end)
      .sort((a, b) => a.start - b.start);

    let cursor = 0;
    let html = "";
    for (const f of spans) {
      if (f.start < cursor) continue;
      html += escapeHtml(text.slice(cursor, f.start));
      html += `<mark class="hl-mark hl-${escapeHtml(f.severity)}" data-target="${escapeHtml(f.id)}" title="${escapeHtml(f.category_name)}">${escapeHtml(text.slice(f.start, f.end))}</mark>`;
      cursor = f.end;
    }
    html += escapeHtml(text.slice(cursor));
    mount.innerHTML = html;

    mount.querySelectorAll(".hl-mark").forEach((m) => {
      m.addEventListener("click", () => {
        const card = document.getElementById(`finding-${m.dataset.target}`);
        if (card) {
          card.scrollIntoView({ behavior: "smooth", block: "center" });
          card.style.boxShadow = "0 0 0 2px #38bdf8";
          setTimeout(() => (card.style.boxShadow = ""), 1200);
        }
      });
    });
  }

  function generateMarkdown(scan) {
    const lines = [
      `# DarkGuard AI Audit Report — ${scan.title}`,
      "",
      `- **Score:** ${scan.risk_score}/100 (Grade ${scan.risk_grade} — ${scan.risk_label})`,
      `- **Source:** ${scan.source_type}${scan.target ? ` (${scan.target})` : ""}`,
      `- **Findings:** ${scan.total_findings}`,
      `- **Engine:** ${scan.engine_mode}`,
      ""
    ];
    if (!scan.findings.length) {
      lines.push("No dark patterns detected.");
    } else {
      scan.findings.forEach((f, i) => {
        lines.push(`### ${i + 1}. ${f.category_name} (${f.severity.toUpperCase()})`);
        lines.push(`- **Matched:** \`${f.matched_text}\``);
        lines.push(`- **Issue:** ${f.explanation}`);
        lines.push(`- **Ethical Rewrite:** ${f.ethical_rewrite}`);
        lines.push("");
      });
    }
    return lines.join("\n");
  }

  function downloadFile(filename, content, mime) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function exportReport(format) {
    const scan = state.currentScan;
    if (!scan) return;
    if (window.DarkGuardAPI.isOnline() && !scan.scan_id.startsWith("loc_")) {
      window.open(window.DarkGuardAPI.exportUrl(scan.scan_id, format), "_blank");
      return;
    }
    if (format === "json") {
      downloadFile(`${scan.scan_id}.json`, JSON.stringify(scan, null, 2), "application/json");
    } else if (format === "csv") {
      const header = "category,severity,confidence,source,matched_text,explanation,ethical_rewrite\n";
      const rows = scan.findings.map((f) =>
        [f.category_name, f.severity, f.confidence, f.source, f.matched_text, f.explanation, f.ethical_rewrite]
          .map((v) => `"${String(v).replace(/"/g, '""')}"`).join(",")
      ).join("\n");
      downloadFile(`${scan.scan_id}.csv`, header + rows, "text/csv");
    } else {
      downloadFile(`${scan.scan_id}.md`, generateMarkdown(scan), "text/markdown");
    }
    showToast(`Exported ${format.toUpperCase()} report`);
  }

  // History View
  async function loadHistoryView() {
    try {
      const [stats, rows] = await Promise.all([
        window.DarkGuardAPI.getStats(),
        window.DarkGuardAPI.getHistory()
      ]);
      state.historyRows = rows;

      $("statTotalScans").textContent = stats.total_scans;
      $("statAvgRisk").textContent = Number(stats.average_risk_score).toFixed(1);
      $("statTotalFindings").textContent = stats.total_findings;
      $("statHighRisk").textContent = stats.high_risk_scans;

      const gradeColors = { A: "#10b981", B: "#38bdf8", C: "#f59e0b", D: "#f97316", F: "#ef4444" };
      window.DarkGuardCharts.renderBars(
        $("gradeChartMount"),
        ["A", "B", "C", "D", "F"].map((g) => ({
          label: `Grade ${g}`,
          value: stats.grade_distribution[g] || 0,
          color: gradeColors[g]
        })),
        "No scans recorded yet."
      );

      window.DarkGuardCharts.renderBars(
        $("topCatsChartMount"),
        (stats.top_categories || []).map((c) => ({
          label: c.category_name,
          value: c.count,
          color: "#818cf8"
        })),
        "No dark pattern statistics yet."
      );

      renderHistoryTable();
    } catch (err) {
      showToast(err.message || "Failed to load history");
    }
  }

  function renderHistoryTable() {
    const query = ($("historySearch").value || "").trim().toLowerCase();
    const tbody = $("historyTableBody");
    const rows = state.historyRows.filter((r) =>
      !query ||
      (r.title || "").toLowerCase().includes(query) ||
      (r.target || "").toLowerCase().includes(query)
    );

    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="7" class="empty-cell">No matching scans found.</td></tr>`;
      return;
    }

    tbody.innerHTML = rows.map((r) => {
      const when = new Date(r.created_at).toLocaleString();
      return `
        <tr>
          <td><strong>${escapeHtml(r.title)}</strong>${r.target ? `<div class="hint">${escapeHtml(r.target)}</div>` : ""}</td>
          <td><span class="reg-tag">${escapeHtml(r.source_type.toUpperCase())}</span></td>
          <td><strong>${r.risk_score}</strong>/100</td>
          <td><span class="grade-badge grade-${escapeHtml(r.risk_grade)}">${escapeHtml(r.risk_grade)}</span></td>
          <td>${r.total_findings}</td>
          <td class="hint">${escapeHtml(when)}</td>
          <td class="align-right">
            <button class="text-btn" data-open="${escapeHtml(r.scan_id)}">Open</button>
            &nbsp;·&nbsp;
            <button class="text-btn" style="color:#f87171;" data-del="${escapeHtml(r.scan_id)}">Delete</button>
          </td>
        </tr>
      `;
    }).join("");

    tbody.querySelectorAll("[data-open]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const scan = await window.DarkGuardAPI.getScan(btn.dataset.open);
        if (scan) {
          state.currentScan = scan;
          state.severityFilter = "all";
          renderReport(scan);
          switchView("scanner");
        }
      });
    });

    tbody.querySelectorAll("[data-del]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await window.DarkGuardAPI.deleteScan(btn.dataset.del);
        showToast("Scan deleted");
        loadHistoryView();
      });
    });
  }

  // Taxonomy View
  async function loadTaxonomyView() {
    if (!state.taxonomy.length) {
      state.taxonomy = await window.DarkGuardAPI.getTaxonomy();
    }
    renderTaxonomyGrid();
  }

  function renderTaxonomyGrid() {
    const q = ($("taxonomySearch").value || "").trim().toLowerCase();
    const items = state.taxonomy.filter((c) =>
      !q ||
      c.name.toLowerCase().includes(q) ||
      c.short_description.toLowerCase().includes(q) ||
      (c.regulations || []).some((r) => r.toLowerCase().includes(q))
    );

    $("taxonomyGrid").innerHTML = items.map((c) => `
      <article class="card tax-card">
        <div class="tax-head">
          <h3>${escapeHtml(c.name)}</h3>
          <span class="sev-badge ${escapeHtml(c.default_severity)}">${escapeHtml(c.default_severity)}</span>
        </div>
        <p class="tax-desc">${escapeHtml(c.short_description)}</p>
        <div class="tax-meta"><strong>Lever:</strong> ${escapeHtml(c.psychological_lever)}</div>
        ${(c.examples && c.examples[0]) ? `<div class="tax-example">"${escapeHtml(c.examples[0])}"</div>` : ""}
        <div class="finding-regs">
          ${(c.regulations || []).map((r) => `<span class="reg-tag">${escapeHtml(r)}</span>`).join("")}
        </div>
        <div class="tax-alt"><strong>Ethical fix:</strong> ${escapeHtml(c.ethical_alternative)}</div>
      </article>
    `).join("");
  }

  // Settings Modal
  function openSettings() {
    const s = window.DarkGuardAPI.getSettings();
    $("apiBaseInput").value = s.apiBase || "";
    $("llmProviderSelect").value = s.llmProvider || "auto";
    $("llmKeyInput").value = s.llmApiKey || "";
    $("settingsModal").classList.remove("hidden");
  }

  function closeSettings() {
    $("settingsModal").classList.add("hidden");
  }

  function bindEvents() {
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.addEventListener("click", () => switchView(btn.dataset.view));
    });
    $("brandHome").addEventListener("click", (e) => {
      e.preventDefault();
      switchView("scanner");
    });

    document.querySelectorAll(".source-tab").forEach((btn) => {
      btn.addEventListener("click", () => switchSource(btn.dataset.source));
    });

    document.querySelectorAll(".sample-pill").forEach((pill) => {
      pill.addEventListener("click", () => {
        const sample = window.DARKGUARD_SAMPLES[pill.dataset.sample];
        if (!sample) return;
        switchSource(sample.sourceType);
        $("scanTitle").value = sample.title;
        $("contentInput").value = sample.content;
        updateCounters();
        showToast(`Loaded "${sample.title}"`);
      });
    });

    $("contentInput").addEventListener("input", updateCounters);
    $("contentInput").addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        runAnalysis();
      }
    });

    $("clearInputBtn").addEventListener("click", () => {
      $("scanTitle").value = "";
      $("contentInput").value = "";
      $("urlInput").value = "";
      updateCounters();
      showError("");
    });

    $("analyzeBtn").addEventListener("click", runAnalysis);

    document.querySelectorAll("#severityFilter .filter-pill").forEach((pill) => {
      pill.addEventListener("click", () => {
        state.severityFilter = pill.dataset.sev;
        renderFilterButtons();
        renderFindings();
      });
    });

    $("exportMdBtn").addEventListener("click", () => exportReport("markdown"));
    $("exportCsvBtn").addEventListener("click", () => exportReport("csv"));
    $("exportJsonBtn").addEventListener("click", () => exportReport("json"));
    $("copyReportBtn").addEventListener("click", async () => {
      if (!state.currentScan) return;
      await navigator.clipboard.writeText(generateMarkdown(state.currentScan));
      showToast("Markdown summary copied");
    });
    $("copyRewriteBtn").addEventListener("click", async () => {
      const txt = $("llmOverallRewrite").textContent;
      if (txt) {
        await navigator.clipboard.writeText(txt);
        showToast("Ethical rewrite copied");
      }
    });

    $("refreshHistoryBtn").addEventListener("click", loadHistoryView);
    $("clearHistoryBtn").addEventListener("click", async () => {
      if (!confirm("Clear all saved scan history?")) return;
      await window.DarkGuardAPI.clearHistory();
      showToast("History cleared");
      loadHistoryView();
    });
    $("historySearch").addEventListener("input", renderHistoryTable);
    $("taxonomySearch").addEventListener("input", renderTaxonomyGrid);

    $("openSettingsBtn").addEventListener("click", openSettings);
    $("closeSettingsBtn").addEventListener("click", closeSettings);
    $("settingsModal").addEventListener("click", (e) => {
      if (e.target === $("settingsModal")) closeSettings();
    });
    $("saveSettingsBtn").addEventListener("click", async () => {
      window.DarkGuardAPI.saveSettings({
        apiBase: $("apiBaseInput").value.trim(),
        llmProvider: $("llmProviderSelect").value,
        llmApiKey: $("llmKeyInput").value.trim()
      });
      closeSettings();
      await refreshConnection();
      showToast("Settings saved");
    });
    $("clearSettingsBtn").addEventListener("click", async () => {
      window.DarkGuardAPI.saveSettings({ apiBase: "", llmProvider: "auto", llmApiKey: "" });
      $("apiBaseInput").value = "";
      $("llmProviderSelect").value = "auto";
      $("llmKeyInput").value = "";
      await refreshConnection();
      showToast("Settings reset");
    });
  }

  async function init() {
    bindEvents();
    updateCounters();
    await refreshConnection();
  }

  document.addEventListener("DOMContentLoaded", init);
})();

/* Pure SVG charts for DarkGuard AI (zero external chart dependencies) */
window.DarkGuardCharts = {
  scoreColor(score) {
    if (score <= 20) return "#10b981";
    if (score <= 40) return "#38bdf8";
    if (score <= 60) return "#f59e0b";
    if (score <= 80) return "#f97316";
    return "#ef4444";
  },

  severityColor(sev) {
    return {
      critical: "#ef4444",
      high: "#f97316",
      medium: "#f59e0b",
      low: "#38bdf8"
    }[sev] || "#818cf8";
  },

  renderGauge(container, score, grade, label) {
    const color = this.scoreColor(score);
    const radius = 72;
    const circumference = Math.PI * radius; // semicircle length
    const clamped = Math.max(0, Math.min(100, Number(score) || 0));
    const offset = circumference * (1 - clamped / 100);

    container.innerHTML = `
      <svg viewBox="0 0 200 124" width="210" height="130" role="img" aria-label="Risk score ${clamped} out of 100, Grade ${grade}">
        <path
          d="M 28 100 A ${radius} ${radius} 0 0 1 172 100"
          fill="none"
          stroke="rgba(148,163,184,0.18)"
          stroke-width="14"
          stroke-linecap="round"
        />
        <path
          d="M 28 100 A ${radius} ${radius} 0 0 1 172 100"
          fill="none"
          stroke="${color}"
          stroke-width="14"
          stroke-linecap="round"
          stroke-dasharray="${circumference.toFixed(2)}"
          stroke-dashoffset="${offset.toFixed(2)}"
          style="transition: stroke-dashoffset 0.7s cubic-bezier(0.22,1,0.36,1), stroke 0.3s ease;"
        />
        <text x="100" y="83" text-anchor="middle" fill="#f8fafc" font-size="34" font-weight="800" font-family="Inter, Segoe UI, sans-serif">${clamped}</text>
        <text x="100" y="102" text-anchor="middle" fill="${color}" font-size="11.5" font-weight="700" letter-spacing="0.6" font-family="Inter, Segoe UI, sans-serif">GRADE ${grade}</text>
        <text x="100" y="118" text-anchor="middle" fill="#94a3b8" font-size="10.5" font-weight="500" font-family="Inter, Segoe UI, sans-serif">${escapeXml(label)}</text>
      </svg>
    `;
  },

  renderBars(container, items, emptyText = "No dark patterns detected.") {
    if (!items || !items.length) {
      container.innerHTML = `<div class="hint" style="padding:8px 0;">${escapeXml(emptyText)}</div>`;
      return;
    }
    const maxVal = Math.max(...items.map((x) => x.value), 1);
    container.innerHTML = items.map((item) => {
      const pct = Math.max(4, Math.round((item.value / maxVal) * 100));
      const color = item.color || "#38bdf8";
      return `
        <div class="bar-row">
          <div class="bar-meta">
            <span>${escapeXml(item.label)}</span>
            <strong style="color:${color}">${escapeXml(String(item.displayValue ?? item.value))}</strong>
          </div>
          <div class="bar-track">
            <div class="bar-fill" style="width:${pct}%; background:${color};"></div>
          </div>
        </div>
      `;
    }).join("");
  }
};

function escapeXml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

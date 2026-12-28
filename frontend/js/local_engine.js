/* Lightweight client-side DarkGuard AI engine for offline static previews */
(function () {
  const TAXONOMY = [
    {
      id: "false_urgency",
      name: "False Urgency",
      short_description: "Uses artificial countdowns or panic language to rush user decisions.",
      psychological_lever: "Scarcity & Fear of Missing Out (FOMO)",
      default_severity: "high",
      base_weight: 18,
      regulations: ["EU DSA Art. 25", "India CCPA 2023", "FTC Act Sec. 5"],
      ethical_alternative: "State only real, verifiable deadlines with clear timezone and terms.",
      examples: ["Hurry! Offer expires in 04:59 — act now!"]
    },
    {
      id: "fake_scarcity",
      name: "Fake Scarcity",
      short_description: "Claims exaggerated low stock or high demand to pressure purchases.",
      psychological_lever: "Loss Aversion & Social Pressure",
      default_severity: "high",
      base_weight: 17,
      regulations: ["India CCPA 2023", "EU UCPD", "FTC Act Sec. 5"],
      ethical_alternative: "Display accurate real-time inventory without dramatized alerts.",
      examples: ["Only 1 room left at this price!"]
    },
    {
      id: "confirmshaming",
      name: "Confirmshaming",
      short_description: "Guilts or shames users into opting in by mocking the decline choice.",
      psychological_lever: "Guilt & Social Embarrassment",
      default_severity: "medium",
      base_weight: 14,
      regulations: ["EU DSA Art. 25", "India CCPA 2023", "GDPR"],
      ethical_alternative: "Use neutral, respectful decline labels such as 'No, thanks'.",
      examples: ["No thanks, I hate saving money."]
    },
    {
      id: "forced_continuity",
      name: "Forced Continuity & Subscription Trap",
      short_description: "Silently converts free trials into paid plans or hides auto-renewal terms.",
      psychological_lever: "Inertia & Cognitive Load",
      default_severity: "critical",
      base_weight: 24,
      regulations: ["FTC Click-to-Cancel", "India CCPA 2023", "EU Consumer Rights Dir."],
      ethical_alternative: "Show billing date, recurring price, and send a reminder before charging.",
      examples: ["Free trial automatically renews at $49.99/mo unless canceled."]
    },
    {
      id: "hidden_costs",
      name: "Hidden Costs & Drip Pricing",
      short_description: "Reveals mandatory fees, handling charges, or surcharges late in checkout.",
      psychological_lever: "Sunk Cost Fallacy",
      default_severity: "high",
      base_weight: 20,
      regulations: ["FTC Junk Fees Rule", "India CCPA 2023", "EU CRD"],
      ethical_alternative: "Show total all-in pricing upfront before users enter checkout details.",
      examples: ["Additional mandatory service fee applies at final step."]
    },
    {
      id: "sneak_into_basket",
      name: "Sneak into Basket & Pre-Selected Add-ons",
      short_description: "Auto-checks optional extras, insurance, donations, or marketing consent.",
      psychological_lever: "Status Quo Bias",
      default_severity: "high",
      base_weight: 20,
      regulations: ["EU CRD Art. 22", "GDPR Art. 7", "India CCPA 2023"],
      ethical_alternative: "Leave all optional add-ons and marketing boxes unchecked by default.",
      examples: ["<input type='checkbox' checked> Add $14.99 protection plan"]
    },
    {
      id: "roach_motel",
      name: "Roach Motel & Cancellation Obstruction",
      short_description: "Makes signing up effortless while hiding or complicating cancellation.",
      psychological_lever: "Friction Asymmetry",
      default_severity: "critical",
      base_weight: 23,
      regulations: ["FTC Click-to-Cancel", "EU DSA Art. 25", "India CCPA 2023"],
      ethical_alternative: "Offer online self-serve cancellation with the same effort as signup.",
      examples: ["To cancel your membership, call our retention desk."]
    },
    {
      id: "nagging",
      name: "Nagging & Persistent Interruptions",
      short_description: "Repeatedly disrupts user flow with prompts to enable, upgrade, or share.",
      psychological_lever: "Decision Fatigue",
      default_severity: "low",
      base_weight: 9,
      regulations: ["EU DSA Art. 25", "India CCPA 2023"],
      ethical_alternative: "Respect a single dismissal and keep settings accessible in the menu.",
      examples: ["We'll remind you tomorrow!"]
    },
    {
      id: "trick_questions",
      name: "Trick Wording & Double Negatives",
      short_description: "Uses confusing phrasing or double negatives so users misread opt-in state.",
      psychological_lever: "Cognitive Misdirection",
      default_severity: "high",
      base_weight: 18,
      regulations: ["GDPR Art. 4(11)", "EU DSA Art. 25", "FTC Act Sec. 5"],
      ethical_alternative: "Write crisp, single-clause affirmative statements for every toggle.",
      examples: ["Uncheck this box if you do not wish to stop receiving partner emails."]
    },
    {
      id: "misdirection",
      name: "Visual Misdirection & Asymmetric Choices",
      short_description: "Emphasizes preferred consent buttons while obscuring or shrinking decline links.",
      psychological_lever: "Visual Salience Bias",
      default_severity: "medium",
      base_weight: 15,
      regulations: ["GDPR / EDPB Guidelines", "EU DSA Art. 25", "CPRA"],
      ethical_alternative: "Give Accept and Reject buttons equal visual weight, size, and contrast.",
      examples: ["Skip privacy settings and accept all cookies."]
    },
    {
      id: "social_proof_manipulation",
      name: "Manipulative Social Proof",
      short_description: "Displays unverified purchase popups or fabricated activity claims.",
      psychological_lever: "Bandwagon Effect",
      default_severity: "medium",
      base_weight: 13,
      regulations: ["India CCPA 2023", "FTC Endorsement Guides", "EU UCPD"],
      ethical_alternative: "Show only verified, dated reviews and authentic aggregate statistics.",
      examples: ["Someone in New York just bought this 2 minutes ago!"]
    },
    {
      id: "privacy_zuckering",
      name: "Privacy Zuckering & Bundled Consent",
      short_description: "Nudges or forces users into sharing more personal data than necessary.",
      psychological_lever: "Default Trust & Bundling",
      default_severity: "high",
      base_weight: 19,
      regulations: ["GDPR Art. 5 & 7", "CPRA", "India DPDP Act 2023"],
      ethical_alternative: "Separate essential functionality from optional data sharing.",
      examples: ["We share your personal data with 150+ third-party partners."]
    }
  ];

  const TAX_MAP = Object.fromEntries(TAXONOMY.map((c) => [c.id, c]));
  const SEV_ORDER = { critical: 4, high: 3, medium: 2, low: 1 };

  const RULES = [
    ["false_urgency", "high", 0.92, /\b(?:offer|deal|sale|discount|price|cart)\s+(?:expires?|ends?|vanishes?)\s+(?:in|within)\s+(?:\d{1,2}:\d{2}(?::\d{2})?|\d+\s*(?:seconds?|minutes?|hours?|days?))\b/gi, "Uses an aggressive countdown deadline to rush decisions.", "Display only real, verifiable expiration dates with timezone."],
    ["false_urgency", "medium", 0.80, /\b(?:hurry(?:\s+up)?|act\s+now|last\s+chance|don'?t\s+miss\s+out|time\s+is\s+running\s+out|before\s+it'?s\s+gone)\b/gi, "Urgency-inducing phrasing triggers FOMO.", "Replace panic cues with calm, factual offer timing."],
    ["fake_scarcity", "high", 0.89, /\bonly\s+\d+\s+(?:left|remaining|items?|rooms?|seats?|spots?|tickets?)\b/gi, "Low-stock alert manufactures loss aversion.", "Display accurate inventory neutrally."],
    ["fake_scarcity", "high", 0.87, /\b\d+\+?\s+(?:people|users|shoppers|customers|viewers)\s+(?:are\s+)?(?:viewing|looking\s+at|watching|booking)\b/gi, "Live viewer counters pressure immediate checkout.", "Remove unverified live-viewer widgets."],
    ["confirmshaming", "high", 0.95, /\bno(?:,?\s*thanks?)?[.,]?\s*i\s+(?:hate|don'?t\s+(?:like|want|care)|prefer\s+paying|want\s+to\s+miss)\b/gi, "Mocks or guilts users for declining an offer.", "Use neutral decline copy like 'No, thanks'."],
    ["confirmshaming", "medium", 0.90, /\b(?:prefer\s+paying\s+full\s+price|give\s+up\s+my\s+(?:discount|savings)|don'?t\s+want\s+to\s+save\s+money)\b/gi, "Frames opting out as foolish.", "Offer a respectful choice: 'Continue without offer'."],
    ["forced_continuity", "critical", 0.94, /\bfree\s+trial\b[\s\S]{0,110}\b(?:automatically\s+(?:renews?|bills?|charges?)|auto-?renews?)\b/gi, "Auto-converts a free trial into a paid subscription.", "Highlight billing date/amount and send a reminder prior to charging."],
    ["forced_continuity", "high", 0.85, /\bcredit\s+card\s+required\s+for\s+(?:your\s+)?free\s+trial\b/gi, "Collects payment details up front for a 'free' trial.", "Offer card-free trials or clarify exact charge date beside the button."],
    ["hidden_costs", "high", 0.91, /\b(?:additional|extra|mandatory)\s+(?:service|handling|processing|convenience|booking)\s+(?:fee|charge|surcharge)s?\b/gi, "Conceals mandatory fees until late checkout.", "Show all-in pricing upfront."],
    ["sneak_into_basket", "high", 0.91, /\b(?:automatically\s+added|we(?:'ve|\s+have)\s+added|pre-?selected)\b[\s\S]{0,80}\b(?:protection|insurance|warranty|donation|newsletter|add-?on)\b/gi, "Adds optional extras without explicit opt-in.", "Keep optional add-ons unchecked by default."],
    ["sneak_into_basket", "high", 0.89, /\bby\s+(?:continuing|signing\s+up|checking\s+out)[^.]{0,80}\b(?:promotional\s+(?:emails?|sms)|partner\s+offers?)\b/gi, "Bundles marketing consent into signup/checkout.", "Provide a separate unchecked opt-in toggle."],
    ["roach_motel", "critical", 0.95, /\b(?:to\s+cancel|cancel(?:l)?ations?\s+(?:must|require))[^.]{0,100}\b(?:call\s+(?:us|our|retention)|certified\s+mail|written\s+notice|in\s+person)\b/gi, "Creates high friction to cancel compared to signup.", "Provide self-serve online cancellation in 1–2 clicks."],
    ["roach_motel", "critical", 0.94, /\b(?:cannot|can'?t)\s+(?:be\s+)?cancel(?:l)?ed\s+online\b/gi, "Explicitly blocks online cancellation.", "Support cancellation through the same online channel."],
    ["roach_motel", "high", 0.89, /\b(?:30|60|90)\s*days?\s+(?:prior\s+)?(?:written\s+)?notice\s+(?:required\s+)?to\s+cancel\b/gi, "Long advance notice window traps subscribers.", "Allow immediate cancellation effective at period end."],
    ["trick_questions", "high", 0.95, /\b(?:uncheck|deselect)\s+(?:this\s+box\s+)?if\s+you\s+(?:do\s+not|don'?t)\s+(?:wish|want)\s+to\s+stop\b/gi, "Inverted double-negative obscures consent state.", "Use direct affirmative language."],
    ["misdirection", "medium", 0.83, /\b(?:skip\s+(?:privacy\s+)?settings|accept\s+all(?:\s+cookies)?\s+for\s+the\s+best\s+experience)\b/gi, "Nudges users toward maximum consent.", "Give Accept and Reject equal visual prominence."],
    ["social_proof_manipulation", "medium", 0.86, /\bsomeone\s+(?:in\s+[a-z\s]+)?(?:just\s+)?(?:bought|purchased|booked)\s+(?:this\s+)?\d+\s*(?:min(?:ute)?s?|sec(?:ond)?s?|hours?)\s+ago\b/gi, "Unverified real-time purchase toast notification.", "Replace synthetic popups with verified reviews."],
    ["privacy_zuckering", "high", 0.92, /\bshare\s+(?:your\s+)?(?:personal\s+)?data\s+with\s+(?:over\s+)?\d{2,}\+?\s*(?:trusted\s+)?(?:third[- ]party\s+)?partners?\b/gi, "Broad third-party data sharing without granular consent.", "Default to minimal data collection with itemized toggles."],
    ["nagging", "low", 0.82, /\bwe'?ll\s+remind\s+you\s+(?:later|tomorrow|again)\b/gi, "Repeatedly re-prompts after dismissal.", "Respect dismissal permanently."]
  ];

  const HISTORY_KEY = "darkguard_local_history_v1";

  function analyze(content, sourceType, title) {
    let text = content;
    let domFindings = [];
    let domChecks = 0;

    if (sourceType === "html") {
      const parser = new DOMParser();
      const doc = parser.parseFromString(content, "text/html");
      domChecks = 3;

      doc.querySelectorAll('input[type="checkbox"][checked]').forEach((inp) => {
        const label = inp.closest("label")?.textContent?.trim() || inp.getAttribute("name") || "checkbox";
        if (/(newsletter|marketing|insurance|protection|warranty|donation|sms|offer|data)/i.test(label)) {
          domFindings.push(makeFinding("sneak_into_basket", "high", 0.93, `Pre-checked checkbox: ${label}`, "Optional add-on or consent box is pre-checked in HTML.", "Remove the checked attribute.", "dom"));
        }
      });

      doc.querySelectorAll("[style]").forEach((el) => {
        const st = el.getAttribute("style") || "";
        const txt = (el.textContent || "").trim();
        const fs = st.match(/font-size\s*:\s*([0-9.]+)\s*px/i);
        const op = st.match(/opacity\s*:\s*(0?\.\d+)/i);
        if (txt.length >= 12 && ((fs && parseFloat(fs[1]) <= 9.5) || (op && parseFloat(op[1]) < 0.45))) {
          domFindings.push(makeFinding("misdirection", "high", 0.86, `Obscured text: ${txt.slice(0, 110)}`, "Inline CSS reduces font size or opacity on a disclosure/control.", "Use legible text (>=13px) and WCAG AA contrast.", "dom"));
        }
      });

      doc.querySelectorAll("[class*='countdown'], [class*='timer'], [id*='timer']").forEach((el) => {
        domFindings.push(makeFinding("false_urgency", "medium", 0.77, `Countdown widget: ${(el.textContent || el.id).trim().slice(0, 90)}`, "DOM contains a countdown/timer element.", "Verify timers reflect genuine deadlines.", "dom"));
      });

      doc.querySelectorAll("script, style, noscript").forEach((el) => el.remove());
      text = (doc.body?.textContent || content).replace(/\n{3,}/g, "\n\n").trim();
    }

    const findings = [];
    const seen = [];

    for (const [catId, sev, conf, regex, explanation, rewrite] of RULES) {
      regex.lastIndex = 0;
      let m;
      while ((m = regex.exec(text)) !== null) {
        const start = m.index;
        const end = start + m[0].length;
        if (seen.some((s) => s[2] === catId && !(end <= s[0] || start >= s[1]))) continue;
        seen.push([start, end, catId]);
        const f = makeFinding(catId, sev, conf, m[0].replace(/\s+/g, " ").trim(), explanation, rewrite, "text");
        f.start = start;
        f.end = end;
        findings.push(f);
      }
    }

    const all = findings.concat(domFindings);
    all.sort((a, b) => (SEV_ORDER[b.severity] - SEV_ORDER[a.severity]) || (b.confidence - a.confidence));

    const { score, grade, label, counts, breakdown } = scoreFindings(all);
    const result = {
      scan_id: "loc_" + Math.random().toString(36).slice(2, 12),
      title: (title || "").trim() || text.split("\n").find((l) => l.trim())?.slice(0, 64) || "Local Audit",
      source_type: sourceType,
      target: null,
      created_at: new Date().toISOString(),
      risk_score: score,
      risk_grade: grade,
      risk_label: label,
      total_findings: all.length,
      severity_counts: counts,
      category_breakdown: breakdown,
      findings: all,
      word_count: text.trim() ? text.trim().split(/\s+/).length : 0,
      analyzed_chars: text.length,
      dom_checks_run: domChecks,
      engine_mode: "local-browser",
      llm_summary: { used: false },
      snippet_preview: text.slice(0, 400),
      raw_excerpt: text.slice(0, 12000)
    };

    saveLocalScan(result);
    return result;
  }

  function makeFinding(catId, sev, conf, matched, explanation, rewrite, source) {
    const cat = TAX_MAP[catId];
    return {
      id: "lf_" + Math.random().toString(36).slice(2, 9),
      category_id: catId,
      category_name: cat.name,
      severity: sev,
      confidence: conf,
      matched_text: matched.slice(0, 260),
      context: matched.slice(0, 260),
      start: null,
      end: null,
      source,
      explanation,
      ethical_rewrite: rewrite,
      regulations: cat.regulations
    };
  }

  function scoreFindings(findings) {
    const counts = { critical: 0, high: 0, medium: 0, low: 0 };
    const grouped = {};
    for (const f of findings) {
      counts[f.severity] = (counts[f.severity] || 0) + 1;
      (grouped[f.category_id] = grouped[f.category_id] || []).push(f);
    }

    let raw = 0;
    const breakdown = [];
    for (const [catId, items] of Object.entries(grouped)) {
      const cat = TAX_MAP[catId];
      let cScore = 0;
      let maxSev = "low";
      items.forEach((item, idx) => {
        const mult = { critical: 1.25, high: 1.0, medium: 0.8, low: 0.55 }[item.severity];
        cScore += cat.base_weight * mult * item.confidence / (1 + 0.55 * idx);
        if (SEV_ORDER[item.severity] > SEV_ORDER[maxSev]) maxSev = item.severity;
      });
      const contrib = Math.round(Math.min(cScore, 36));
      raw += Math.min(cScore, 36);
      breakdown.push({
        category_id: catId,
        category_name: cat.name,
        count: items.length,
        severity: maxSev,
        score_contribution: contrib
      });
    }

    const numCats = Object.keys(grouped).length;
    if (numCats >= 3) raw += (numCats - 2) * 4.5;
    const score = Math.round(Math.min(100, raw));

    let grade = "A", label = "Clean / Transparent";
    if (score > 80) { grade = "F"; label = "Severe Dark Patterns"; }
    else if (score > 60) { grade = "D"; label = "High Risk"; }
    else if (score > 40) { grade = "C"; label = "Moderate Manipulation"; }
    else if (score > 20) { grade = "B"; label = "Minor Concerns"; }
    else if (score > 0) { grade = "A"; label = "Low Risk"; }

    breakdown.sort((a, b) => b.score_contribution - a.score_contribution);
    return { score, grade, label, counts, breakdown };
  }

  function loadAll() {
    try { return JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]"); }
    catch { return []; }
  }

  function saveLocalScan(scan) {
    const items = loadAll().filter((x) => x.scan_id !== scan.scan_id);
    items.unshift(scan);
    try { localStorage.setItem(HISTORY_KEY, JSON.stringify(items.slice(0, 40))); } catch {}
  }

  function getStats() {
    const scans = loadAll();
    const dist = { A: 0, B: 0, C: 0, D: 0, F: 0 };
    const cats = {};
    let sum = 0, findings = 0, high = 0;
    for (const s of scans) {
      sum += s.risk_score;
      findings += s.total_findings;
      if (s.risk_score >= 61) high += 1;
      if (dist[s.risk_grade] !== undefined) dist[s.risk_grade] += 1;
      for (const b of (s.category_breakdown || [])) {
        if (!cats[b.category_id]) cats[b.category_id] = { category_id: b.category_id, category_name: b.category_name, count: 0 };
        cats[b.category_id].count += b.count;
      }
    }
    return {
      total_scans: scans.length,
      average_risk_score: scans.length ? Math.round((sum / scans.length) * 10) / 10 : 0,
      total_findings: findings,
      high_risk_scans: high,
      grade_distribution: dist,
      top_categories: Object.values(cats).sort((a, b) => b.count - a.count).slice(0, 6)
    };
  }

  window.LocalDarkGuard = {
    taxonomy: TAXONOMY,
    analyze,
    listHistory: () => loadAll().map(({ findings, raw_excerpt, category_breakdown, ...rest }) => rest),
    getScan: (id) => loadAll().find((x) => x.scan_id === id) || null,
    deleteScan: (id) => {
      const next = loadAll().filter((x) => x.scan_id !== id);
      localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
      return true;
    },
    clearAll: () => localStorage.removeItem(HISTORY_KEY),
    getStats
  };
})();

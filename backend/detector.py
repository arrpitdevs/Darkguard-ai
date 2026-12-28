"""Core heuristic & weighted-scoring Dark Pattern AI detection engine."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from backend.schemas import CategoryBreakdown, Finding, SeverityLevel
from backend.taxonomy import TAXONOMY

SEVERITY_ORDER: dict[str, int] = {"critical": 4, "high": 3, "medium": 2, "low": 1}


@dataclass(frozen=True)
class DetectionRule:
    """Weighted regex detection rule mapped to a taxonomy category."""

    id: str
    category_id: str
    pattern: re.Pattern[str]
    severity: SeverityLevel
    confidence: float
    explanation: str
    ethical_rewrite: str


def _c(expr: str) -> re.Pattern[str]:
    return re.compile(expr, re.IGNORECASE | re.MULTILINE)


RULES: list[DetectionRule] = [
    # --- False Urgency ---
    DetectionRule(
        id="urgency_countdown",
        category_id="false_urgency",
        pattern=_c(
            r"\b(?:offer|deal|sale|discount|price|cart|reservation|spot)\s+"
            r"(?:expires?|ends?|vanishes?|runs?\s+out|disappears?)\s+"
            r"(?:in|within)\s+(?:\d{1,2}:\d{2}(?::\d{2})?|\d+\s*(?:sec(?:ond)?s?|min(?:ute)?s?|hrs?|hours?|days?))\b"
        ),
        severity="high",
        confidence=0.92,
        explanation="Uses an aggressive countdown deadline to pressure users into converting before thinking critically.",
        ethical_rewrite="Only display countdowns tied to real, enforceable promotion end dates with a clear timezone.",
    ),
    DetectionRule(
        id="urgency_act_now",
        category_id="false_urgency",
        pattern=_c(
            r"\b(?:hurry(?:\s+up)?|act\s+now|last\s+chance|final\s+(?:call|hours?|warning)|"
            r"don'?t\s+miss\s+out|time\s+is\s+running\s+out|claim\s+before\s+it'?s\s+gone|"
            r"before\s+it'?s\s+too\s+late|instant\s+flash\s+sale)\b"
        ),
        severity="medium",
        confidence=0.80,
        explanation="Urgency-inducing phrasing triggers fear of missing out (FOMO) to shorten deliberation time.",
        ethical_rewrite="Replace panic cues with calm, factual information (e.g., 'Available at this price until June 30').",
    ),
    DetectionRule(
        id="urgency_timer_clock",
        category_id="false_urgency",
        pattern=_c(r"\b(?:0?\d:\d{2}:\d{2}|\d{2}:\d{2})\s*(?:left|remaining)\b"),
        severity="high",
        confidence=0.88,
        explanation="Inline countdown clock phrasing pressures immediate checkout and may reset artificially across sessions.",
        ethical_rewrite="Remove session-resetting timers; state actual offer validity plainly.",
    ),
    # --- Fake Scarcity ---
    DetectionRule(
        id="scarcity_low_stock",
        category_id="fake_scarcity",
        pattern=_c(
            r"\bonly\s+\d+\s+(?:left|remaining|items?|rooms?|seats?|tickets?|spots?|units?|available)"
            r"(?:\s+(?:in\s+stock|at\s+this\s+price))?\b"
        ),
        severity="high",
        confidence=0.89,
        explanation="Low-stock alert creates loss aversion and can mislead buyers when inventory is not truly limited.",
        ethical_rewrite="Show verified stock status neutrally (e.g., 'In stock — ships within 2 business days').",
    ),
    DetectionRule(
        id="scarcity_high_demand",
        category_id="fake_scarcity",
        pattern=_c(
            r"\b\d+\+?\s+(?:people|users|shoppers|travelers|guests|customers|viewers)\s+"
            r"(?:are\s+)?(?:viewing|looking\s+at|watching|booking|have\s+this\s+in\s+(?:their\s+)?carts?)\b"
        ),
        severity="high",
        confidence=0.87,
        explanation="Live viewer counts manufacture competitive pressure and are frequently simulated or inflated.",
        ethical_rewrite="Avoid unverified live-viewer widgets; provide objective product specs and reviews.",
    ),
    DetectionRule(
        id="scarcity_almost_gone",
        category_id="fake_scarcity",
        pattern=_c(
            r"\b(?:almost\s+(?:gone|sold\s+out)|selling\s+fast|likely\s+to\s+sell\s+out|"
            r"high\s+demand|rare\s+find|low\s+availability|going\s+fast)\b"
        ),
        severity="medium",
        confidence=0.76,
        explanation="Vague scarcity badge nudges purchases without verifiable stock data.",
        ethical_rewrite="Replace ambiguous badges with factual inventory or shipping lead times.",
    ),
    # --- Confirmshaming ---
    DetectionRule(
        id="confirmshaming_no_thanks",
        category_id="confirmshaming",
        pattern=_c(
            r"\bno(?:,?\s*thanks?)?[.,]?\s*i\s+"
            r"(?:hate|don'?t\s+(?:like|want|care\s+about)|prefer\s+(?:paying|to\s+pay|losing|missing)|"
            r"want\s+to\s+(?:pay\s+more|lose|miss\s+out|stay\s+(?:behind|broke|uninformed|unprotected))|"
            r"enjoy\s+(?:paying|missing|wasting)|am\s+fine\s+(?:paying|missing|losing))\b"
        ),
        severity="high",
        confidence=0.95,
        explanation="Classic confirmshaming mocks or guilts the user for declining an offer or newsletter.",
        ethical_rewrite="Use a neutral decline label such as 'No, thanks' or 'Continue without offer'.",
    ),
    DetectionRule(
        id="confirmshaming_full_price",
        category_id="confirmshaming",
        pattern=_c(
            r"\b(?:i\s+prefer\s+full\s+price|pay\s+full\s+price\s+instead|"
            r"give\s+up\s+my\s+(?:discount|savings|protection|reward)|"
            r"i\s+don'?t\s+want\s+to\s+save\s+money|"
            r"i\s+like\s+wasting\s+money|"
            r"no,?\s*i'?ll\s+risk\s+it)\b"
        ),
        severity="medium",
        confidence=0.90,
        explanation="Frames a rational opt-out as foolish, careless, or financially irresponsible.",
        ethical_rewrite="Offer a respectful choice: 'Decline discount' or 'Skip protection plan'.",
    ),
    # --- Forced Continuity ---
    DetectionRule(
        id="continuity_auto_renew",
        category_id="forced_continuity",
        pattern=_c(
            r"\b(?:free\s+trial|intro(?:ductory)?\s+offer|trial\s+period)\b.{0,120}"
            r"\b(?:automatically\s+(?:renews?|bills?|charges?|converts?)|auto-?renews?|"
            r"billed\s+(?:monthly|annually|yearly)|charged\s+automatically)\b"
        ),
        severity="critical",
        confidence=0.94,
        explanation="Converts a free trial into a recurring paid subscription automatically, trapping inattentive users.",
        ethical_rewrite="Require explicit opt-in before billing, or display the renewal date/amount prominently and send a reminder.",
    ),
    DetectionRule(
        id="continuity_cancel_window",
        category_id="forced_continuity",
        pattern=_c(
            r"\b(?:auto-?renew(?:s|al|ing)?|renews?\s+automatically|subscription\s+continues)\b.{0,100}"
            r"\b(?:unless\s+cancel(?:l)?ed|until\s+you\s+cancel|non-?refundable)\b"
        ),
        severity="high",
        confidence=0.88,
        explanation="Auto-renewal coupled with strict cancellation windows or non-refundable billing increases trap risk.",
        ethical_rewrite="Allow one-click cancellation anytime with clear pro-rated refund terms.",
    ),
    DetectionRule(
        id="continuity_card_required",
        category_id="forced_continuity",
        pattern=_c(
            r"\b(?:credit\s+card\s+required\s+for\s+(?:your\s+)?free\s+trial|"
            r"no\s+commitment[^.]{0,60}charged\s+\$?\d+)\b"
        ),
        severity="high",
        confidence=0.85,
        explanation="Requests payment details for a 'free' trial alongside automatic billing language.",
        ethical_rewrite="Offer card-free trials when possible, or clearly highlight exact charge date and amount beside the CTA.",
    ),
    # --- Hidden Costs ---
    DetectionRule(
        id="hidden_fees_checkout",
        category_id="hidden_costs",
        pattern=_c(
            r"\b(?:additional|extra|mandatory)\s+"
            r"(?:service|handling|processing|convenience|booking|admin(?:istrative)?|resort|delivery)\s+"
            r"(?:fee|charge|surcharge)s?\s+(?:may\s+|will\s+)?(?:apply|be\s+added)\b"
        ),
        severity="high",
        confidence=0.91,
        explanation="Drip pricing conceals mandatory fees until late in the checkout funnel.",
        ethical_rewrite="Include all mandatory fees in the headline price from the very first screen.",
    ),
    DetectionRule(
        id="hidden_excludes_charges",
        category_id="hidden_costs",
        pattern=_c(
            r"\b(?:prices?\s+(?:exclude|do\s+not\s+include)|plus\s+applicable)\s+"
            r"(?:handling|service|processing|convenience|booking|platform|surcharge|delivery)\b"
        ),
        severity="high",
        confidence=0.86,
        explanation="Advertised headline price omits unavoidable charges, distorting price comparisons.",
        ethical_rewrite="Display itemized total price upfront (base price + mandatory fees + estimated taxes).",
    ),
    # --- Sneak into Basket ---
    DetectionRule(
        id="sneak_preselected",
        category_id="sneak_into_basket",
        pattern=_c(
            r"\b(?:automatically\s+added|we(?:'ve|\s+have)\s+added|pre-?selected\s+for\s+(?:your\s+)?convenience|"
            r"included\s+by\s+default)\b.{0,80}"
            r"\b(?:protection|insurance|warranty|coverage|donation|tip|newsletter|marketing|sms|add-?on|plan)\b"
        ),
        severity="high",
        confidence=0.91,
        explanation="Adds optional extras or paid protection plans into the cart without explicit opt-in.",
        ethical_rewrite="Keep optional add-ons unselected by default and ask clearly before adding them.",
    ),
    DetectionRule(
        id="sneak_implied_marketing",
        category_id="sneak_into_basket",
        pattern=_c(
            r"\bby\s+(?:continuing|clicking|signing\s+up|registering|checking\s+out|creating\s+an\s+account)[^.]{0,80}"
            r"\b(?:promotional\s+(?:emails?|sms|texts?|offers?)|marketing\s+(?:emails?|messages?)|partner\s+offers?)\b"
        ),
        severity="high",
        confidence=0.89,
        explanation="Bundles unsolicited marketing consent into account signup or checkout instead of offering a separate toggle.",
        ethical_rewrite="Provide a separate, unchecked checkbox strictly for optional marketing communications.",
    ),
    # --- Roach Motel ---
    DetectionRule(
        id="roach_call_to_cancel",
        category_id="roach_motel",
        pattern=_c(
            r"\b(?:to\s+cancel|cancel(?:l)?ations?\s+(?:must|require|can\s+only))[^.]{0,100}"
            r"\b(?:call\s+(?:us|our|customer|support|retention)|phone\s+only|speak\s+(?:with|to)\s+an?\s+(?:agent|representative)|"
            r"certified\s+mail|written\s+notice|in\s+person|fax)\b"
        ),
        severity="critical",
        confidence=0.95,
        explanation="Forces users into high-friction phone calls, mail, or retention agents to cancel what was easy to join online.",
        ethical_rewrite="Provide a self-service online cancellation button reachable in two clicks or fewer.",
    ),
    DetectionRule(
        id="roach_notice_barrier",
        category_id="roach_motel",
        pattern=_c(
            r"\b(?:30|60|90)\s*days?\s+(?:prior\s+)?(?:written\s+)?notice\s+(?:required\s+)?to\s+cancel\b"
        ),
        severity="high",
        confidence=0.89,
        explanation="Long advance notice windows create unnecessary friction to leave a subscription.",
        ethical_rewrite="Allow immediate cancellation effective at the end of the current billing cycle.",
    ),
    DetectionRule(
        id="roach_no_online_cancel",
        category_id="roach_motel",
        pattern=_c(
            r"\b(?:cannot|can'?t|unable\s+to)\s+(?:be\s+)?cancel(?:l)?(?:ed)?\s+(?:online|via\s+(?:email|the\s+app|website))\b"
        ),
        severity="critical",
        confidence=0.94,
        explanation="Explicitly blocks online cancellation, violating modern Click-to-Cancel symmetry principles.",
        ethical_rewrite="Support cancellation in the exact same channel used to sign up.",
    ),
    # --- Nagging ---
    DetectionRule(
        id="nagging_remind_later",
        category_id="nagging",
        pattern=_c(
            r"\b(?:we'?ll\s+remind\s+you\s+(?:later|tomorrow|again)|ask\s+me\s+(?:later|tomorrow)|"
            r"are\s+you\s+sure\s+you\s+don'?t\s+want\s+(?:notifications?|updates?|to\s+upgrade|rewards?)|"
            r"not\s+now,?\s*remind\s+me)\b"
        ),
        severity="low",
        confidence=0.82,
        explanation="Repeatedly re-prompts users after they decline, exploiting decision fatigue.",
        ethical_rewrite="Offer a permanent 'No thanks, don't ask again' option and keep toggles in Settings.",
    ),
    DetectionRule(
        id="nagging_turn_on_push",
        category_id="nagging",
        pattern=_c(
            r"\b(?:turn\s+on|enable)\s+(?:push\s+)?(?:notifications?|location\s+tracking|cookies?)\s+"
            r"(?:now\s+)?to\s+(?:unlock|keep|avoid\s+missing)\b"
        ),
        severity="medium",
        confidence=0.79,
        explanation="Pressures users to grant broad device or tracking permissions for marginal perks.",
        ethical_rewrite="Request permissions only when a user actively invokes a feature that requires them.",
    ),
    # --- Trick Questions ---
    DetectionRule(
        id="trick_double_negative",
        category_id="trick_questions",
        pattern=_c(
            r"\b(?:uncheck|deselect|untick)\s+(?:this\s+box\s+)?if\s+you\s+(?:do\s+not|don'?t)\s+"
            r"(?:wish|want)\s+to\s+(?:stop\s+)?(?:receiving|receive|opt\s+out|unsubscribe)\b"
        ),
        severity="high",
        confidence=0.95,
        explanation="Inverted double-negative wording confuses users into selecting the opposite of their intent.",
        ethical_rewrite="Use simple affirmative wording: 'Send me occasional product updates' (unchecked by default).",
    ),
    DetectionRule(
        id="trick_opt_out_negation",
        category_id="trick_questions",
        pattern=_c(
            r"\b(?:do\s+not|don'?t)\s+(?:opt\s+out|unsubscribe|exclude\s+me|stop\s+sharing)\b"
        ),
        severity="high",
        confidence=0.90,
        explanation="Double-negative opt-out language obscures consent state and increases accidental enrollment.",
        ethical_rewrite="Phrase toggles directly: 'Allow personalized recommendations' with clear ON/OFF state.",
    ),
    # --- Misdirection ---
    DetectionRule(
        id="misdirection_accept_all",
        category_id="misdirection",
        pattern=_c(
            r"\b(?:skip\s+(?:privacy\s+)?settings|accept\s+all(?:\s+cookies)?\s+for\s+the\s+best\s+experience|"
            r"recommended\s*[:\-]?\s*accept\s+all)\b"
        ),
        severity="medium",
        confidence=0.83,
        explanation="Biases users toward maximum consent by labeling 'Accept All' as recommended while burying controls.",
        ethical_rewrite="Present 'Accept All', 'Reject Non-Essential', and 'Manage Preferences' with equal prominence.",
    ),
    # --- Social Proof Manipulation ---
    DetectionRule(
        id="social_proof_recent_buyer",
        category_id="social_proof_manipulation",
        pattern=_c(
            r"\b(?:someone|a\s+customer|a\s+user|[A-Z][a-z]+\s+from\s+[A-Za-z\s]+)\s+"
            r"(?:in\s+[A-Za-z\s]+\s+)?(?:just\s+)?(?:bought|purchased|signed\s+up|upgraded|booked)\s+"
            r"(?:this\s+)?(?:\d+\s*(?:sec(?:ond)?s?|min(?:ute)?s?|hours?)\s+ago|just\s+now)\b"
        ),
        severity="medium",
        confidence=0.86,
        explanation="Real-time purchase toast notifications are often synthetic and used to fabricate popularity.",
        ethical_rewrite="Replace live popup nudges with verified, timestamped customer reviews.",
    ),
    DetectionRule(
        id="social_proof_mass_bought",
        category_id="social_proof_manipulation",
        pattern=_c(
            r"\bover\s+[\d,]+\+?\s+(?:people|users|customers|shoppers)\s+"
            r"(?:bought|purchased|joined|claimed|ordered)\s+(?:this\s+)?(?:today|in\s+the\s+last\s+\d+\s+hours?|this\s+hour)\b"
        ),
        severity="medium",
        confidence=0.82,
        explanation="Unsubstantiated high-volume purchase counters trigger bandwagon pressure.",
        ethical_rewrite="Cite only auditable sales figures or omit synthetic activity counters.",
    ),
    # --- Privacy Zuckering ---
    DetectionRule(
        id="privacy_third_party_partners",
        category_id="privacy_zuckering",
        pattern=_c(
            r"\b(?:share|sell|disclose|transfer)\s+(?:your\s+)?(?:personal\s+)?(?:data|information)\s+"
            r"with\s+(?:over\s+)?(?:\d{2,}\+?|hundreds\s+of|our\s+trusted\s+third[- ]party)\s+partners?\b"
        ),
        severity="high",
        confidence=0.92,
        explanation="Nudges users into broad third-party data sharing without granular, itemized consent.",
        ethical_rewrite="Default to zero optional data sharing and list specific partners with individual toggles.",
    ),
    DetectionRule(
        id="privacy_bundled_consent",
        category_id="privacy_zuckering",
        pattern=_c(
            r"\bby\s+(?:using|browsing|visiting|accessing)\s+this\s+(?:site|website|app|platform)[^.]{0,90}"
            r"\byou\s+(?:agree|consent)\s+to\s+(?:all\s+)?(?:cookies|tracking|data\s+collection|targeted\s+ads?)\b"
        ),
        severity="high",
        confidence=0.90,
        explanation="Relies on passive 'browse-wrap' consent instead of explicit, freely given opt-in for tracking.",
        ethical_rewrite="Do not load non-essential trackers until the user explicitly clicks Accept.",
    ),
]


def _extract_context(text: str, start: int, end: int, radius: int = 75) -> str:
    ctx_start = max(0, start - radius)
    ctx_end = min(len(text), end + radius)
    snippet = re.sub(r"\s+", " ", text[ctx_start:ctx_end]).strip()
    if ctx_start > 0:
        snippet = "..." + snippet
    if ctx_end < len(text):
        snippet = snippet + "..."
    return snippet


def _is_negated_educational(text: str, start: int) -> bool:
    """Light guard to reduce false positives when text explicitly says 'avoid saying'."""
    window = text[max(0, start - 36) : start].lower()
    return any(
        cue in window
        for cue in ("avoid saying ", "example of a dark pattern:", "don't write ", "bad example:")
    )


def detect_text_patterns(text: str) -> list[Finding]:
    """Run all heuristic dark-pattern rules against plain text."""
    raw_matches: list[Finding] = []
    seen_spans: list[tuple[int, int, str]] = []

    for rule in RULES:
        cat = TAXONOMY[rule.category_id]
        for match in rule.pattern.finditer(text):
            start, end = match.span()
            if _is_negated_educational(text, start):
                continue

            # Deduplicate heavily overlapping matches in the same category
            overlaps = any(
                cat_id == rule.category_id and not (end <= s or start >= e)
                for s, e, cat_id in seen_spans
            )
            if overlaps:
                continue

            matched = re.sub(r"\s+", " ", match.group(0)).strip()
            seen_spans.append((start, end, rule.category_id))
            raw_matches.append(
                Finding(
                    id=f"f_{uuid.uuid4().hex[:8]}",
                    category_id=cat.id,
                    category_name=cat.name,
                    severity=rule.severity,
                    confidence=rule.confidence,
                    matched_text=matched[:260],
                    context=_extract_context(text, start, end),
                    start=start,
                    end=end,
                    source="text",
                    explanation=rule.explanation,
                    ethical_rewrite=rule.ethical_rewrite,
                    regulations=list(cat.regulations),
                )
            )

    raw_matches.sort(
        key=lambda f: (SEVERITY_ORDER.get(f.severity, 0), f.confidence, -(f.start or 0)),
        reverse=True,
    )
    return raw_matches


def score_findings(findings: list[Finding]) -> tuple[int, str, str, dict[str, int], list[CategoryBreakdown]]:
    """Compute a calibrated 0-100 risk score, grade, label, and category breakdown."""
    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    grouped: dict[str, list[Finding]] = {}

    for finding in findings:
        severity_counts[finding.severity] = severity_counts.get(finding.severity, 0) + 1
        grouped.setdefault(finding.category_id, []).append(finding)

    total_raw = 0.0
    breakdown: list[CategoryBreakdown] = []

    for cat_id, items in grouped.items():
        cat = TAXONOMY.get(cat_id)
        base = cat.base_weight if cat else 12
        cat_name = cat.name if cat else cat_id.replace("_", " ").title()

        # Diminishing returns per additional duplicate finding in the same category
        cat_score = 0.0
        max_sev: SeverityLevel = "low"
        for idx, item in enumerate(items):
            sev_multiplier = {"critical": 1.25, "high": 1.0, "medium": 0.8, "low": 0.55}[
                item.severity
            ]
            decay = 1.0 / (1.0 + 0.55 * idx)
            cat_score += base * sev_multiplier * item.confidence * decay
            if SEVERITY_ORDER[item.severity] > SEVERITY_ORDER[max_sev]:
                max_sev = item.severity

        capped_cat = round(min(cat_score, 36))
        total_raw += min(cat_score, 36)
        breakdown.append(
            CategoryBreakdown(
                category_id=cat_id,
                category_name=cat_name,
                count=len(items),
                severity=max_sev,
                score_contribution=capped_cat,
            )
        )

    # Small diversity penalty when multiple distinct manipulation tactics appear together
    if len(grouped) >= 3:
        total_raw += (len(grouped) - 2) * 4.5

    risk_score = int(round(min(100.0, total_raw)))

    if risk_score == 0:
        grade, label = "A", "Clean / Transparent"
    elif risk_score <= 20:
        grade, label = "A", "Low Risk"
    elif risk_score <= 40:
        grade, label = "B", "Minor Concerns"
    elif risk_score <= 60:
        grade, label = "C", "Moderate Manipulation"
    elif risk_score <= 80:
        grade, label = "D", "High Risk"
    else:
        grade, label = "F", "Severe Dark Patterns"

    breakdown.sort(key=lambda b: (b.score_contribution, b.count), reverse=True)
    return risk_score, grade, label, severity_counts, breakdown


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

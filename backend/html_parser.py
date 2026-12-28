"""HTML DOM & inline-CSS dark pattern analyzer built with BeautifulSoup."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass

from bs4 import BeautifulSoup, Tag

from backend.schemas import Finding
from backend.taxonomy import TAXONOMY


@dataclass
class HtmlAnalysisOutput:
    """Extracted visible text plus DOM-level dark pattern findings."""

    visible_text: str
    title: str | None
    dom_findings: list[Finding]
    checks_run: int


_MARKETING_OR_ADDON_RE = re.compile(
    r"\b(newsletter|promotional|marketing|offers?|partner|sms|text\s+messages|"
    r"insurance|protection|warranty|extended|coverage|donation|tip|add-?on|"
    r"priority\s+handling|auto-?renew|share\s+(?:my\s+)?data|personalized\s+ads?)\b",
    re.IGNORECASE,
)

_COUNTDOWN_ATTR_RE = re.compile(r"(countdown|timer|clock|urgency|expires?|flash[-_]?sale)", re.IGNORECASE)
_TINY_FONT_RE = re.compile(r"font-size\s*:\s*([0-9.]+)\s*(px|pt|em|rem)", re.IGNORECASE)
_OPACITY_RE = re.compile(r"opacity\s*:\s*(0(?:\.[0-9]+)?|1(?:\.0+)?)", re.IGNORECASE)
_ACCEPT_RE = re.compile(r"^\s*(accept\s+all|agree\s+to\s+all|allow\s+all|yes,?\s*i\s+accept)\s*$", re.IGNORECASE)
_REJECT_RE = re.compile(
    r"(reject\s+all|decline|manage\s+preferences|customize|cookie\s+settings|only\s+essential|necessary\s+only)",
    re.IGNORECASE,
)
_CANCEL_LOW_VIS_RE = re.compile(r"(cancel\s+(?:subscription|plan|membership)|unsubscribe|opt\s+out|close\s+account)", re.IGNORECASE)


def _label_text_for_input(soup: BeautifulSoup, inp: Tag) -> str:
    inp_id = inp.get("id")
    if inp_id:
        lbl = soup.find("label", attrs={"for": inp_id})
        if lbl:
            return lbl.get_text(" ", strip=True)
    parent = inp.parent
    if isinstance(parent, Tag):
        if parent.name == "label":
            return parent.get_text(" ", strip=True)
        return parent.get_text(" ", strip=True)[:220]
    return ""


def _parse_font_px(style: str) -> float | None:
    match = _TINY_FONT_RE.search(style)
    if not match:
        return None
    val = float(match.group(1))
    unit = match.group(2).lower()
    if unit == "px":
        return val
    if unit == "pt":
        return val * 1.333
    return val * 16.0


def _make_dom_finding(
    category_id: str,
    severity: str,
    confidence: float,
    matched_text: str,
    context: str,
    explanation: str,
    ethical_rewrite: str,
) -> Finding:
    cat = TAXONOMY[category_id]
    return Finding(
        id=f"d_{uuid.uuid4().hex[:8]}",
        category_id=cat.id,
        category_name=cat.name,
        severity=severity,  # type: ignore[arg-type]
        confidence=confidence,
        matched_text=matched_text[:260],
        context=context[:300],
        source="dom",
        explanation=explanation,
        ethical_rewrite=ethical_rewrite,
        regulations=list(cat.regulations),
    )


def analyze_html(raw_html: str) -> HtmlAnalysisOutput:
    """Parse HTML safely and detect DOM/style-level dark patterns."""
    soup = BeautifulSoup(raw_html, "html.parser")
    page_title = soup.title.get_text(strip=True) if soup.title else None
    dom_findings: list[Finding] = []
    checks_run = 0

    # 1. Pre-checked optional checkboxes (marketing / add-ons / data sharing)
    checks_run += 1
    for inp in soup.find_all("input", attrs={"type": re.compile(r"^checkbox$", re.I)}):
        if not inp.has_attr("checked"):
            continue
        label_text = _label_text_for_input(soup, inp)
        descriptor = " ".join(
            [
                label_text,
                str(inp.get("name", "")),
                str(inp.get("id", "")),
            ]
        )
        if _MARKETING_OR_ADDON_RE.search(descriptor):
            dom_findings.append(
                _make_dom_finding(
                    category_id="sneak_into_basket",
                    severity="high",
                    confidence=0.93,
                    matched_text=f"Pre-checked checkbox: {label_text or inp.get('name', 'checkbox')}",
                    context=str(inp)[:180] + (f" -> {label_text}" if label_text else ""),
                    explanation="Optional marketing, protection plan, or data-sharing checkbox is pre-selected in the HTML markup.",
                    ethical_rewrite="Remove the `checked` attribute so users must actively opt in.",
                )
            )

    # 2. Hidden / low-contrast inline CSS disclosures (tiny text or low opacity)
    checks_run += 1
    for el in soup.find_all(style=True):
        style = str(el.get("style", ""))
        text = el.get_text(" ", strip=True)
        if len(text) < 12:
            continue

        font_px = _parse_font_px(style)
        opacity_match = _OPACITY_RE.search(style)
        opacity = float(opacity_match.group(1)) if opacity_match else None

        is_disclosure = bool(
            re.search(
                r"(auto-?renew|billed|charge|fee|surcharge|cancel|unsubscribe|terms|cookie|data|partner|refund)",
                text,
                re.IGNORECASE,
            )
        )
        if not is_disclosure and not _CANCEL_LOW_VIS_RE.search(text):
            continue

        if font_px is not None and font_px <= 9.5:
            dom_findings.append(
                _make_dom_finding(
                    category_id="misdirection",
                    severity="high",
                    confidence=0.88,
                    matched_text=f"Micro-text ({font_px:g}px): {text[:120]}",
                    context=f'style="{style[:120]}"',
                    explanation="Important billing, cancellation, or privacy disclosure is styled at an unreadable font size.",
                    ethical_rewrite="Display material disclosures in legible body text (>= 13–14px) with WCAG AA contrast.",
                )
            )
        elif opacity is not None and opacity < 0.45:
            dom_findings.append(
                _make_dom_finding(
                    category_id="misdirection",
                    severity="medium",
                    confidence=0.85,
                    matched_text=f"Low-opacity disclosure (opacity: {opacity:g}): {text[:120]}",
                    context=f'style="{style[:120]}"',
                    explanation="Disclosure or opt-out control uses very low CSS opacity to reduce visibility.",
                    ethical_rewrite="Remove opacity dimming and maintain at least 4.5:1 text contrast ratio.",
                )
            )

    # 3. Countdown timer DOM elements
    checks_run += 1
    seen_timer_snippets: set[str] = set()
    for el in soup.find_all(True):
        if el.name in ("script", "style", "meta", "link", "head"):
            continue
        classes = " ".join(el.get("class", [])) if isinstance(el.get("class"), list) else str(el.get("class", ""))
        el_id = str(el.get("id", ""))
        data_attrs = " ".join(k for k in el.attrs if k.startswith("data-"))
        marker = f"{el_id} {classes} {data_attrs}"
        if _COUNTDOWN_ATTR_RE.search(marker):
            text = el.get_text(" ", strip=True)[:100]
            sig = f"{el_id}|{classes[:40]}"
            if sig in seen_timer_snippets:
                continue
            seen_timer_snippets.add(sig)
            dom_findings.append(
                _make_dom_finding(
                    category_id="false_urgency",
                    severity="medium",
                    confidence=0.77,
                    matched_text=f"Countdown widget (<{el.name}> {text or el_id or classes[:40]})",
                    context=f'id="{el_id}" class="{classes[:90]}"',
                    explanation="Markup contains a countdown or urgency widget. Verify it reflects a real deadline rather than a resetting timer.",
                    ethical_rewrite="Remove artificial urgency timers or bind them strictly to server-verified expiration timestamps.",
                )
            )
            if len(seen_timer_snippets) >= 3:
                break

    # 4. Asymmetric cookie consent banners (Accept button emphasized, Reject styled as tiny/subtle link)
    checks_run += 1
    controls = soup.find_all(["button", "a"])
    accept_ctrl = next((c for c in controls if _ACCEPT_RE.match(c.get_text(" ", strip=True))), None)
    reject_ctrl = next((c for c in controls if _REJECT_RE.search(c.get_text(" ", strip=True))), None)
    if accept_ctrl and reject_ctrl:
        accept_is_btn = accept_ctrl.name == "button"
        reject_is_link = reject_ctrl.name == "a"
        reject_style = str(reject_ctrl.get("style", ""))
        reject_px = _parse_font_px(reject_style)
        if (accept_is_btn and reject_is_link) or (reject_px is not None and reject_px <= 11):
            dom_findings.append(
                _make_dom_finding(
                    category_id="misdirection",
                    severity="medium",
                    confidence=0.84,
                    matched_text=(
                        f"Asymmetric consent UI: '{accept_ctrl.get_text(' ', strip=True)}' "
                        f"vs '{reject_ctrl.get_text(' ', strip=True)}'"
                    ),
                    context=f"Accept=<{accept_ctrl.name}> | Reject=<{reject_ctrl.name} style=\"{reject_style[:80]}\">",
                    explanation="The consent acceptance control is given stronger button prominence than the reject/manage option.",
                    ethical_rewrite="Render 'Accept All' and 'Reject All' as matching buttons with identical size, weight, and contrast.",
                )
            )

    # Extract readable text (drop non-content tags)
    for tag in soup(["script", "style", "noscript", "svg", "iframe"]):
        tag.decompose()
    visible_text = soup.get_text("\n", strip=True)
    visible_text = re.sub(r"\n{3,}", "\n\n", visible_text).strip()

    return HtmlAnalysisOutput(
        visible_text=visible_text,
        title=page_title,
        dom_findings=dom_findings,
        checks_run=checks_run,
    )

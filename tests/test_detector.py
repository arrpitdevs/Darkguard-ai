"""Unit tests for DarkGuard AI heuristic text detection and scoring."""

from backend.detector import detect_text_patterns, score_findings


def test_detects_urgency_and_scarcity() -> None:
    sample = "Hurry! Offer expires in 04:59. Only 2 items left in stock at this price!"
    findings = detect_text_patterns(sample)
    cats = {f.category_id for f in findings}
    assert "false_urgency" in cats
    assert "fake_scarcity" in cats


def test_detects_confirmshaming_and_roach_motel() -> None:
    sample = (
        "No thanks, I hate saving money. "
        "To cancel your membership, call our retention desk Monday-Friday."
    )
    findings = detect_text_patterns(sample)
    cats = {f.category_id for f in findings}
    assert "confirmshaming" in cats
    assert "roach_motel" in cats


def test_detects_forced_continuity_and_trick_question() -> None:
    sample = (
        "Your free trial automatically renews at $49.99/mo unless canceled 48 hours prior. "
        "Uncheck this box if you do not wish to stop receiving partner emails."
    )
    findings = detect_text_patterns(sample)
    cats = {f.category_id for f in findings}
    assert "forced_continuity" in cats
    assert "trick_questions" in cats


def test_clean_ethical_copy_scores_zero() -> None:
    clean = (
        "Pro Plan costs $19/month total with no hidden charges. "
        "You can cancel anytime in two clicks inside Account Settings."
    )
    findings = detect_text_patterns(clean)
    score, grade, _, _, _ = score_findings(findings)
    assert findings == []
    assert score == 0
    assert grade == "A"


def test_severity_scoring_bounds() -> None:
    manipulative = (
        "Hurry! Offer expires in 02:15! Only 1 room left! 45 people are viewing this item! "
        "Free trial automatically renews at $99/mo unless canceled. "
        "To cancel your subscription, call our retention desk. "
        "No thanks, I prefer paying full price. "
        "Additional mandatory service fee will apply at checkout. "
        "We share your personal data with 200+ third-party partners."
    )
    findings = detect_text_patterns(manipulative)
    score, grade, _, counts, breakdown = score_findings(findings)
    assert 60 <= score <= 100
    assert grade in ("D", "F")
    assert sum(counts.values()) == len(findings)
    assert len(breakdown) >= 4

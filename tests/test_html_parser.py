"""Unit tests for HTML DOM dark-pattern analyzer."""

from backend.html_parser import analyze_html


def test_detects_prechecked_addon_and_hidden_disclosure() -> None:
    html = """
    <html>
      <head><title>Checkout</title></head>
      <body>
        <label><input type="checkbox" checked name="insurance"> Add $14.99 extended protection plan</label>
        <p style="font-size: 8px; opacity: 0.3;">Auto-renew charge of $29/mo begins after trial.</p>
        <div class="countdown-timer">05:00 left</div>
      </body>
    </html>
    """
    out = analyze_html(html)
    cats = {f.category_id for f in out.dom_findings}
    assert out.title == "Checkout"
    assert "sneak_into_basket" in cats
    assert "misdirection" in cats
    assert "false_urgency" in cats


def test_detects_asymmetric_cookie_banner() -> None:
    html = """
    <div class="cookies">
      <button>Accept All</button>
      <a href="#prefs" style="font-size: 9px;">Manage preferences</a>
    </div>
    """
    out = analyze_html(html)
    assert any("Asymmetric consent UI" in f.matched_text for f in out.dom_findings)


def test_clean_unchecked_checkbox_ignored() -> None:
    html = '<label><input type="checkbox" name="newsletter"> Send me optional updates</label>'
    out = analyze_html(html)
    assert out.dom_findings == []

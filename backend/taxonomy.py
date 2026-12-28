"""Dark pattern taxonomy with regulatory mappings and ethical guidance."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PatternCategory:
    """Metadata describing a recognized dark pattern category."""

    id: str
    name: str
    short_description: str
    psychological_lever: str
    default_severity: str
    base_weight: int
    regulations: list[str]
    ethical_alternative: str
    examples: list[str]

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "short_description": self.short_description,
            "psychological_lever": self.psychological_lever,
            "default_severity": self.default_severity,
            "base_weight": self.base_weight,
            "regulations": self.regulations,
            "ethical_alternative": self.ethical_alternative,
            "examples": self.examples,
        }


TAXONOMY: dict[str, PatternCategory] = {
    "false_urgency": PatternCategory(
        id="false_urgency",
        name="False Urgency",
        short_description="Uses artificial countdowns or panic language to rush user decisions.",
        psychological_lever="Scarcity & Fear of Missing Out (FOMO)",
        default_severity="high",
        base_weight=18,
        regulations=["EU DSA Art. 25", "India CCPA 2023", "FTC Act Sec. 5"],
        ethical_alternative="State only real, verifiable deadlines with clear timezone and terms.",
        examples=[
            "Hurry! Offer expires in 04:59 — act now!",
            "Last chance before your discount vanishes forever!",
        ],
    ),
    "fake_scarcity": PatternCategory(
        id="fake_scarcity",
        name="Fake Scarcity",
        short_description="Claims exaggerated low stock or high demand to pressure purchases.",
        psychological_lever="Loss Aversion & Social Pressure",
        default_severity="high",
        base_weight=17,
        regulations=["India CCPA 2023", "EU UCPD", "FTC Act Sec. 5"],
        ethical_alternative="Display accurate real-time inventory without dramatized alerts.",
        examples=[
            "Only 1 room left at this price!",
            "47 people are viewing this item right now!",
        ],
    ),
    "confirmshaming": PatternCategory(
        id="confirmshaming",
        name="Confirmshaming",
        short_description="Guilts or shames users into opting in by mocking the decline choice.",
        psychological_lever="Guilt & Social Embarrassment",
        default_severity="medium",
        base_weight=14,
        regulations=["EU DSA Art. 25", "India CCPA 2023", "GDPR"],
        ethical_alternative="Use neutral, respectful decline labels such as 'No, thanks' or 'Maybe later'.",
        examples=[
            "No thanks, I hate saving money.",
            "No, I prefer paying full price.",
        ],
    ),
    "forced_continuity": PatternCategory(
        id="forced_continuity",
        name="Forced Continuity & Subscription Trap",
        short_description="Silently converts free trials into paid plans or hides auto-renewal terms.",
        psychological_lever="Inertia & Cognitive Load",
        default_severity="critical",
        base_weight=24,
        regulations=["FTC Click-to-Cancel", "India CCPA 2023", "EU Consumer Rights Dir."],
        ethical_alternative="Show billing date, recurring price, and send a reminder before charging.",
        examples=[
            "Free trial automatically renews at $49.99/mo unless canceled 48 hours prior.",
            "Non-refundable annual charge begins immediately after trial.",
        ],
    ),
    "hidden_costs": PatternCategory(
        id="hidden_costs",
        name="Hidden Costs & Drip Pricing",
        short_description="Reveals mandatory fees, handling charges, or surcharges late in checkout.",
        psychological_lever="Sunk Cost Fallacy",
        default_severity="high",
        base_weight=20,
        regulations=["FTC Junk Fees Rule", "India CCPA 2023", "EU CRD"],
        ethical_alternative="Show total all-in pricing upfront before users enter checkout details.",
        examples=[
            "Additional mandatory service fee and handling charge apply at final step.",
            "Prices exclude processing fee and convenience surcharge.",
        ],
    ),
    "sneak_into_basket": PatternCategory(
        id="sneak_into_basket",
        name="Sneak into Basket & Pre-Selected Add-ons",
        short_description="Auto-checks optional extras, insurance, donations, or marketing consent.",
        psychological_lever="Status Quo Bias",
        default_severity="high",
        base_weight=20,
        regulations=["EU CRD Art. 22", "GDPR Art. 7", "India CCPA 2023"],
        ethical_alternative="Leave all optional add-ons and marketing boxes unchecked by default.",
        examples=[
            "<input type='checkbox' checked> Add $14.99 extended protection plan",
            "By continuing, you agree to receive promotional SMS and partner offers.",
        ],
    ),
    "roach_motel": PatternCategory(
        id="roach_motel",
        name="Roach Motel & Cancellation Obstruction",
        short_description="Makes signing up effortless while hiding or complicating cancellation.",
        psychological_lever="Friction Asymmetry",
        default_severity="critical",
        base_weight=23,
        regulations=["FTC Click-to-Cancel", "EU DSA Art. 25", "India CCPA 2023"],
        ethical_alternative="Offer online self-serve cancellation with the same effort as signup.",
        examples=[
            "To cancel your membership, call our retention desk Monday–Friday 9am–5pm.",
            "Cancellation requests must be submitted by certified mail 30 days in advance.",
        ],
    ),
    "nagging": PatternCategory(
        id="nagging",
        name="Nagging & Persistent Interruptions",
        short_description="Repeatedly disrupts the user flow with prompts to enable, upgrade, or share.",
        psychological_lever="Decision Fatigue",
        default_severity="low",
        base_weight=9,
        regulations=["EU DSA Art. 25", "India CCPA 2023"],
        ethical_alternative="Respect a single dismissal and keep settings accessible in the menu.",
        examples=[
            "Are you sure you don't want notifications? We'll remind you tomorrow!",
            "Unlock app rewards by turning on location tracking now.",
        ],
    ),
    "trick_questions": PatternCategory(
        id="trick_questions",
        name="Trick Wording & Double Negatives",
        short_description="Uses confusing phrasing or double negatives so users misread opt-in state.",
        psychological_lever="Cognitive Misdirection",
        default_severity="high",
        base_weight=18,
        regulations=["GDPR Art. 4(11)", "EU DSA Art. 25", "FTC Act Sec. 5"],
        ethical_alternative="Write crisp, single-clause affirmative statements for every toggle.",
        examples=[
            "Uncheck this box if you do not wish to stop receiving partner emails.",
            "Do not opt out of personalized data sharing.",
        ],
    ),
    "misdirection": PatternCategory(
        id="misdirection",
        name="Visual Misdirection & Asymmetric Choices",
        short_description="Emphasizes preferred consent buttons while obscuring or shrinking decline links.",
        psychological_lever="Visual Salience Bias",
        default_severity="medium",
        base_weight=15,
        regulations=["GDPR / EDPB Guidelines", "EU DSA Art. 25", "CPRA"],
        ethical_alternative="Give Accept and Reject buttons equal visual weight, size, and contrast.",
        examples=[
            "Bright 'ACCEPT ALL' CTA paired with tiny low-contrast 'manage preferences' link.",
            "Inline CSS hiding disclosures via tiny font size or low opacity.",
        ],
    ),
    "social_proof_manipulation": PatternCategory(
        id="social_proof_manipulation",
        name="Manipulative Social Proof",
        short_description="Displays unverified purchase popups or fabricated activity claims.",
        psychological_lever="Bandwagon Effect",
        default_severity="medium",
        base_weight=13,
        regulations=["India CCPA 2023", "FTC Endorsement Guides", "EU UCPD"],
        ethical_alternative="Show only verified, dated reviews and authentic aggregate statistics.",
        examples=[
            "Someone in New York just bought this 2 minutes ago!",
            "Over 10,000 people bought this today!",
        ],
    ),
    "privacy_zuckering": PatternCategory(
        id="privacy_zuckering",
        name="Privacy Zuckering & Bundled Consent",
        short_description="Nudges or forces users into sharing more personal data than necessary.",
        psychological_lever="Default Trust & Bundling",
        default_severity="high",
        base_weight=19,
        regulations=["GDPR Art. 5 & 7", "CPRA", "India DPDP Act 2023"],
        ethical_alternative="Separate essential functionality from optional data sharing and default to minimal collection.",
        examples=[
            "By using this site, you consent to sharing your data with 800+ third-party partners.",
            "Skip privacy settings and accept all cookies for the best experience.",
        ],
    ),
}


def list_categories() -> list[dict[str, object]]:
    """Return all dark pattern categories sorted by severity weight descending."""
    return [
        cat.to_dict()
        for cat in sorted(TAXONOMY.values(), key=lambda c: c.base_weight, reverse=True)
    ]

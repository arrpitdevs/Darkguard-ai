<p align="center">
  <img src="assets/banner.svg" alt="DarkGuard AI — Open-source Dark Pattern Detector" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Frontend-HTML5%20%7C%20CSS3%20%7C%20JS-38BDF8" alt="Frontend">
  <img src="https://img.shields.io/badge/License-MIT-10B981" alt="MIT License">
  <img src="https://img.shields.io/badge/AI-Offline%20%2B%20Gemini%2FOpenAI-818CF8" alt="AI Engine">
</p>

**DarkGuard AI** is an open-source dark pattern detector that audits **UX copy**, **raw HTML markup**, and **live public web pages** to surface manipulative design practices, compute calibrated risk scores (`0–100` / Grade `A–F`), map regulatory exposure, and suggest ethical rewrites.

It works **100% offline out of the box** using a built-in heuristic NLP + DOM inspection engine, with optional **Google Gemini** or **OpenAI** integration for deeper contextual explanations and copy rewrites.

---

## Features

- **12 Dark Pattern Categories** — Covers *False Urgency*, *Fake Scarcity*, *Confirmshaming*, *Forced Continuity*, *Hidden Costs*, *Sneak into Basket*, *Roach Motel*, *Nagging*, *Trick Questions*, *Visual Misdirection*, *Social Proof Manipulation*, and *Privacy Zuckering*.
- **Triple-Mode Scanning** — Analyze plain **UX copy**, raw **HTML/CSS markup**, or **live public URLs**.
- **DOM & Inline CSS Auditing** — Detects pre-checked add-on/marketing checkboxes, micro-font or low-opacity disclosures, countdown timer widgets, and asymmetric cookie banners.
- **SSRF-Protected URL Fetcher** — Validates schemes, enforces redirect/size limits, and blocks loopback, private, and cloud metadata IPs.
- **Calibrated Risk Scoring** — Diminishing-return weighted scoring (`0–100`), letter grade (`A–F`), severity breakdown (`Critical / High / Medium / Low`), and category contribution bars.
- **Actionable Ethical Rewrites** — Every finding includes an explanation, regulatory references, and a respectful UX alternative.
- **Optional LLM Deep Review** — Plug in a `GEMINI_API_KEY` or `OPENAI_API_KEY` (via `.env` or browser Settings modal) for executive summaries and full transparent rewrites.
- **Interactive Dashboard & Export** — Annotated source highlighting, click-to-scroll findings, SQLite scan history & analytics, searchable taxonomy guide, and one-click **Markdown / CSV / JSON** export.
- **Offline Preview Fallback** — Even if you open `frontend/index.html` directly without launching Python, the built-in browser engine lets you test copy and HTML samples immediately.

---

## Architecture

<p align="center">
  <img src="assets/architecture.svg" alt="DarkGuard AI Architecture Diagram" width="100%">
</p>

---

## Quick Start

### Option 1: Run Locally with Python (Recommended)

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/darkguard-ai.git
cd darkguard-ai

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) Configure environment variables & LLM API keys
cp .env.example .env

# 5. Launch DarkGuard AI (opens http://127.0.0.1:8000)
python run.py
```

Interactive OpenAPI docs are available automatically at `http://127.0.0.1:8000/docs`.

### Option 2: Run with Docker Compose

```bash
docker compose up --build
```

Then open `http://localhost:8000`. Scan history persists in a named Docker volume (`darkguard_data`).

### Option 3: Static UI Preview

Simply open [`frontend/index.html`](frontend/index.html) in any modern browser. The UI detects the backend automatically and falls back to **Local Preview Mode** for instant copy & HTML testing.

---

## API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service status and optional LLM provider availability |
| `GET` | `/api/taxonomy` | All 12 dark pattern definitions and regulatory mappings |
| `POST` | `/api/analyze` | Analyze raw UX copy (`source_type: "text"`) or HTML (`"html"`) |
| `POST` | `/api/analyze-url` | Safely fetch and audit a public webpage URL |
| `GET` | `/api/history` | List recent scan summaries from SQLite |
| `GET` | `/api/history/{scan_id}` | Fetch a full stored scan report |
| `DELETE` | `/api/history/{scan_id}` | Delete a single saved scan |
| `DELETE` | `/api/history` | Clear all saved scan history |
| `GET` | `/api/stats` | Aggregate metrics, grade distribution & top categories |
| `GET` | `/api/export/{scan_id}?format=markdown\|csv\|json` | Export report in Markdown, CSV, or JSON |

### Example `curl` Request

```bash
curl -X POST http://127.0.0.1:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Checkout Copy Check",
    "source_type": "text",
    "content": "Hurry! Only 2 left! No thanks, I hate saving money."
  }'
```

---

## Regulatory Coverage

DarkGuard AI maps detected patterns to relevant consumer-protection frameworks:

- **EU Digital Services Act (DSA) Article 25** — Prohibition on deceptive/manipulative online interfaces
- **FTC Act Section 5 & Click-to-Cancel / Junk Fees Rules** — Subscription symmetry and all-in pricing
- **GDPR / EDPB Guidelines & CPRA** — Freely given, unbundled, and symmetric consent
- **India CCPA Dark Patterns Guidelines (2023) & DPDP Act (2023)** — 13 specified deceptive design practices and data consent rules

---

## Project Structure

```text
darkguard-ai/
├── .github/
│   ├── ISSUE_TEMPLATE/        # Bug report & feature request templates
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── workflows/ci.yml       # GitHub Actions (Ruff lint + pytest matrix)
├── assets/                    # SVG logo, favicon, README banner & architecture diagram
├── backend/
│   ├── main.py                # FastAPI routes, exports & static mounting
│   ├── config.py              # Environment-driven configuration
│   ├── schemas.py             # Pydantic request/response models
│   ├── database.py            # Thread-safe SQLite scan history store
│   ├── detector.py            # Weighted heuristic NLP detection engine
│   ├── html_parser.py         # BeautifulSoup DOM & inline-CSS analyzer
│   ├── url_fetcher.py         # Async URL fetcher with SSRF protection
│   ├── llm_enhancer.py        # Optional Gemini / OpenAI deep-review enhancer
│   └── taxonomy.py            # 12-category dark pattern taxonomy & regulations
├── frontend/
│   ├── index.html             # Responsive single-page HTML interface
│   ├── css/styles.css         # Modern dark-mode design system
│   └── js/                    # API client, SVG charts, samples, local fallback & UI controller
├── tests/                     # pytest unit & integration tests
├── .dockerignore
├── .env.example
├── .gitignore
├── CONTRIBUTING.md
├── Dockerfile
├── docker-compose.yml
├── LICENSE
├── pyproject.toml
├── requirements.txt
├── run.py                     # One-command launcher
└── README.md
```

---

## Testing & Linting

```bash
pip install ruff
ruff check backend tests run.py
pytest
```

---

## Roadmap

- [ ] Browser extension (Chrome / Firefox) for live overlay auditing
- [ ] Screenshot / OCR visual dark-pattern detection using multimodal models
- [ ] Automated CI badge endpoint to gate PR copy changes
- [ ] Multi-language rule packs (Hindi, Spanish, French, German)

---

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## License

Released under the [MIT License](LICENSE).

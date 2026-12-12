# INNOVEX — AI-Powered Innovation Discovery, Pilot & Procurement Platform

> Where organizations discover innovation, test it in the real world, prove its impact, and scale what works.

**Discover → Evaluate → Pilot → Prove → Procure → Scale**

Organizations (government, corporates, hospitals, universities, NGOs, smart cities) post real problems.
Startups, MSMEs, research labs and solution providers compete through proposals. Experts evaluate with AI
assistance, the winner runs a controlled pilot, the platform measures the impact against the baseline, and a
successful pilot becomes a procurement-ready decision package. The Maharashtra government use case is the
flagship demo: *Government → Challenge → Startup → Pilot → Evidence → Procurement*.

---

## Quick start

### Option A: one command (Python 3.10+; Node 18+ only needed to rebuild the UI)
```bash
cp .env.example .env        # optional; edit SECRET_KEY and add an AI key if you have one
./run.sh                    # builds the frontend, installs deps, serves on http://localhost:8000
```
For local development, set `INNOVEX_ENV=development` in `.env`.

### Option B: Docker + PostgreSQL
```bash
cp .env.example .env        # set SECRET_KEY
docker compose up --build   # http://localhost:8000
```

### Option C: development with hot reload
```bash
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload    # :8000
cd frontend && npm install && npm run dev                                         # :5173 (proxies /api)
```

API docs: **http://localhost:8000/docs** (Swagger UI).

### Demo accounts (password `Demo@1234`)
| Role | Email | What to look at |
|---|---|---|
| Government | gov@innovex.in | Flagship *Citizen Certificate Processing* challenge, 3 proposals, select one for a pilot |
| Corporate | logistics@innovex.in | Completed warehouse pilot: **VERIFIED IMPACT**, Scale Advisor, procurement package |
| Smart City | city@innovex.in | Active pilot: record measurements and incidents, watch the Pilot Analyst react |
| Hospital | hospital@innovex.in | OPD waiting-time challenge |
| Innovator | visionai@innovex.in | AI-matched opportunities, proposal pre-check, Innovation Passport (7 pilots) |
| Innovator | documind@innovex.in | Proposal under evaluation |
| Evaluator | evaluator@innovex.in | Evaluation queue, independent validation of pilot results |
| Admin | admin@innovex.in | Audit trail, user management |

You can also click a demo account on the login screen to sign in.

---

## AI layer

Every AI feature runs on a **deterministic, explainable local engine**, so the platform works with no API key.
When `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` is set, the LLM also refines each module's output. LLM output is
**validated and merged**: invalid values are dropped, scores are blended with the deterministic ones, and the
Scale Advisor's recommendation can never be changed by the LLM. If the LLM fails or times out, the local result
is used. The UI shows which engine produced each output (`local` or `anthropic+local`).
`OPENAI_BASE_URL` accepts any OpenAI-compatible endpoint (Groq, Azure, a local Ollama, …).

| # | Module | Endpoint | What it does |
|---|---|---|---|
| 1 | Challenge Copilot | `POST /api/ai/copilot` | Free text → title, sector, category, KPI, direction, target %, pilot days, budget (₹ lakh), KPIs, technologies, success criteria, clarifying questions |
| 2 | Solution Matcher | `GET /api/challenges/{id}/matches` | Weighted, explainable score: TF-IDF problem fit 28%, technology 25%, sector 15%, budget 10%, readiness 8%, verified track record 14%. Returns *Why?* reasons and gaps |
| 3 | Proposal Analyzer | runs on submit · `POST /api/proposals/precheck` | Strengths, weaknesses, missing evidence, suggested scores on 7 criteria |
| 4 | Risk Copilot + AI Red-Team | runs on submit | Cybersecurity, data privacy (DPDP), data residency, vendor lock-in, unrealistic claims, implementation and financial risks with mitigations, plus adversarial questions |
| 5 | Pilot Analyst | `GET /api/pilots/{id}` | Improvement vs baseline, trend (regression), projected end result, budget burn, incidents, satisfaction, alerts |
| 6 | Impact Calculator | 〃 | Achieved vs promised, annual savings, 3-year ROI, payback, CO₂ proxy, **impact ledger** (claim ↔ evidence) |
| 7 | Scale Advisor | 〃 | Scale / Extend / Modify / Stop with confidence, reasons, rollout plan, cost, timeline, infrastructure, training, risks. **Requires human approval** |
| + | Pilot Simulator (digital twin) | `POST /api/challenges/{id}/simulate` | Monte-Carlo over a saturating adoption curve, calibrated by maturity and verified history → P10/P50/P90 and P(meet target) for 30/60/90 days |
| + | Cross-org reuse | `GET /api/challenges/{id}/similar` | "N other organizations have similar problems" |
| + | Challenge auto-matching | `GET /api/startups/me/opportunities` | Open challenges ranked for an innovator |
| + | Pilot-to-Procurement converter | `GET /api/pilots/{id}/procurement-package` | Markdown decision package (download or print to PDF) |
| + | Trust layer | Innovation Passport | Verified pilots, success rate, average measured impact, validations, trust score and level |
| + | Insights | `/api/insights/*` | Problem heatmap, innovation radar (Adopt/Trial/Assess/Hold, demand vs supply), solution graph, failure vault, leaderboard |

## Trust and governance built in
- **Role-based access**: organization, innovator, evaluator and admin roles. Self-registration as admin is blocked.
- **Independent evidence**: only the adopting organization records KPI values. Vendors can log only milestones and evidence. Evaluators validate results independently.
- **Human in the loop**: evaluations, proposal selection and Scale/Stop decisions are always made by people. A stopped pilot requires a reason, which goes to the Failure Vault.
- **Audit trail**: every login, submission, evaluation, measurement, decision and export is logged.
- **Security**: bcrypt passwords, JWT with expiry, rate-limited auth, security headers, CORS allow-list, server-side validation. A `SECRET_KEY` is mandatory in production.

## Project layout
```
backend/
  app/ai/engine.py     all AI modules (local engine + LLM merge)
  app/ai/llm.py        Claude / OpenAI-compatible provider with fallback & caching
  app/ai/text.py       tokeniser + TF-IDF
  app/routers/         auth, challenges, proposals, startups, pilots, insights/admin
  app/models.py        SQLAlchemy models (SQLite or PostgreSQL)
  app/seed.py          demo data (7 organizations, 13 innovators, 24 challenges, 18 pilots)
  tests/               end-to-end lifecycle test + LLM-merge test
frontend/              React 18 + Vite; builds into backend/static (one deployable)
Dockerfile, docker-compose.yml, run.sh, .env.example
```

## Tests
```bash
cd backend && pip install pytest && python -m pytest -q
```
The lifecycle test covers: register → Copilot → publish → matches → pre-check → proposal (auto-analysis) →
simulation → expert evaluation → selection → pilot → measurements → feedback → analysis/impact/advice →
independent validation → human Scale decision → procurement package → updated passport.

## Production notes
- Set `INNOVEX_ENV=production`, a strong `SECRET_KEY`, PostgreSQL `DATABASE_URL` and `SEED_DEMO_DATA=false` for a clean install.
- Tables are created automatically on startup. For schema changes later, add Alembic migrations.
- Put the app behind HTTPS (nginx, Caddy or a cloud load balancer).
- The auth rate limiter is in-memory per process. Use a Redis-backed limiter if you run many instances.

## UI credits
The interface uses components from [React Bits](https://reactbits.dev) (Aurora, Particles, BlurText, RotatingText,
CountUp, ShinyText, GradientText, SpotlightCard, LogoLoop, StarBorder, FadeContent) — © David Haz, used under the
MIT + Commons Clause license included at `frontend/src/reactbits/LICENSE-react-bits.md`. Animation libraries: `motion`, `gsap`.
Layout and section design follow modern premium SaaS landing patterns (glass navigation, aurora hero, bento grid,
product preview, FAQ and CTA sections). Press **Ctrl/⌘ + K** anywhere in the app to search and jump.

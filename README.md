# folio

**The open-source career toolkit for students and early professionals.**

Resume coaching backed by live job market data. A project vault that feeds your portfolio. A job tracker that learns from your applications. HackTheBox achievements imported automatically. Peer review from people who get it.

Built by a cybersecurity student, for everyone.

→ **[Live demo](https://usefolio.app)** · [Documentation](./docs) · [Contributing](#contributing)

---

## What folio does

| Feature | What it means for you |
|---|---|
| **Resume coach** | Scores your resume against thousands of live job postings in your target industry. Tells you exactly what to fix. |
| **Project vault** | One place to log, update, and write up everything you've built. Push any project to your resume or portfolio in one click. |
| **Job tracker** | Log applications, track status, get AI-powered pattern analysis across your pipeline. Never miss a follow-up. |
| **Portfolio builder** | Pick a template, customize it, publish. Export as a static site to GitHub Pages, a PDF resume, or JSON Resume standard. |
| **Portfolio audit** | 10-point checklist. Is your portfolio actually recruiter-ready? Catches broken links, missing case studies, slow load times. |
| **Peer review** | Anonymous or named feedback from other students. Give reviews to unlock more slots — keeps the community honest. |
| **HackTheBox sync** | Connect your HTB and TryHackMe profiles. Achievements auto-import into your project vault. |
| **Progress streaks** | Gentle nudges to keep your career materials fresh. Milestones track your journey from first upload to first offer. |

---

## Tech stack

```
Frontend      Next.js 14 (App Router) + TypeScript
Backend       Python 3.12 + FastAPI
Database      PostgreSQL via Supabase
Auth          Supabase Auth (email + GitHub OAuth)
AI            Anthropic Claude API (resume coaching, job insights, case study writer)
JD scraping   Custom Python pipeline → Handshake, USAJobs, LinkedIn (public)
Storage       Supabase Storage (resume PDFs, project assets)
Deployment    Vercel (frontend) + Railway (API)
```

---

## Project structure

```
folio/
├── apps/
│   ├── web/                  # Next.js frontend
│   │   ├── app/              # App Router pages
│   │   │   ├── (auth)/       # Login, signup
│   │   │   ├── dashboard/    # Main app shell
│   │   │   ├── resume/       # Resume coach
│   │   │   ├── projects/     # Project vault
│   │   │   ├── jobs/         # Job tracker
│   │   │   ├── portfolio/    # Portfolio builder
│   │   │   ├── audit/        # Portfolio audit
│   │   │   ├── peer/         # Peer review
│   │   │   └── htb/          # HackTheBox integration
│   │   ├── components/       # Shared UI components
│   │   └── lib/              # API clients, utils
│   │
│   └── api/                  # FastAPI backend
│       ├── routers/          # Route handlers
│       │   ├── resume.py     # Resume scoring + coaching
│       │   ├── jobs.py       # Job tracker + AI insights
│       │   ├── projects.py   # Project vault CRUD
│       │   ├── portfolio.py  # Portfolio build + export
│       │   ├── audit.py      # Portfolio audit checks
│       │   ├── peer.py       # Peer review system
│       │   └── htb.py        # HackTheBox + TryHackMe sync
│       ├── services/
│       │   ├── jd_scraper.py        # Live job posting pipeline
│       │   ├── resume_scorer.py     # Claude API resume analysis
│       │   ├── portfolio_auditor.py # Automated audit checks
│       │   └── htb_sync.py          # HTB/THM profile sync
│       ├── models/           # Pydantic models
│       └── db/               # Database queries
│
├── packages/
│   ├── ui/                   # Shared component library
│   ├── shared/               # Types shared across apps
│   └── db/                   # Drizzle ORM schema
│
└── docs/                     # Documentation
```

---

## Getting started

### Prerequisites

- Node.js 18+
- Python 3.12+
- A [Supabase](https://supabase.com) project (free tier is fine)
- An [Anthropic API key](https://console.anthropic.com)

### 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/folio.git
cd folio

# Install frontend deps
cd apps/web && npm install

# Install backend deps
cd ../api && pip install -r requirements.txt
```

### 2. Set up environment variables

```bash
# apps/web/.env.local
NEXT_PUBLIC_SUPABASE_URL=your_supabase_url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_anon_key
NEXT_PUBLIC_API_URL=http://localhost:8000

# apps/api/.env
SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_KEY=your_service_key
ANTHROPIC_API_KEY=your_anthropic_key
HTB_API_KEY=optional_for_htb_sync
```

### 3. Set up the database

```bash
# Run migrations (from /packages/db)
npx drizzle-kit push
```

### 4. Run locally

```bash
# Terminal 1 — frontend
cd apps/web && npm run dev

# Terminal 2 — backend
cd apps/api && uvicorn main:app --reload
```

App runs at `http://localhost:3000`.

---

## Roadmap

The build is sequenced deliberately — each phase is independently useful.

**Phase 1 — Resume coach** *(current focus)*
- [ ] Resume upload + parsing (PDF → structured text)
- [ ] JD scraper pipeline (Handshake + USAJobs to start)
- [ ] Claude API resume scoring against live JDs
- [ ] Gap analysis with actionable suggestions
- [ ] Industry targeting (cybersecurity first, then expand)

**Phase 2 — Project vault + job tracker**
- [ ] Project CRUD with tagging and status
- [ ] One-click push to resume or portfolio
- [ ] Application logging with status pipeline
- [ ] AI pattern analysis across applications
- [ ] Follow-up nudges

**Phase 3 — Portfolio builder + audit**
- [ ] Template system (cybersecurity dark, minimal light)
- [ ] Static site export → GitHub Pages push
- [ ] PDF resume export
- [ ] JSON Resume standard export
- [ ] Automated audit (link checker, load time, checklist)

**Phase 4 — Community + integrations**
- [ ] Peer review system with anonymization
- [ ] Give-to-unlock slot mechanic
- [ ] HackTheBox profile sync
- [ ] TryHackMe sync
- [ ] GitHub repo auto-import

**Phase 5 — Polish**
- [ ] Progress streaks + milestone system
- [ ] Email digest (weekly resume score updates)
- [ ] Mobile app (React Native, shared logic)

---

## Security

folio handles real user data — resumes, job applications, personal career information. Security is not optional.

- All API routes require authenticated Supabase JWT
- Row-Level Security (RLS) enforced on all database tables — users can only read/write their own data
- Resume files stored in private Supabase Storage buckets
- Peer review anonymization handled server-side — anonymous authors are never exposed to clients
- No third-party analytics by default
- API keys stored in environment variables only, never committed
- Rate limiting on all AI-powered endpoints

See [SECURITY.md](./SECURITY.md) for the full policy and how to report vulnerabilities.

---

## Contributing

folio is open source and contributions are welcome. A few things to know:

- Read [CONTRIBUTING.md](./CONTRIBUTING.md) before opening a PR
- Check the [open issues](https://github.com/YOUR_USERNAME/folio/issues) — especially ones tagged `good first issue`
- The JD scraper and resume scorer are the most impactful areas to help with right now
- For new features, open an issue first so we can discuss before you build

---

## Built by

**Uravi** — cybersecurity student, SUNY Canton. Built folio because the tools that exist are either too expensive, too generic, or closed source. 

If you're a student who landed something because of folio, I'd genuinely love to hear about it.

---

## License

MIT — free to use, fork, and build on.

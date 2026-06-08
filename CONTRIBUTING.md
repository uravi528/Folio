# Contributing to folio

Thanks for wanting to help. folio is a student-built open source project and contributions — big or small — genuinely matter.

## Before you start

- Check [open issues](https://github.com/YOUR_USERNAME/folio/issues) first. Someone might already be working on what you have in mind.
- For new features, open an issue to discuss before building. This saves everyone time.
- For bug fixes and small improvements, a PR is fine without an issue.

## What we need most right now

1. **JD scraper improvements** — better parsing, more sources, rate limit handling
2. **Resume scoring logic** — prompt engineering for the Claude API calls
3. **Industry expansion** — the resume coach starts with cybersecurity; we need other industries added
4. **Portfolio templates** — designers and frontend devs welcome
5. **Tests** — we need more coverage, especially on the API

Issues tagged `good first issue` are a good place to start if you're new.

## Dev setup

See [README.md](./README.md) for full setup instructions.

## How to submit a PR

1. Fork the repo and create a branch: `git checkout -b feature/your-feature-name`
2. Make your changes
3. Run the tests: `npm test` (frontend), `pytest` (backend)
4. Push and open a PR against `main`
5. Fill out the PR template — describe what changed and why

## Code style

- **TypeScript**: ESLint + Prettier, config in root. Run `npm run lint` before pushing.
- **Python**: Black formatter, Ruff linter. Run `ruff check .` and `black .` before pushing.
- Commit messages in sentence case: `Add HTB sync retry logic` not `added htb sync retry logic`

## What we won't merge

- Features that require storing user passwords in plaintext (use Supabase Auth)
- Anything that weakens the RLS policies or exposes one user's data to another
- New AI prompts that send user resume content to any provider other than Anthropic
- Third-party analytics or tracking added without explicit opt-in

## Questions

Open a GitHub Discussion or reach out via the issue tracker. We're friendly.

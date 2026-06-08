# Security policy

folio handles sensitive personal data — resumes, job applications, career history. This document outlines our security practices and how to report vulnerabilities.

## Supported versions

| Version | Supported |
|---|---|
| Latest (main branch) | ✅ |
| Older releases | ❌ |

Always run the latest version.

## Reporting a vulnerability

**Do not open a public GitHub issue for security vulnerabilities.**

Email: security@usefolio.app  
Expected response time: 48 hours  
We will credit you in the release notes unless you prefer otherwise.

Please include:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Any suggested fix (optional)

## Security architecture

### Authentication
- All authentication handled by Supabase Auth
- JWTs validated on every API request
- GitHub OAuth supported — no password stored for OAuth users
- Sessions expire after 7 days of inactivity

### Data isolation
- PostgreSQL Row-Level Security (RLS) enabled on every table
- Users can only access their own records — enforced at the database layer, not just the API
- Peer review anonymization is handled server-side; anonymous author IDs are never sent to clients

### File storage
- Resume PDFs stored in private Supabase Storage buckets
- Bucket policies deny all public access
- Signed URLs used for temporary file access (15 minute expiry)
- File type validation enforced server-side (PDF only for resumes)
- Max file size: 5MB

### API security
- Rate limiting on all endpoints (stricter limits on AI-powered routes)
- Input validation via Pydantic on all request bodies
- SQL injection prevented via parameterized queries (no raw SQL with user input)
- CORS configured to allow only the production frontend origin

### Secrets management
- All API keys and secrets in environment variables only
- `.env` files in `.gitignore` — never committed
- Secrets rotated if accidentally exposed

### Dependencies
- Automated dependency vulnerability scanning via GitHub Dependabot
- Lock files committed (`package-lock.json`, `requirements.txt` pinned)

### What we do NOT do
- We do not log resume content or application notes
- We do not sell or share user data with third parties
- We do not use third-party analytics by default (self-host or opt-in only)
- We do not store HTB/TryHackMe credentials — OAuth tokens only

## Self-hosting security checklist

If you self-host folio, you are responsible for your own deployment security. Before going live:

- [ ] Set strong `SUPABASE_SERVICE_KEY` and rotate it from the default
- [ ] Configure CORS to your own domain only
- [ ] Enable Supabase RLS on all tables (enabled by default in migrations)
- [ ] Set `ANTHROPIC_API_KEY` with usage limits in the Anthropic console
- [ ] Use HTTPS — never serve over plain HTTP in production
- [ ] Set `NODE_ENV=production` on your frontend deployment
- [ ] Review rate limit settings for your expected traffic

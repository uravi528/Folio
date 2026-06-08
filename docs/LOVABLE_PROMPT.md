# folio — Lovable design prompt

Use this prompt in Lovable to generate the frontend UI. The backend logic and database schema already exist — Lovable just needs to build the visual layer.

---

## Prompt to paste into Lovable

Build a web app called **folio** — an open-source career toolkit for students and early professionals. It helps users coach their resume with live job market data, manage a project vault, track job applications, build a portfolio, and sync HackTheBox achievements.

### Visual direction

Dark sidebar, clean white main content area. Professional but not corporate — this is built by students, for students.

**Color palette:**
- Sidebar background: `#1a1a1a` (near black)
- Accent / primary action: `#c0392b` (deep red)
- Main background: `#ffffff`
- Secondary surface: `#f7f6f3`
- Body text: `#1a1a1a`
- Muted text: `#888888`
- Success: `#2e7d32`
- Warning: `#f57f17`
- Danger: `#a93226`

**Typography:**
- Body: DM Sans (Google Fonts)
- Monospace accents (terminal theme for cybersecurity template): JetBrains Mono

**Logo:** lowercase wordmark "folio" with a small filled red circle (●) to the left. No icon, no caps.

### App shell

Fixed dark sidebar (210px wide) + scrollable main content area.

**Sidebar contents (top to bottom):**
- Logo: ● folio
- Section label: CAREER
  - nav item: Home (🏠)
  - nav item: Resume coach (📄)
  - nav item: Job tracker (📬)
- Section label: BUILD  
  - nav item: Project vault (💾)
  - nav item: Portfolio builder (🖥)
  - nav item: Portfolio audit (✅)
- Section label: COMMUNITY
  - nav item: Peer review (👥)
  - nav item: HackTheBox (🟩)
- Bottom of sidebar: Update streak widget
  - Shows "🔥 5" (emoji + number)
  - 7 small day-bars (like GitHub contribution dots) — filled red for completed days
  - Small text: "5 day streak · update today to keep it"

Active nav item: slightly red-tinted background, full white text, red left border accent.

---

### Pages to build

#### 1. Home / Dashboard
- Header: "Good morning, [name]" with subtitle showing their industry + school
- Top-right: red "Ask AI ↗" button
- 4-column metric grid: Resume score (72/100), Projects logged (4), Applications (12), HTB rank (Pro Hacker)
- "Today's action items" card — 3 rows with emoji severity icons (⚠️ warning, 📬 follow-up, ✅ positive)
- Bottom 2-column grid: Milestone tracker (5 items with done/pending/not-started states) + Application pipeline (progress bars for Applied / Interviewing / Offers)

#### 2. Resume coach
- Industry targeting pills row: "Cybersecurity ✓" active (red tint), others inactive
- Resume score ring (circle with number inside, red border) + description + "Full report ↗" button
- Progress bar below the ring
- Gap list: rows with ❌ critical / ⚠️ warning / ✅ positive icons, main message + small muted sub-text
- "This week's top interview questions" section — 3 cards with the questions

#### 3. Job tracker
- 4-column metrics: Applied, Interviewing (amber number), Offers (green number), Avg. response
- Application list: each row has a colored status dot (blue=applied, orange=interview, green=offer, red=rejected), company name bold, role + date + badge in muted text, "Notes" button
- AI insight card at the bottom with pattern analysis text and "Dig deeper ↗" button

#### 4. Project vault
- "+ Add project" button top right
- Project rows: icon square (red tint bg), title bold, description muted, tags row (colored badges), "Edit" and "→ Resume" buttons
- "AI: write a case study ↗" button at the bottom

#### 5. Portfolio builder
- Template cards grid (2 columns): active template has red border accent + "Active" badge; inactive has "Preview" button
- Export buttons row: 3 buttons for Resume PDF, JSON Resume, Push to GitHub Pages (each with icon above text)
- Curated resources list: icon + title + URL + "Open" button per row

#### 6. Portfolio audit
- Score display: large number "6/10" in red, subtitle text
- 10-item checklist: each row has the check label + a small circle icon (✓ green, ✗ red, ! amber)
- "Fix with AI ↗" button at the bottom

#### 7. Peer review
- 2-column metrics: Reviews received, Reviews given (with "Give more to get more" sub-text)
- Review cards: left red border accent, muted metadata line (anonymous/named, context, date), body text
- "Pending reviews" section: avatar circle + name/context + "Review" red button

#### 8. HackTheBox
- HTB badge: dark `#111` background, `#9fef00` green text, username + rank, "Connected" pill
- 3-column metrics: Machines pwned, Challenges solved, CTF events
- Recent achievements list: skull emoji + achievement title, sub-text with detail + date, "In vault" or "Add write-up" badge
- "Also connect" grid: TryHackMe card + GitHub card, each with "Connect" button

---

### Components to build

**Badge variants:** red, green, blue, amber, gray, purple — all pill-shaped, small font
**Metric card:** gray surface, small uppercase label, large number, optional sub-text
**Tip row:** icon + main message + muted sub-text, gray surface background
**Project row:** icon square + title/desc/tags + action buttons
**App row:** status dot + company/role + button
**Audit row:** full-width label + status circle icon

---

### What NOT to do

- No gradients
- No heavy drop shadows
- No rounded sidebar
- No generic blue primary color — the accent is red
- Don't use `#000000` pure black — use `#1a1a1a`
- Don't use Tailwind's default purple or indigo — stick to the palette above
- Don't make it look like a SaaS dashboard template — it should feel student-built but polished

---

### Data / API notes for Lovable

- All API calls go to `NEXT_PUBLIC_API_URL` (FastAPI backend, already built)
- Auth via Supabase (`NEXT_PUBLIC_SUPABASE_URL` + `NEXT_PUBLIC_SUPABASE_ANON_KEY`)
- Resume upload: `POST /resume/upload` (multipart form, PDF only)
- Resume score: `POST /resume/score/{id}` with `{ industry: "cybersecurity" }`
- Projects: standard CRUD at `/projects`
- Applications: standard CRUD at `/applications`
- HTB sync: `POST /htb/sync`
- All routes require `Authorization: Bearer {supabase_jwt}` header

Use mock data for the initial build — wire up real API calls in a second pass.

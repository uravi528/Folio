-- folio database schema
-- Run this in your Supabase SQL editor
-- RLS is enabled on every table — users only see their own data

-- =====================
-- USERS (extends Supabase auth.users)
-- =====================
create table public.profiles (
  id uuid references auth.users(id) on delete cascade primary key,
  username text unique,
  full_name text,
  target_industries text[] default '{}',  -- e.g. ['cybersecurity', 'cloud']
  htb_username text,
  thm_username text,
  github_username text,
  streak_count int default 0,
  streak_last_updated date,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

alter table public.profiles enable row level security;
create policy "Users can view own profile" on public.profiles for select using (auth.uid() = id);
create policy "Users can update own profile" on public.profiles for update using (auth.uid() = id);
create policy "Users can insert own profile" on public.profiles for insert with check (auth.uid() = id);


-- =====================
-- RESUMES
-- =====================
create table public.resumes (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references public.profiles(id) on delete cascade not null,
  file_path text not null,            -- Supabase Storage path (private bucket)
  parsed_text text,                   -- Extracted plain text for AI analysis
  score int,                          -- 0-100 overall score
  score_breakdown jsonb,              -- { keywords: 60, impact: 45, format: 80, ... }
  gaps jsonb,                         -- Array of gap objects with suggestions
  last_scored_at timestamptz,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

alter table public.resumes enable row level security;
create policy "Users can manage own resumes" on public.resumes for all using (auth.uid() = user_id);


-- =====================
-- PROJECTS
-- =====================
create table public.projects (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references public.profiles(id) on delete cascade not null,
  title text not null,
  description text,
  long_description text,              -- Full case study write-up
  tools text[] default '{}',         -- e.g. ['Wireshark', 'Nmap', 'Python']
  tags text[] default '{}',          -- e.g. ['offensive-sec', 'forensics']
  github_url text,
  live_url text,
  status text default 'draft' check (status in ('draft', 'in-progress', 'complete')),
  portfolio_ready bool default false,
  on_resume bool default false,
  sort_order int default 0,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

alter table public.projects enable row level security;
create policy "Users can manage own projects" on public.projects for all using (auth.uid() = user_id);


-- =====================
-- JOB APPLICATIONS
-- =====================
create table public.applications (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references public.profiles(id) on delete cascade not null,
  company text not null,
  role text not null,
  location text,
  remote bool default false,
  applied_date date not null,
  status text default 'applied' check (status in ('applied', 'phone-screen', 'interview', 'offer', 'rejected', 'withdrawn')),
  source text,                        -- 'handshake', 'linkedin', 'direct', etc.
  job_url text,
  notes text,
  follow_up_date date,
  salary_range text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

alter table public.applications enable row level security;
create policy "Users can manage own applications" on public.applications for all using (auth.uid() = user_id);


-- =====================
-- PORTFOLIO CONFIGS
-- =====================
create table public.portfolios (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references public.profiles(id) on delete cascade not null,
  template text default 'terminal-dark' check (template in ('terminal-dark', 'minimal-light')),
  published bool default false,
  published_url text,
  custom_domain text,
  config jsonb default '{}',          -- Template-specific settings (colors, sections, etc.)
  audit_score int,
  audit_results jsonb,
  last_audited_at timestamptz,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

alter table public.portfolios enable row level security;
create policy "Users can manage own portfolio" on public.portfolios for all using (auth.uid() = user_id);


-- =====================
-- PEER REVIEWS
-- =====================
create table public.peer_reviews (
  id uuid default gen_random_uuid() primary key,
  -- Who is being reviewed
  reviewee_id uuid references public.profiles(id) on delete cascade not null,
  reviewee_resume_id uuid references public.resumes(id) on delete set null,
  -- Who wrote the review (nullable when anonymous display, but stored for moderation)
  reviewer_id uuid references public.profiles(id) on delete set null,
  reviewer_is_anonymous bool default true,
  reviewer_display_name text,         -- Only set if reviewer_is_anonymous = false
  reviewer_context text,              -- e.g. "CS grad student, NYU" — self-reported
  -- Review content
  body text not null,
  rating int check (rating between 1 and 5),
  status text default 'pending' check (status in ('pending', 'published', 'flagged', 'removed')),
  created_at timestamptz default now()
);

alter table public.peer_reviews enable row level security;
-- Reviewees see reviews on their own work
create policy "Reviewees see own reviews" on public.peer_reviews for select using (auth.uid() = reviewee_id);
-- Reviewers see reviews they wrote
create policy "Reviewers see own reviews" on public.peer_reviews for select using (auth.uid() = reviewer_id);
-- Anyone authenticated can insert a review (rate limited at API level)
create policy "Auth users can write reviews" on public.peer_reviews for insert with check (auth.uid() = reviewer_id);

-- NOTE: reviewer_id is NEVER sent to clients for anonymous reviews.
-- The API strips it before returning. RLS alone is not enough here —
-- the API must explicitly exclude reviewer_id from anonymous review queries.


-- =====================
-- HTB / CTF ACHIEVEMENTS
-- =====================
create table public.achievements (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references public.profiles(id) on delete cascade not null,
  source text not null check (source in ('hackthebox', 'tryhackme', 'ctf', 'manual')),
  title text not null,
  description text,
  achieved_at date,
  metadata jsonb default '{}',        -- Source-specific data (rank, room id, ctf name, etc.)
  imported_to_vault bool default false,
  project_id uuid references public.projects(id) on delete set null,
  created_at timestamptz default now()
);

alter table public.achievements enable row level security;
create policy "Users can manage own achievements" on public.achievements for all using (auth.uid() = user_id);


-- =====================
-- MILESTONES
-- =====================
create table public.milestones (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references public.profiles(id) on delete cascade not null,
  key text not null,                  -- 'resume_uploaded', 'first_project', 'portfolio_published', etc.
  completed_at timestamptz,
  unique(user_id, key)
);

alter table public.milestones enable row level security;
create policy "Users can manage own milestones" on public.milestones for all using (auth.uid() = user_id);


-- =====================
-- JD CACHE (not user-specific — shared, no RLS)
-- =====================
create table public.jd_cache (
  id uuid default gen_random_uuid() primary key,
  industry text not null,             -- 'cybersecurity', 'cloud', 'grc'
  title text not null,
  company text,
  description_text text not null,
  keywords text[] default '{}',
  source text,                        -- 'handshake', 'usajobs', 'linkedin'
  source_url text,
  scraped_at timestamptz default now(),
  expires_at timestamptz default now() + interval '7 days'
);

-- No RLS — this is shared cache data, read-only for users
create policy "Anyone can read JD cache" on public.jd_cache for select using (true);
alter table public.jd_cache enable row level security;

-- Index for fast industry filtering
create index jd_cache_industry_idx on public.jd_cache(industry);
create index jd_cache_expires_idx on public.jd_cache(expires_at);


-- =====================
-- TRIGGERS: updated_at
-- =====================
create or replace function public.set_updated_at()
returns trigger as $$
begin
  new.updated_at = now();
  return new;
end;
$$ language plpgsql;

create trigger set_updated_at before update on public.profiles for each row execute function public.set_updated_at();
create trigger set_updated_at before update on public.resumes for each row execute function public.set_updated_at();
create trigger set_updated_at before update on public.projects for each row execute function public.set_updated_at();
create trigger set_updated_at before update on public.applications for each row execute function public.set_updated_at();
create trigger set_updated_at before update on public.portfolios for each row execute function public.set_updated_at();

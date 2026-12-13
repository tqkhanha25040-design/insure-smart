create table if not exists public.leaderboard_scores (
    submission_id uuid primary key,
    nickname text not null,
    score numeric(8, 1) not null check (score >= 0),
    created_at timestamptz not null default now()
);

alter table public.leaderboard_scores enable row level security;

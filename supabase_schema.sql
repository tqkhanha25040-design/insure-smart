create table if not exists public.leaderboard_scores (
    submission_id uuid primary key,
    nickname text not null,
    score numeric(8, 1) not null check (score >= 0),
    duration_ms integer check (duration_ms between 0 and 240000),
    created_at timestamptz not null default now()
);

alter table public.leaderboard_scores
    add column if not exists duration_ms integer
    check (duration_ms between 0 and 240000);

alter table public.leaderboard_scores enable row level security;

grant usage on schema public to service_role;
grant select, insert, update on table public.leaderboard_scores to service_role;

-- AKRAM AI COMEDY STUDIO: project characters
-- Run once in Supabase SQL Editor. Uses the existing comedy_projects and user_profiles auth model.
create table if not exists public.comedy_characters (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  project_id uuid not null,
  name text not null check (char_length(name) between 1 and 80),
  role text not null default 'Supporting',
  description text not null default '',
  voice text not null default 'hi-IN-MadhurNeural',
  image_url text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists comedy_characters_project_idx
  on public.comedy_characters(user_id, project_id, created_at);
alter table public.comedy_characters enable row level security;
drop policy if exists "Users can view own comedy characters" on public.comedy_characters;
create policy "Users can view own comedy characters" on public.comedy_characters
  for select to authenticated using (auth.uid() = user_id);
drop policy if exists "Users can add own comedy characters" on public.comedy_characters;
create policy "Users can add own comedy characters" on public.comedy_characters
  for insert to authenticated with check (auth.uid() = user_id);
drop policy if exists "Users can update own comedy characters" on public.comedy_characters;
create policy "Users can update own comedy characters" on public.comedy_characters
  for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);
drop policy if exists "Users can delete own comedy characters" on public.comedy_characters;
create policy "Users can delete own comedy characters" on public.comedy_characters
  for delete to authenticated using (auth.uid() = user_id);

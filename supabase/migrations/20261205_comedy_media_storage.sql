-- AKRAM AI COMEDY STUDIO: private durable project media storage
-- Run once in Supabase SQL Editor after the existing project tables are present.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'comedy-media',
  'comedy-media',
  false,
  52428800,
  array['video/mp4','audio/mpeg','audio/wav','audio/x-wav','audio/mp4','audio/ogg','audio/aac','image/png','image/jpeg','image/webp','application/x-subrip','text/plain']
)
on conflict (id) do update set
  public = false,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "Project owners read comedy media" on storage.objects;
create policy "Project owners read comedy media"
on storage.objects for select to authenticated
using (
  bucket_id = 'comedy-media'
  and (storage.foldername(name))[1] = auth.uid()::text
  and exists (
    select 1 from public.comedy_projects p
    where p.id::text = (storage.foldername(name))[2]
      and p.user_id = auth.uid()
  )
);

drop policy if exists "Project owners upload comedy media" on storage.objects;
create policy "Project owners upload comedy media"
on storage.objects for insert to authenticated
with check (
  bucket_id = 'comedy-media'
  and (storage.foldername(name))[1] = auth.uid()::text
  and exists (
    select 1 from public.comedy_projects p
    where p.id::text = (storage.foldername(name))[2]
      and p.user_id = auth.uid()
  )
);

drop policy if exists "Project owners update comedy media" on storage.objects;
create policy "Project owners update comedy media"
on storage.objects for update to authenticated
using (
  bucket_id = 'comedy-media'
  and (storage.foldername(name))[1] = auth.uid()::text
  and exists (
    select 1 from public.comedy_projects p
    where p.id::text = (storage.foldername(name))[2]
      and p.user_id = auth.uid()
  )
)
with check (
  bucket_id = 'comedy-media'
  and (storage.foldername(name))[1] = auth.uid()::text
  and exists (
    select 1 from public.comedy_projects p
    where p.id::text = (storage.foldername(name))[2]
      and p.user_id = auth.uid()
  )
);

drop policy if exists "Project owners delete comedy media" on storage.objects;
create policy "Project owners delete comedy media"
on storage.objects for delete to authenticated
using (
  bucket_id = 'comedy-media'
  and (storage.foldername(name))[1] = auth.uid()::text
  and exists (
    select 1 from public.comedy_projects p
    where p.id::text = (storage.foldername(name))[2]
      and p.user_id = auth.uid()
  )
);

-- Review and apply through the connected Supabase SQL executor.
-- Safe for existing rows: NULL auth_user_id values remain valid and are not changed.

drop index if exists public.learners_auth_user_id_unique;
create unique index if not exists learners_auth_user_id_unique on public.learners (auth_user_id);

create or replace function public.handle_new_auth_learner()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.learners (learner_id, display_name, email, auth_user_id)
  values (
    'learner_' || new.id::text,
    coalesce(nullif(trim(new.raw_user_meta_data ->> 'display_name'), ''), split_part(new.email, '@', 1), 'Learner'),
    new.email,
    new.id
  )
  on conflict (auth_user_id) do update
    set email = excluded.email,
        updated_at = now();
  return new;
end;
$$;

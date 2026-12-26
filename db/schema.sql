-- Rounds landing page: pre-launch registrations. Own database (rounds_leads) inside the existing
-- PostgreSQL server; it shares nothing with the app's database.
-- Re-runnable: creates what is missing, never drops data.
\set ON_ERROR_STOP on

create schema if not exists api;

create table if not exists api.leads (
  id            uuid primary key default gen_random_uuid(),
  created_at    timestamptz not null default now(),
  name          text not null check (char_length(name) between 2 and 80),
  phone         text not null unique check (phone ~ '^01[0125][0-9]{8}$'),
  role          text not null check (role in ('car_owner', 'partner')),
  from_place    text not null check (char_length(from_place) between 2 and 80),
  to_place      text not null check (char_length(to_place) between 2 and 80),
  is_adult      boolean not null check (is_adult),
  consent       boolean not null check (consent),
  consent_text  text not null check (char_length(consent_text) between 10 and 500),
  language      text not null default 'ar' check (language in ('ar', 'en')),
  source        text check (char_length(source) <= 300),
  contacted_at  timestamptz,
  notes         text
);

-- The web form may only add a row: no reading, no changing, no deleting.
revoke all on schema api from public;
revoke all on api.leads from public;
grant usage on schema api to leads_anon;
grant insert (name, phone, role, from_place, to_place, is_adult, consent, consent_text, language, source)
  on api.leads to leads_anon;

-- Date of birth (added 2026-12-12). Must be 18 or older on the day of registering, by Cairo dates.
alter table api.leads add column if not exists birth_date date;
do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'leads_birth_date_adult') then
    alter table api.leads add constraint leads_birth_date_adult check (
      birth_date is null or (birth_date >= date '1900-01-01'
        and birth_date <= ((created_at at time zone 'Africa/Cairo')::date - interval '18 years')::date));
  end if;
  if not exists (select 1 from api.leads where birth_date is null) then
    alter table api.leads alter column birth_date set not null;
  end if;
end $$;
grant insert (birth_date) on api.leads to leads_anon;

-- Gender as stated by the person (added 2026-12-12): decides who can join women-only Rounds.
alter table api.leads add column if not exists gender text;
do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'leads_gender_check') then
    alter table api.leads add constraint leads_gender_check check (gender is null or gender in ('male','female'));
  end if;
  if not exists (select 1 from api.leads where gender is null) then
    alter table api.leads alter column gender set not null;
  end if;
end $$;
grant insert (gender) on api.leads to leads_anon;

-- Registrations page (/leads/, behind a password at the landing Nginx, added 2026-12-12):
-- reads every row and can only mark a person as contacted or write a note. No insert, no delete.
grant usage on schema api to leads_reader;
grant select on api.leads to leads_reader;
grant update (contacted_at, notes) on api.leads to leads_reader;
do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'leads_notes_len') then
    alter table api.leads add constraint leads_notes_len check (notes is null or char_length(notes) <= 500);
  end if;
end $$;
notify pgrst, 'reload schema';

-- Commute times and a referral code (added 2026-12-16). Times are optional whole hours ("07:00");
-- they help match people by hand. ref_code is a random 6-character code shown in the person's
-- "send to a neighbour" WhatsApp link (?src=ref_<code>), so we can see who brought whom.
alter table api.leads add column if not exists depart_time text;
alter table api.leads add column if not exists return_time text;
alter table api.leads add column if not exists ref_code text;
do $$ begin
  if not exists (select 1 from pg_constraint where conname in ('leads_depart_time_fmt', 'leads_depart_time_hhmm')) then
    alter table api.leads add constraint leads_depart_time_fmt check (depart_time is null or depart_time ~ '^([01][0-9]|2[0-3]):00$');
  end if;
  if not exists (select 1 from pg_constraint where conname in ('leads_return_time_fmt', 'leads_return_time_hhmm')) then
    alter table api.leads add constraint leads_return_time_fmt check (return_time is null or return_time ~ '^([01][0-9]|2[0-3]):00$');
  end if;
  if not exists (select 1 from pg_constraint where conname = 'leads_ref_code_fmt') then
    alter table api.leads add constraint leads_ref_code_fmt check (ref_code is null or ref_code ~ '^[a-z0-9]{6}$');
  end if;
end $$;
create unique index if not exists leads_ref_code_key on api.leads (ref_code) where ref_code is not null;
grant insert (depart_time, return_time, ref_code) on api.leads to leads_anon;
notify pgrst, 'reload schema';

-- A code for everyone who registered before codes existed (added 2026-12-22), so each person has
-- an invite link. Same alphabet as the form (no l, o, 0, 1). Only fills empty ones.
do $$
declare r record; c text; abc constant text := 'abcdefghijkmnpqrstuvwxyz23456789';
begin
  for r in select id from api.leads where ref_code is null loop
    loop
      select string_agg(substr(abc, 1 + get_byte(uuid_send(gen_random_uuid()), 15) % 32, 1), '') into c from generate_series(1, 6);
      exit when not exists (select 1 from api.leads where ref_code = c);
    end loop;
    update api.leads set ref_code = c where id = r.id;
  end loop;
end $$;

-- Claude analysis (added 2026-12-18). The worker (role leads_ai) reads only where people go, when,
-- their role and gender: never name, phone, birth date or notes. It writes an area for each place
-- someone typed (place_ai) and a daily report (ai_reports). The registrations page reads both.
create table if not exists api.place_ai (
  place       text primary key check (char_length(place) between 1 and 120),
  area        text not null check (char_length(area) between 1 and 60),
  zone        text not null check (char_length(zone) between 1 and 60),
  confidence  real not null default 0 check (confidence between 0 and 1),
  model       text not null,
  updated_at  timestamptz not null default now()
);
create table if not exists api.ai_reports (
  id          bigserial primary key,
  created_at  timestamptz not null default now(),
  model       text not null,
  body        text not null check (char_length(body) <= 20000),
  stats       jsonb not null,
  cost_usd    numeric(10,4) not null default 0,
  trigger     text not null default 'manual' check (trigger in ('manual','daily'))
);
grant usage on schema api to leads_ai;
grant select (role, gender, from_place, to_place, depart_time, return_time, created_at) on api.leads to leads_ai;
grant select, insert, update on api.place_ai to leads_ai;
grant select, insert on api.ai_reports to leads_ai;
grant usage on sequence api.ai_reports_id_seq to leads_ai;
grant select on api.place_ai, api.ai_reports to leads_reader;
notify pgrst, 'reload schema';

-- Hadi's follow-up (added 2026-12-23): ten minutes after he sends someone the form link he asks one yes/no
-- question: did this chat's link, or this chat's own number, register? Each chat's link carries its own
-- random code (?src=hadi_<channel>_<code>). The answer is only true or false, never a row. PostgREST is
-- reachable inside the Docker network only; the landing Nginx passes nothing but the insert.
create or replace function api.is_registered(p_code text default null, p_phone text default null)
returns boolean language sql stable security definer set search_path = pg_catalog, pg_temp as $$
  select exists (select 1 from api.leads
                 where (p_code ~ '^[a-z0-9]{8}$' and source ~ ('^hadi_[a-z]{2}_' || p_code || '$'))
                    or (p_phone ~ '^01[0125][0-9]{8}$' and phone = p_phone))
$$;
revoke all on function api.is_registered(text, text) from public;
grant execute on function api.is_registered(text, text) to leads_anon;
notify pgrst, 'reload schema';

-- Times told to Hadi on WhatsApp land in the registration itself (added 2026-12-24). Until now they stayed in
-- campaign.jsonl in his data folder. Minutes are allowed («7:50»); the website form still offers whole hours.
-- times_said keeps the person's own words («من ٧ ل ٧ ونص»), for a range or an answer nobody could read.
alter table api.leads add column if not exists times_said text;
alter table api.leads add column if not exists times_at timestamptz;
do $$ begin
  if exists (select 1 from pg_constraint where conname = 'leads_depart_time_fmt') then
    alter table api.leads drop constraint leads_depart_time_fmt;
  end if;
  if exists (select 1 from pg_constraint where conname = 'leads_return_time_fmt') then
    alter table api.leads drop constraint leads_return_time_fmt;
  end if;
  if not exists (select 1 from pg_constraint where conname = 'leads_depart_time_hhmm') then
    alter table api.leads add constraint leads_depart_time_hhmm check (depart_time is null or depart_time ~ '^([01][0-9]|2[0-3]):[0-5][0-9]$');
  end if;
  if not exists (select 1 from pg_constraint where conname = 'leads_return_time_hhmm') then
    alter table api.leads add constraint leads_return_time_hhmm check (return_time is null or return_time ~ '^([01][0-9]|2[0-3]):[0-5][0-9]$');
  end if;
  if not exists (select 1 from pg_constraint where conname = 'leads_times_said_len') then
    alter table api.leads add constraint leads_times_said_len check (times_said is null or char_length(times_said) <= 300);
  end if;
end $$;

-- The two doors Hadi uses, by the person's registration code. Like is_registered they are reachable inside the
-- Docker network only. The first gives the trip and nothing about who the person is; the second changes the two
-- times and nothing else, and a part the person did not mention keeps its old value.
create or replace function api.lead_trip(p_ref text)
returns json language sql stable security definer set search_path = pg_catalog, pg_temp as $$
  select json_build_object('from', from_place, 'to', to_place, 'depart', depart_time, 'return', return_time)
  from api.leads where p_ref ~ '^[a-z0-9]{6}$' and ref_code = p_ref
$$;
create or replace function api.set_trip_times(p_ref text, p_depart text, p_return text, p_said text)
returns boolean language plpgsql volatile security definer set search_path = pg_catalog, pg_temp as $$
begin
  if p_ref is null or p_ref !~ '^[a-z0-9]{6}$' then return false; end if;
  update api.leads set depart_time = coalesce(p_depart, depart_time), return_time = coalesce(p_return, return_time),
                       times_said = left(p_said, 300), times_at = now()
  where ref_code = p_ref;
  return found;
end $$;
revoke all on function api.lead_trip(text) from public;
revoke all on function api.set_trip_times(text, text, text, text) from public;
grant execute on function api.lead_trip(text) to leads_anon;
grant execute on function api.set_trip_times(text, text, text, text) to leads_anon;
notify pgrst, 'reload schema';

-- What happens on WhatsApp, on the registration (added 2026-12-26, owner: «اللي بيحصل ف الواتس يسمع ف الموقع»).
-- When we last wrote to the person, when they last wrote to us, and their own words when they say something in their
-- registration changed. Hadi writes it by the SHA-256 of the person's number or by his own link's code; like is_registered, reachable
-- inside the Docker network only, and it answers nothing. Never the messages themselves.
alter table api.leads add column if not exists wa_out_at timestamptz;
alter table api.leads add column if not exists wa_in_at timestamptz;
alter table api.leads add column if not exists wa_said text;
do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'leads_wa_said_len') then
    alter table api.leads add constraint leads_wa_said_len check (wa_said is null or char_length(wa_said) <= 300);
  end if;
end $$;
create or replace function api.wa_seen(p_who text default null, p_code text default null, p_in boolean default false,
                                       p_out boolean default false, p_said text default null)
returns void language sql volatile security definer set search_path = pg_catalog, pg_temp as $$
  update api.leads set wa_in_at = case when p_in then now() else wa_in_at end,
                       wa_out_at = case when p_out then now() else wa_out_at end,
                       wa_said = coalesce(left(nullif(btrim(p_said), ''), 300), wa_said)
  where (p_who ~ '^[0-9a-f]{64}$' and encode(sha256(convert_to(phone, 'UTF8')), 'hex') = p_who)
     or (p_code ~ '^[a-z0-9]{8}$' and source ~ ('^hadi_[a-z]{2}_' || p_code || '$'))
$$;
revoke all on function api.wa_seen(text, text, boolean, boolean, text) from public;
grant execute on function api.wa_seen(text, text, boolean, boolean, text) to leads_anon;
grant update (wa_said) on api.leads to leads_reader;
notify pgrst, 'reload schema';

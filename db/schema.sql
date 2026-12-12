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

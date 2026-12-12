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

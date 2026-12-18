-- Run against the "postgres" database as the server superuser. :'pw' is the authenticator password.
\set ON_ERROR_STOP on
select 'create database rounds_leads' where not exists (select from pg_database where datname = 'rounds_leads')\gexec
do $$ begin
  if not exists (select from pg_roles where rolname = 'leads_anon') then create role leads_anon nologin; end if;
  if not exists (select from pg_roles where rolname = 'leads_authenticator') then create role leads_authenticator login noinherit; end if;
  if not exists (select from pg_roles where rolname = 'leads_reader') then create role leads_reader nologin; end if;
end $$;
alter role leads_authenticator password :'pw';
grant leads_anon to leads_authenticator;
grant leads_reader to leads_authenticator;
revoke all on database rounds_leads from public;
grant connect on database rounds_leads to leads_authenticator;
-- Claude analysis worker (added 2026-12-18): reads places/times/roles only (never names or phones).
do $$ begin
  if not exists (select from pg_roles where rolname = 'leads_ai') then create role leads_ai nologin; end if;
end $$;
grant leads_ai to leads_authenticator;

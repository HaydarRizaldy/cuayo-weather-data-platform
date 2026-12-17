-- 003: least-privilege read-only role for the dashboard (PRD §4). It may read the dbt
-- marts and nothing else: no raw, ops, staging or intermediate data, and no writes.
-- The password is set outside migrations (scripts/set_reader_password.py) so no secret
-- lives in the repo; until then the role cannot log in.
do $$
begin
    if not exists (select 1 from pg_roles where rolname = 'cuayo_reader') then
        create role cuayo_reader nologin;
    end if;
end $$;

create schema if not exists marts;
grant usage on schema marts to cuayo_reader;
grant select on all tables in schema marts to cuayo_reader;
-- Tables/views dbt creates later (owned by the migration/dbt role) are readable too.
alter default privileges in schema marts grant select on tables to cuayo_reader;

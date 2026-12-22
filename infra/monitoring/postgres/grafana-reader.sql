\getenv password GRAFANA_DB_PASSWORD

SELECT 'CREATE ROLE grafana_reader' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'grafana_reader') \gexec

ALTER ROLE grafana_reader WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE CONNECTION LIMIT 5 PASSWORD :'password';
ALTER ROLE grafana_reader SET default_transaction_read_only = on;
ALTER ROLE grafana_reader SET statement_timeout = '10s';

GRANT SELECT (user_id, kind, occurred_at, target_id, keyword, result_count) ON activity_events TO grafana_reader;
GRANT SELECT (id, source_title) ON contests TO grafana_reader;

#!/bin/sh
# Creates the unprivileged runtime role before the API starts.
# The owner role is the POSTGRES_USER created by the postgres image.
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-SQL
    DO \$\$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'acos_app') THEN
            CREATE ROLE acos_app LOGIN PASSWORD '${ACOS_APP_PASSWORD}'
                NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
        END IF;
    END
    \$\$;
SQL

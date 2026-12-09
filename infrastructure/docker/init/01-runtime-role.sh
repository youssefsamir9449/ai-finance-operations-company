#!/bin/sh
# Creates the unprivileged database roles before the API starts.
#
# TIS-001 Part 5.3 asks for five separate roles: migration (the owner the
# postgres image creates), application runtime, read-only reporting, backup and
# restricted integration. The last three are created only when their password
# is supplied, so no credential is ever committed.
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

if [ -n "${ACOS_REPORTING_PASSWORD}" ]; then
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-SQL
        DO \$\$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'acos_reporting') THEN
                CREATE ROLE acos_reporting LOGIN PASSWORD '${ACOS_REPORTING_PASSWORD}'
                    NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
            END IF;
        END
        \$\$;
SQL
fi

if [ -n "${ACOS_BACKUP_PASSWORD}" ]; then
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-SQL
        DO \$\$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'acos_backup') THEN
                CREATE ROLE acos_backup LOGIN PASSWORD '${ACOS_BACKUP_PASSWORD}'
                    NOSUPERUSER NOCREATEDB NOCREATEROLE;
            END IF;
        END
        \$\$;
SQL
fi

if [ -n "${ACOS_INTEGRATION_PASSWORD}" ]; then
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-SQL
        DO \$\$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'acos_integration') THEN
                CREATE ROLE acos_integration LOGIN PASSWORD '${ACOS_INTEGRATION_PASSWORD}'
                    NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
            END IF;
        END
        \$\$;
SQL
fi

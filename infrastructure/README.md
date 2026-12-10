Deployment, database, monitoring, backup and security assets (TIS-001 Part 3.1).

`infrastructure/docker/init/` holds the PostgreSQL role bootstrap used by `docker-compose.yml`. `infrastructure/dev/` holds the local no-Docker helpers (`boot.py`, `start.sh`, `watchdog.py`). Everything else here is a placeholder marked as such.

*(Annotation added 2026-12-11: the accepted target architecture — central platform plus independently provisioned ERPNext Site and database per customer, per-Site secrets, backups, provisioning and monitoring — is documented as unimplemented target state in `docs/deployment-config.md` ("The accepted ERPNext architecture") and section 6 of `docs/architecture/master-architecture-blueprint.md`. Nothing beyond the role bootstrap and the dev helpers exists.)*

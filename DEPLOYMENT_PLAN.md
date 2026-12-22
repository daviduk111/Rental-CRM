# Oracle Cloud deployment plan

Status: planning only. No SSH session, server command, install, service change, firewall change, port allocation, or Nginx edit has been performed.

## Local configuration findings

- The application currently defaults to SQLite and now accepts `DATABASE_URL`; PostgreSQL can be selected with `postgresql+psycopg://...`.
- There is no Dockerfile, Compose file, production ASGI configuration, Nginx configuration, or backup script yet. Alembic migration configuration and a `/healthz` endpoint are present; migrations must be run before startup.
- The noted private key path is `~/.ssh/oracle_recovery_2026`, but it was not present/readable in this environment; the server host/IP was also not supplied. SSH reachability could not be checked. Do not copy or disclose the private key.
- Local `.venv` binary requires `GLIBC_2.38` while the system Python is 3.10; build any deployment image on a compatible base rather than copying this environment.

## Required server diagnosis (read-only)

Before planning ports or touching configuration, obtain the public IP/hostname and confirm access to the named key. With approval to run read-only diagnostics, inspect:

1. OS/version, architecture, available disk/memory, current uptime.
2. Listening TCP/UDP ports and their owning processes.
3. Existing Docker containers, Compose projects, networks, volumes, and images.
4. Existing Nginx sites/enabled configs and active listeners.
5. Firewall rules and cloud security-list rules without changing them.
6. Existing PostgreSQL services/databases and backup routines without reading application data.
7. DNS records and whether a dedicated subdomain can point to this server.

Record results before selecting a deployment port or database location. Never stop/recreate existing services, reuse their names/volumes, overwrite their config, or open firewall rules as part of diagnosis.

## Proposed isolated layout

- Deploy under a new dedicated directory such as `/opt/rentalcrm` only after verifying it does not already exist and getting the deployment go-ahead.
- Use uniquely named Compose project, service, network, and named volume (for example project `rentalcrm` and volume `rentalcrm_pgdata`). Do not use generic container names.
- Bind the app and PostgreSQL to a private Compose network. PostgreSQL should not publish a host port. Publish the app only on a free loopback port chosen after server inspection.
- Store production secrets in a restricted env file outside the repository with owner-only permissions. Keep `.env.example` as placeholders only.
- Use PostgreSQL with Alembic migrations `0001` through `0004`. Migration `0003` enables `btree_gist` and rejects overlapping active rentals at the database layer. Backups should use `pg_dump` to a separate restricted backup directory, with a documented retention schedule and restore verification.
- Run the prepared integration test with `TEST_DATABASE_URL` against the migrated PostgreSQL service before staging. The test must report one success and one conflict for parallel overlapping requests and successful adjacent reservations.
- Payment records are internal ledger entries only. They enforce paid/refunded totals but do not call a payment provider.
- The current rate limiter is process-local. Use a shared Redis-backed limiter before running multiple application workers.
- Configure Nginx as a separate site file for a dedicated subdomain and reverse-proxy to the selected loopback port. Validate the complete Nginx config before reload; only reload after confirming no other site is affected and with explicit authorization.
- Obtain HTTPS with Certbot/Let's Encrypt only after DNS and inbound reachability are confirmed and the required firewall/security-list change is approved by the owner.
- Use container restart policy `unless-stopped` or a dedicated systemd unit after verifying existing host conventions. Add health checks and logs without rotating or changing other projects' logs.

## Deployment sequence after separate approval

1. Finish remaining blockers in `PROJECT_AUDIT.md`: real PostgreSQL concurrency test, shared rate limiting, audit logging, clean-environment smoke tests, and production settings.
2. Build a minimal image as non-root, pin dependencies, and provide an app health endpoint.
3. Review `docker compose config` locally with secrets redacted.
4. Re-run server inventory and choose only verified free names, paths, and port.
5. Create the new deployment directory and dedicated Compose resources; do not modify existing resources.
6. Apply schema migrations and deploy app behind the isolated local listener.
7. Validate health and application behavior, then configure the dedicated Nginx site and HTTPS.
8. Set up and test encrypted/off-host backups and restore procedure.
9. Monitor logs, disk, certificate renewal, database backups, and service health.

## Owner inputs needed before deployment work

- Oracle host/IP and confirmation that the provided key is the intended SSH key.
- DNS name/subdomain for RentalCRM.
- Approval for any firewall/cloud security-list changes if required.
- Approval to create the dedicated directory and new container/volume/network resources after read-only inventory.
- Backup destination, retention requirement, and whether data residency constraints apply.

Do not run remote commands that install packages or start services until these details and a deployment approval are available.

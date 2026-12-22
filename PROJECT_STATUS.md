# Project status

Updated: 2026-12-22

## Summary

The workspace contains an early FastAPI/Jinja equipment rental application. Some user-visible pages and basic CRUD exist, but the project is not ready for internet-facing production or a verified public GitHub release.

## Completed in this pass

- Audited project structure, backend, API routes, models, templates, browser JavaScript, dependencies, tests, and local deployment inputs.
- Fixed broken rental CRUD wiring and the admin return URL.
- Added request schemas and basic validation, consistent return behavior, calculated rental totals, environment-driven database URL, and server-side optional Telegram settings.
- Added API tests and project setup/API/deployment documentation.
- Added bearer-token authentication with hashed passwords and `admin`/`staff` roles. Management routes and `/admin` now require an authenticated role; public catalog and order intake remain available.
- Added date-range overlap checks, allowed adjacent future reservations, refreshed current availability from active reservations, and added tests for conflicts.
- Added Alembic configuration and an idempotent initial migration. Tested clean and legacy SQLite upgrade paths using temporary copies.
- Added a follow-up migration to normalize nullable legacy availability flags; the local database is now at Alembic head and `alembic check` reports no pending model changes.
- Added a PostgreSQL GiST exclusion constraint migration (`btree_gist` + half-open `tsrange`) so concurrent overlapping active reservations are rejected at the database layer.
- Added payment records linked to orders with fixed-precision amounts, statuses, methods, timestamps, overpayment/refund invariants, and admin-only refunds.
- Added endpoint-specific in-memory rate limits for login, registration/bootstrap, public orders, repair, and reviews, plus CSRF checks for cookie-authenticated admin actions.
- Serialized the bootstrap-admin check with a database transaction lock to prevent concurrent first-admin races on PostgreSQL and SQLite.
- Added a separate `pytest.mark.integration` PostgreSQL concurrency test. It verifies one winner/one conflict for parallel reservations and allows adjacent reservations.
- Added `NOTICE.md` with third-party license notes; removed the unverified project `LICENSE`, removed external product photographs and personal/location references, and added a neutral local tool placeholder.
- Added security response headers, stronger request validation, bounded list endpoints, safe duplicate handling, and protected historical inventory from deletion.
- Added a cookie-backed admin login page and `/healthz` endpoint for operational checks.

## Verification

- `python3 -m compileall -q app`: passed with system Python 3.10.
- Final static checks passed: `compileall` for application/tests/migrations, `node --check static/js/main.js`, and `alembic check` with no pending operations. A clean temporary SQLite database upgraded successfully through Alembic revision `0004_payment_records`.
- `python3 -m pytest -q`: passed, 10 tests and skipped 1 PostgreSQL integration test because `TEST_DATABASE_URL` is not configured. The local suite uses an in-process ASGI transport because the installed global `anyio 4.14.1` worker-thread portal hangs under this Python 3.10 sandbox even for a minimal FastAPI application. Project requirements pin `anyio<4` for a compatible clean install.
- `python3 -m pytest -m integration -q`: the PostgreSQL test is prepared but not executed here because no real PostgreSQL service/`TEST_DATABASE_URL` is available.
- PostgreSQL 14 client/server binaries are present locally, but an isolated temporary cluster could not start because this sandbox forbids TCP and Unix-domain socket creation (`operation not permitted`). The concurrency test therefore remains unverified against a real PostgreSQL server here; this was an environment restriction, not a claimed test pass.
- Clean Python 3.10 venv creation passed, but `pip install -r requirements.txt` could not reach PyPI because DNS/network access is unavailable. The isolated dependency install is therefore unverified.
- The active interpreter is Python 3.10.12. The host has FastAPI 0.135.1, SQLAlchemy 2.0.47, Alembic 1.18.4, Pydantic 2.12.5, and HTTPX 0.28.1; it has AnyIO 4.14.1 despite the project pin of `<4`, and the required `psycopg` package is not installed. These host versions are not evidence of a clean requirements install.
- Uvicorn reported successful startup and application startup completion. A loopback `curl` from this managed sandbox could not connect to the child server process, so an external HTTP smoke response is not marked as passed; the ASGI endpoint tests are the verified HTTP-level checks.
- The workspace `.venv` interpreter cannot start on this host because it requires `GLIBC_2.38`, unavailable in the host runtime. System Python 3.10 can import the app.
- `pip check` reports an unrelated global environment conflict: installed `watchgod 0.8.2` requires `anyio<4`, while the host has `anyio 4.14.1`. The project's requirements now explicitly resolve `anyio<4`; the host environment was not modified.
- The original `.git` metadata cannot provide Git status: it is an empty/unusable read-only directory, so repository history cannot be recovered from it.
- Release preparation created a separate Git metadata store at `/tmp/rentalcrm4-git-metadata` because the workspace-mounted `.git` cannot be modified (`read-only`/`cross-device` restriction). That metadata is initialized on branch `main` with the requested `origin` URL, and a staged first-commit candidate was inspected; no commit or push was made.
- The staged first-commit candidate contains 49 source/documentation files. It excludes `.env`, local databases, virtual environments, caches, `app/routers/Google Gemini_files/`, and `static/brands/` through `.gitignore`. The original excluded assets remain on disk.
- The release cleanup replaced all 79 product image URLs in `init_db.py`, removed Visa/Mastercard logos, the specific Google Maps embed, unconfirmed social links, and the `RENTAL PRO` copyright statement. README now documents AI-assisted development and the absence of a project license.
- The Oracle host was not contacted. The supplied SSH details contain no host/IP, and no remote commands, installs, or changes were performed.
- The SSH key file was not present/readable at the stated `~/.ssh/oracle_recovery_2026` path in this environment, so SSH availability could not be established.
- A production-settings guard check passed: importing settings with `APP_ENV=production` and no `SECRET_KEY` fails closed.

## Current blockers

1. Run the prepared PostgreSQL concurrency test against a real migrated PostgreSQL service.
2. Add payment-provider integration only if a real online payment workflow is required; payment records are now implemented.
3. Run the pinned requirements in a clean Python 3.10 environment and perform a production smoke test after Alembic migration.
4. Move the in-memory rate limiter to a shared store for multi-worker production and add a complete audit log.
5. Confirm the project copyright holder and select a project license before publication; excluded brand/Google assets remain unavailable for release.
6. Recreate standard in-project `.git` metadata in a normal writable checkout (the current `/tmp` metadata path is a sandbox workaround) and review the staged/publishable contents.

## Readiness

- GitHub: **not ready for publication** until the owner confirms copyright holder/license terms and reviews the remaining third-party dependency notices. No project `LICENSE` is currently granted.
- Staging: **conditionally ready** after installing pinned dependencies in a clean environment, running Alembic, and executing the PostgreSQL integration test.
- Production: **not ready**. Core blockers are reduced, but PostgreSQL concurrency testing, clean-environment smoke testing, shared rate limiting, audit logging, and asset/license review remain.
- Publication and deployment: not performed.

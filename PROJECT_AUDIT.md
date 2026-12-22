# RentalCRM project audit

Audit performed 2026-12-22 from the workspace contents. No production server was changed. The original `.git` is an empty read-only directory, so repository history cannot be recovered. A separate temporary metadata store was initialized on `main` with the requested remote only for release dry-run inspection; no commit or push was performed.

## Current state

- A single FastAPI application serves HTML through Jinja2 and mounts local static assets. API routers cover tools, clients, orders, rentals, reviews, and basic stats.
- SQLAlchemy models define tools, clients, orders, reviews, users, and payment records. The default database is a local SQLite file; database URL selection is environment based. Alembic now owns schema creation and upgrades; the application no longer mutates schema at import time.
- `init_db.py` contains a sample catalog seeder. The workspace contains `rental_base.db`; its contents were not inspected because it may hold real client/order data.
- The browser has catalog, order-form, repair-form, and localStorage review code. Order submissions go to the backend. Repair requests now go to a typed backend endpoint and are forwarded to Telegram only when server environment credentials are configured; requests are not persisted.
- User authentication and admin/staff role checks are now present for admin, inventory, clients, rentals, stats, order management, and payments APIs. Public catalog reads and public order/repair entry points remain intentionally unauthenticated. Payment provider integration and equipment category entities are still absent.
- The `tests` directory now contains ten isolated API tests plus a PostgreSQL concurrency integration test. The local suite uses an in-process ASGI transport because the host's anyio worker-thread portal hangs; all ten local tests pass with system Python 3.10.

## Findings and severity

| Severity | Finding | Evidence / impact |
| --- | --- | --- |
| Resolved | Admin and management APIs had no authentication or authorization. | Added signed bearer tokens, password hashing, user roles, bootstrap admin registration, protected admin HTML, and admin/staff route checks. Public order and review routes still need abuse controls. |
| Resolved with validation caveat | Rental dates and availability were not modeled for overlapping bookings. | Added interval overlap checks, half-open boundary semantics, future non-overlap support, row locking where supported, and a PostgreSQL GiST exclusion constraint. A real PostgreSQL load/concurrency test is still recommended before launch. |
| High | Existing router/CRUD mismatch made rentals fail. | Rental router called missing CRUD methods and had unreachable code. CRUD was consolidated, lifecycle endpoints now share consistent methods, and missing tool/client/date cases are checked. |
| High | The admin page posted to a non-mounted URL. | Router is mounted below `/api`; form now posts to `/api/orders/{id}/close`. |
| Resolved | No migrations; schema changes made by `create_all` are not applied to existing tables. | Added Alembic configuration and an idempotent initial migration that also upgrades the existing legacy SQLite schema with the users table. |
| Resolved with scope caveat | No payment records or transaction state existed. | Added internal payment records with amount/status/method/timestamps and order linkage, overpayment/refund invariants, and admin-only refunds. No provider integration is included. |
| Resolved | The installed `anyio 4.14.1` worker-thread portal hangs under this Python 3.10 sandbox, including a minimal FastAPI app. | API tests now use an in-process ASGI transport and all ten local tests pass. Runtime requirements pin `anyio<4`, which is compatible with the project's Python 3.10 support target. |
| Resolved | API input validation was weak and pagination unbounded. | Typed schemas validate credentials, dates, money inputs, ratings, repair requests, and public orders. Equipment/client/rental list limits are capped at 100. |
| Medium | Equipment deletion does not protect historical foreign-key references. | Deleting an item used by orders may fail or violate history expectations; use archival/soft delete and explicit policy. |
| Medium | Frontend constructs HTML strings using database fields. | Several template-string renderers insert tool/review values into `innerHTML`; stored or admin-entered markup could become script injection. Escape or use DOM text APIs. |
| Medium | In-memory rate limits are process-local and structured logging is absent. | Added endpoint-specific limits for login, registration/bootstrap, public orders, repair, and reviews; added CSRF validation for cookie-authenticated admin close actions and security headers. Multi-worker deployments need a shared limiter such as Redis. |
| Medium | PDF generation uses Helvetica and English labels. | Ukrainian text may not render correctly; add an embedded Unicode font and localized contract content. |
| Low | `requirements.txt` previously joined `jinja2` and `reportlab` on one line and omitted direct `requests`/test dependencies. | Rewritten with separate entries and explicit runtime/test packages. |
| Low | Root README was empty and `.env.example` absent. | Basic setup/API/deployment status docs and safe environment template added. |
| Resolved with scope caveat | Product images, brand logos, and `app/routers/Google Gemini_files/` assets had unclear redistribution rights. | All 79 product image URLs were replaced with a neutral local placeholder; brand logos and copied Google assets remain excluded. The project copyright holder/license is still unconfirmed. |

## Changes made during audit

- Replaced duplicated/inconsistent CRUD implementations with one set of tool, client, order, return, stats, and order-history methods.
- Added bearer-token authentication, Argon2 password hashing through `pwdlib`, `admin`/`staff` roles, protected management routes, bootstrap administrator registration, and production secret checks.
- Added interval overlap detection for dated reservations; adjacent reservations are allowed and conflicting active reservations are rejected. Added a PostgreSQL database-level GiST exclusion constraint for concurrent safety.
- Added payment records and financial invariants: paid totals cannot exceed order totals, refunds cannot exceed paid totals, and only admins can create refund records.
- Added process-local rate limiting for login, registration/bootstrap, public orders, repair, and reviews; added cookie-admin CSRF protection.
- Added internal payment records and a `NOTICE.md` license inventory. Removed the Animate.css CDN dependency because its current upstream license is Hippocratic 2.1; Bootstrap, Bootstrap Icons, and AOS remain documented as MIT dependencies.
- Added Alembic migration configuration, a legacy-flag normalization migration, and tested clean-database and legacy-database upgrade paths on temporary SQLite copies. The local database is migrated to head.
- Repaired rental create/list/return/PDF route wiring and added ID/date checks. Order totals are calculated server-side from the equipment daily rate and whole rental days.
- Added Pydantic request validation for equipment, clients, dated rentals, and public order requests. Dates whose difference is less than one whole day are rejected.
- Moved Telegram credentials to environment variables and disabled notification calls when credentials are absent. Fixed admin return form URL.
- Removed browser-to-Telegram calls and routed repair requests through the backend. Escaped tool fields in dynamic HTML and restricted image URLs to HTTP(S) or a local fallback.
- Replaced all 79 external product image URLs with `static/img/tool-placeholder.svg`, removed unconfirmed payment logos, map coordinates, social profile links, specific address/phone details, and the `RENTAL PRO` copyright statement. Removed the unverified project `LICENSE` and documented the no-license status in README/NOTICE.
- Made the SQLAlchemy URL configurable with SQLite default and corrected dependency declarations.
- Added ten isolated API tests for authentication/roles, cookie admin login/CSRF, bootstrap-admin one-time protection, rental lifecycle, conflicting active rental, adjacent future reservations, invalid dates/IDs, public order validation, server-side price calculation, payment invariants, and login/registration/public-endpoint rate limiting. All ten pass with system Python 3.10. Added a separate PostgreSQL concurrency integration test, skipped unless `TEST_DATABASE_URL` is supplied.
- Added `.env.example`, README, and the audit/status/deployment documents.

## Feature inventory

| Requested area | Existing state |
| --- | --- |
| Clients | Create/list/detail and order history API; no full update/delete UI/API. |
| Equipment catalog | Tool model and list/create/update/delete API; brand is a string, no category entity. |
| Equipment characteristics | Freeform `specs` text and description fields. |
| Rental management | Order records, date fields, daily price calculation, close/return and PDF routes. Active reservations are checked for interval overlap; `is_available` is refreshed from current active reservations. |
| Rental status | Open/closed boolean only; no overdue, cancelled, pending, or maintenance states. |
| Payments | Internal payment ledger records with `pending`, `paid`, `failed`, and `refunded` statuses. No external processor integration. |
| Search/filter/sort | Basic pagination only in API; no consistent filter/search support. UI brand filtering is client-side. |
| Dashboard | Counts, active rentals, sum of order totals; no date/time series or payment-derived revenue. |
| Accounts/roles | Bearer-token users with `admin` and `staff` roles; public registration can be disabled and admin bootstrap requires a token. |

## Final security review

- SQL injection: application queries use SQLAlchemy expressions and bound parameters. Raw SQL is limited to fixed migration statements and `SELECT 1` for health checks.
- XSS: Jinja templates use autoescaping, dynamic catalog fields are escaped before JavaScript HTML insertion, and browser image URLs are restricted to same-origin `/static/` paths with a local fallback. Remaining string-built UI should still be replaced with DOM APIs over time.
- IDOR: management routes require a valid active user and role. Staff can access the CRM's shared client/order/payment records by design; per-user tenant isolation is not implemented.
- JWT: tokens are signed with HS256, expire, include a user id/role, and are rejected for missing/inactive users. Production refuses to start without `SECRET_KEY`.
- Cookies/CSRF: admin cookies are HttpOnly/SameSite=Lax; browser order-close actions require a double-submit CSRF token. Bearer API requests do not depend on cookies.
- CORS: no permissive CORS middleware is enabled. Browser calls are same-origin. Responses set nosniff, frame, referrer, and production HSTS headers.
- Secrets: Telegram and JWT values are environment based; `.env` and local databases are ignored. The empty local `.env` was not copied into documentation.
- Bootstrap admin: registration is rate-limited; production can disable ordinary registration; the bootstrap token can create an admin only while no admin exists, with a transaction lock around the one-time check on PostgreSQL/SQLite.

## Recommended architecture

1. Keep FastAPI/Jinja for the current application and split settings, database, models, schemas, services, and routers as the code grows.
2. Continue using Alembic migrations before changing or deploying a persistent database. Avoid schema mutation at import time.
3. Extend the existing users, password hashing, short-lived tokens, and role checks with audit logging for administrative changes. Protect personally identifiable client/order data.
4. Model inventory units and reservation intervals. The current system has locking and a PostgreSQL exclusion constraint; run the external PostgreSQL concurrency test before launch.
5. Extend the internal fixed-precision payment ledger with a provider only when a real payment workflow is required.
6. Add service-level validation, consistent error responses, bounded pagination, query indexes, and audit logging for administrative changes.
7. Replace remaining string-built HTML with safe DOM rendering; retain the implemented CSRF protection for browser sessions and move rate limits to a shared store for multi-worker deployments.
8. Add deterministic API tests with an isolated database and CI that runs the same supported dependency set. Test PostgreSQL concurrency in addition to SQLite behavior.

## Publication checks still required

- Restore/use a real Git checkout and inspect `git status`, remotes, tracked files, and staged content.
- Audit ignored and untracked files, database contents, and all assets for personal data, secrets, and licensing. `.gitignore` does ignore `.env` and local DB files, but that does not establish what is already tracked remotely.
- Confirm the project's actual copyright holder and select a license before publication.
- Confirm the exact resolved dependency versions and their license notices in a clean release environment.
- Capture fresh screenshots only after confirming the interface uses non-personal demo data.

# RentalCRM4

RentalCRM4 is a FastAPI-based rental CRM for a tool and equipment catalogue. It combines a server-rendered public storefront with an authenticated administration workflow for clients, rentals, returns, internal payment records, reviews, and basic dashboard totals.

This repository is a portfolio/demo release candidate. It is intended to show the structure and implementation of a Python web application; it is not presented as a hosted production service.

## Project overview

The application uses FastAPI for HTTP handling, Jinja2 templates for the HTML interface, SQLAlchemy for persistence, and Alembic for schema migrations. SQLite is the default local database. PostgreSQL is supported through `DATABASE_URL` and provides the database-level exclusion constraint used by the booking-concurrency migration.

The current release candidate contains a neutral local tool-image placeholder rather than unverified product photography or brand assets. No project software license is granted yet; see [License status](#license-status) and [NOTICE.md](NOTICE.md).

## Key features

- Public home, catalogue, and repair-request pages.
- Equipment catalogue with brands, descriptions, specifications, prices, availability, and a local SVG placeholder image.
- Client creation, listing, details, and rental history for authenticated staff.
- Dated rental reservations with validation, conflict detection, return handling, and PDF contract generation.
- Public rental requests that create or reuse a client record.
- Internal payment records linked to orders, with amount/status/method/reference/timestamps and paid/refunded-total validation. No external payment processor is integrated.
- Reviews, basic dashboard statistics, and order history.
- JWT bearer authentication, cookie authentication for the HTML admin flow, `admin`/`staff` role checks, CSRF protection for the cookie-authenticated close action, security headers, and process-local rate limits on public write/login endpoints.
- Alembic migrations for the schema, inventory flag normalization, PostgreSQL booking exclusion, and payment records.

## Technology stack

- Python 3.10+
- FastAPI, Uvicorn, Pydantic v2
- SQLAlchemy 2 and Alembic
- SQLite by default; PostgreSQL via `psycopg`
- Jinja2 templates, HTML, CSS, and browser JavaScript
- Bootstrap, Bootstrap Icons, and AOS loaded from their documented CDNs (see [NOTICE.md](NOTICE.md))
- PyJWT and `pwdlib`/Argon2-compatible password hashing
- pytest and HTTPX for automated tests

## Architecture

The application is a single FastAPI process. There is no separate frontend build, repository service layer, or task queue. Request routers call the CRUD/domain functions in `app/crud.py` and SQLAlchemy models directly. The component relationships are documented in [ARCHITECTURE.md](ARCHITECTURE.md).

## Database and migrations

`app/database.py` reads `DATABASE_URL` and defaults to `sqlite:///./rental_base.db`. Alembic is the source of schema changes:

1. `0001_initial` creates tools, clients, orders, reviews, and users.
2. `0002_normalize_inventory_flags` normalizes and constrains inventory state flags.
3. `0003_postgres_booking_exclusion` adds PostgreSQL `btree_gist` support and an exclusion constraint preventing overlapping active reservations for the same tool. It is a no-op on SQLite.
4. `0004_payment_records` creates immutable payment ledger records linked to orders.

Run migrations before starting the application. The seed script `init_db.py` adds the example catalogue to the configured database; review `DATABASE_URL` before running it.

## Authentication and security

API authentication uses a JWT returned by `/api/auth/login` and supplied as `Authorization: Bearer <token>`. The HTML admin flow also accepts an `access_token` cookie and uses a CSRF cookie/form token for the cookie-authenticated order-close action. `admin` and `staff` roles are enforced by route dependencies; inventory writes and payment refunds are admin-only.

Passwords are hashed with `pwdlib`'s recommended password hash. The middleware adds `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and HSTS in production. Login, registration, public order, repair, and review POST endpoints have process-local rate limits. A multi-worker deployment must replace that limiter with shared storage such as Redis; this repository does not claim that capability is implemented.

Set a strong `SECRET_KEY` and disable open registration after creating the first administrator. The bootstrap token is only read from server-side environment configuration. Do not put secrets in source control.

## API overview

The complete route table, authorization requirements, and route purposes are in [API_OVERVIEW.md](API_OVERVIEW.md). FastAPI's interactive schema is available at `/docs` while the application is running.

## Installation

Requirements: Python 3.10 or newer and a local SQLite installation, or a reachable PostgreSQL database.

```bash
git clone https://github.com/daviduk111/Rental-CRM.git
cd Rental-CRM
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

The repository deliberately does not include a `.env` file or a local database. Keep both local and never commit secrets.

## Environment variables

Copy [.env.example](.env.example) to `.env` and adjust it for the local environment:

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | SQLAlchemy URL; defaults to SQLite when omitted. |
| `APP_ENV` | `development` by default; `production` requires an explicit `SECRET_KEY`. |
| `SECRET_KEY` | JWT signing secret. Use a long random value outside source control. |
| `JWT_EXPIRE_MINUTES` | JWT lifetime; defaults to 60 minutes. |
| `ALLOW_REGISTRATION` | Whether normal staff registration is enabled. |
| `ADMIN_BOOTSTRAP_TOKEN` | Optional one-time administrator bootstrap token. |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Optional server-side repair/order notifications. |

## Database setup and local run

```bash
alembic upgrade head
python init_db.py                 # optional example catalogue
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`. The public pages are `/`, `/catalog`, and `/repair`; the authenticated administration page is `/admin`.

For PostgreSQL, create a dedicated database/user, set for example:

```dotenv
DATABASE_URL=postgresql+psycopg://rental_user:change-me@localhost:5432/rentalcrm
```

Then run `alembic upgrade head` against that database. The PostgreSQL integration test requires `TEST_DATABASE_URL` and is skipped when that variable is not configured.

## Running tests

```bash
python -m pytest -q
```

The repository currently has 10 passing tests and 1 skipped PostgreSQL integration test in the verified local environment. The skipped test requires a real migrated PostgreSQL instance; it is not represented as a passing database-concurrency result.

## Project structure

```text
app/
  main.py                FastAPI app, HTML routes, middleware, router registration
  auth.py                JWT/cookie authentication and role dependencies
  crud.py                CRUD and rental/payment domain operations
  database.py            SQLAlchemy engine/session setup
  models.py              SQLAlchemy models
  schemas.py             Pydantic request/response schemas
  routers/               API routers for auth, items, clients, orders, rentals, stats, reviews, payments
  utils/pdf_gen.py       Rental contract PDF generation
alembic/                 Migration environment and revisions 0001–0004
templates/               Jinja2 public and admin pages
static/                  CSS, JavaScript, and the local SVG placeholder
tests/                   API tests and the optional PostgreSQL concurrency test
init_db.py               Optional example catalogue seed script
```

## Screenshots

### Home page

![RentalCRM4 home page](docs/screenshots/home.png)

### Equipment catalogue

![RentalCRM4 equipment catalogue](docs/screenshots/catalog.png)

### Equipment details

![RentalCRM4 equipment details modal](docs/screenshots/equipment.png)

### Administration and rental management

![RentalCRM4 administration and rental management](docs/screenshots/admin.png)

The screenshots were captured from the running application with fictional local demo data. The repository includes [`scripts/capture_screenshots.py`](scripts/capture_screenshots.py) and [`docs/SCREENSHOTS.md`](docs/SCREENSHOTS.md) as helper materials for creating the demonstration screenshots locally. The current UI has no separate rental or payment page; order and rental management are shown in the admin screenshot.

## Current project status

- Local automated suite: 10 passed, 1 skipped in the verified environment.
- Alembic revisions 0001–0004 have been validated locally; the PostgreSQL-only exclusion behavior still requires a configured PostgreSQL test database for an executed integration result.
- Portfolio screenshots and project documentation are prepared. GitHub publication has not been performed; no commit or push has been made.
- No Docker, Compose, Nginx, or production deployment configuration is included.
- The project is suitable for a local portfolio demonstration after the documented setup. Public release and production deployment remain conditional on the license decision, clean-environment verification, and PostgreSQL/shared-rate-limit deployment work.

## AI-assisted development disclosure

The project was initiated and developed by the project owner with AI-assisted support from ChatGPT and Codex for implementation, integration, debugging, documentation, and testing. AI tools are not claimed as copyright holders. The owner remains responsible for reviewing the code, third-party provenance, and publication rights.

## License status

No project `LICENSE` file is included because the copyright holder and reuse terms have not been independently confirmed. Until the owner makes and documents that decision, treat the project source as all-rights-reserved and obtain permission before reuse or redistribution. [NOTICE.md](NOTICE.md) records the third-party frontend notices currently known; it is not a project license.

# RentalCRM4 API overview

The routes below are taken from the FastAPI routers in `app/`. Paths include the `/api` prefix registered by `app/main.py`. Request and response schemas are available from the running application's `/docs` endpoint.

## Authorization notation

- **Public** — no authentication dependency.
- **Bearer** — send `Authorization: Bearer <JWT>` from `/api/auth/login`; an `access_token` cookie is also accepted by the authentication dependency.
- **Admin/staff** — authenticated user whose role is `admin` or `staff`.
- **Admin** — authenticated user whose role is `admin`.
- **CSRF** — when `/api/orders/{order_id}/close` is called with the admin cookie rather than an `Authorization` header, the request must include the matching `csrf_token` form field.

## Authentication

| Method | Endpoint | Purpose | Authorization |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | Register a staff user when registration is enabled, or bootstrap the one administrator when the configured bootstrap token is supplied. | Public; bootstrap token is server-validated when used |
| `POST` | `/api/auth/login` | Validate credentials and return a JWT access token. | Public; rate-limited |
| `GET` | `/api/auth/me` | Return the currently authenticated active user. | Bearer |

## Catalogue and clients

| Method | Endpoint | Purpose | Authorization |
| --- | --- | --- | --- |
| `GET` | `/api/items/` | List equipment with pagination (`skip`, `limit`). | Public |
| `POST` | `/api/items/` | Create an equipment record. | Admin |
| `PUT` | `/api/items/{item_id}` | Update an equipment record. | Admin |
| `DELETE` | `/api/items/{item_id}` | Delete an equipment record when it has no rental history. | Admin |
| `POST` | `/api/clients/` | Create a client, rejecting duplicate phone numbers. | Admin/staff |
| `GET` | `/api/clients/` | List clients with pagination. | Admin/staff |
| `GET` | `/api/clients/{client_id}` | Return one client. | Admin/staff |
| `GET` | `/api/clients/{client_id}/orders` | Return a client's rental history. | Admin/staff |

## Rentals and orders

| Method | Endpoint | Purpose | Authorization |
| --- | --- | --- | --- |
| `POST` | `/api/rentals/` | Create a dated rental for an existing client and tool; overlapping active reservations are rejected. | Admin/staff |
| `GET` | `/api/rentals/` | List rentals with pagination. | Admin/staff |
| `PATCH` | `/api/rentals/{order_id}/return` | Mark a rental as closed and refresh tool availability. | Admin/staff |
| `GET` | `/api/rentals/{order_id}/pdf` | Generate and stream a rental contract PDF. | Admin/staff |
| `POST` | `/api/orders/` | Public rental request; creates or reuses a client and reserves the selected tool for the requested number of days. | Public; rate-limited |
| `GET` | `/api/orders/` | List orders for administration. | Admin/staff |
| `POST` | `/api/orders/{order_id}/close` | Close/return an order and redirect to `/admin`. | Admin/staff; CSRF for cookie-authenticated calls |
| `POST` | `/api/orders/repair` | Accept a repair request only when both Telegram notification settings are configured. | Public; rate-limited |

## Payments, dashboard, and reviews

| Method | Endpoint | Purpose | Authorization |
| --- | --- | --- | --- |
| `POST` | `/api/payments/` | Add an internal payment record. Paid totals cannot exceed the order total; refund records cannot exceed paid totals, and only admins can record refunds. | Admin/staff; refunds Admin-only |
| `GET` | `/api/payments/` | List payment records with pagination. | Admin/staff |
| `GET` | `/api/payments/order/{order_id}` | List payment records for an order. | Admin/staff |
| `GET` | `/api/stats/` | Return total revenue, active rentals, client count, and tool count. | Admin/staff |
| `GET` | `/api/reviews/` | List reviews, newest first. | Public |
| `POST` | `/api/reviews/` | Create a validated review, optionally linked to a tool. | Public; rate-limited |

## Operational endpoint

| Method | Endpoint | Purpose | Authorization |
| --- | --- | --- | --- |
| `GET` | `/healthz` | Execute a simple database query and return `{ "status": "ok" }` when the application can reach its database. | Public; omitted from the OpenAPI schema |

## HTML routes

These are server-rendered page routes rather than JSON API endpoints:

| Method | Endpoint | Purpose | Authorization |
| --- | --- | --- | --- |
| `GET` | `/` | Public home page and catalogue preview. | Public |
| `GET` | `/catalog` | Public catalogue page. | Public |
| `GET` | `/repair` | Public repair-request page. | Public |
| `GET` | `/admin/login` | Administration login page. | Public |
| `POST` | `/admin/login` | HTML login form; sets access and CSRF cookies on success. | Public; rate-limited |
| `GET` | `/admin` | Authenticated administration page. | Admin/staff |

# Capturing portfolio screenshots

Run this from the project root on a Linux desktop with Python dependencies installed and Playwright's Chromium browser available:

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/capture_screenshots.py
```

The script creates a disposable SQLite database under the system temporary directory, seeds it with fictional local demo records, starts Uvicorn on an available loopback port, signs in through the HTML login form, and captures real browser pages at a 1366×768 viewport. It removes the temporary database and stops the server when finished. It clears Telegram settings for the server process and does not call Telegram.

The PNG files are written to `docs/screenshots/`:

- `home.png` — public home page.
- `catalog.png` — catalogue with a selected brand and demo tools.
- `equipment.png` — the first tool's real details modal.
- `admin.png` — authenticated order/rental management page.

The current application has no separate rental-management or payment page. The admin screenshot shows the existing order/rental UI, so the script does not create `rentals.png` or `payments.png`.

Do not include screenshots containing real customer data, passwords, tokens, or production records. The script uses a local-only demo account and does not store its credentials in the documentation.

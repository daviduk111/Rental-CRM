#!/usr/bin/env python3
"""Capture real RentalCRM4 browser screenshots using a disposable SQLite DB."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

SCREENSHOTS = ROOT / "docs" / "screenshots"
USERNAME = "portfolio_admin"
PASSWORD = "LocalDemoPassword-OnlyForScreenshots-2026"
BOOTSTRAP = "LocalBootstrap-OnlyForScreenshots-2026"


def free_local_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_until_ready(url: str, process: subprocess.Popen[bytes]) -> None:
    import urllib.error
    import urllib.request

    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"FastAPI process exited with status {process.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.25)
    raise TimeoutError(f"FastAPI did not become ready at {url}")


def seed_demo_data(database_url: str) -> int:
    # Import the app's existing models and seed catalogue only after DATABASE_URL
    # points at the temporary file. No existing developer database is opened.
    os.environ["DATABASE_URL"] = database_url
    from app import auth, models
    from app.database import Base

    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    db = session_factory()
    try:
        tools = [
            models.Tool(
                brand="Bosch", name="GBH 2-28 Professional", price_per_day=650,
                description="Rotary hammer for a local portfolio demonstration.",
                specs="Power: 880 W\nImpact energy: 3.2 J\nChuck: SDS-plus",
                image_url="/static/img/tool-placeholder.svg", is_available=True,
            ),
            models.Tool(
                brand="Makita", name="DDF484 Cordless Drill", price_per_day=500,
                description="Cordless drill/driver for a local portfolio demonstration.",
                specs="Voltage: 18 V\nMotor: Brushless\nSpeed: 2 gears",
                image_url="/static/img/tool-placeholder.svg", is_available=True,
            ),
        ]
        db.add_all(tools)
        db.flush()
        client = models.Client(full_name="Portfolio Demo Client", phone="+380000000001")
        db.add(client)
        admin = models.User(
            username=USERNAME,
            password_hash=auth.hash_password(PASSWORD),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.flush()
        start = datetime.utcnow() - timedelta(days=1)
        end = datetime.utcnow() + timedelta(days=4)
        rental = models.Order(
            tool_id=tools[0].id,
            client_id=client.id,
            days=5,
            rental_start=start,
            rental_end=end,
            total_cost=3250,
            is_closed=False,
        )
        db.add(rental)
        db.flush()
        db.add(models.Payment(
            order_id=rental.id,
            amount=1000,
            status="paid",
            method="cash",
            reference="LOCAL-DEMO-001",
            paid_at=datetime.utcnow(),
        ))
        db.commit()
        return tools[0].id
    finally:
        db.close()
        engine.dispose()


def main() -> int:
    if os.environ.get("DATABASE_URL"):
        print("Refusing to run with DATABASE_URL already set; the script owns its temporary DB.", file=sys.stderr)
        return 2

    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rentalcrm-screenshots-") as temp_dir:
        database_path = Path(temp_dir) / "demo.sqlite3"
        database_url = f"sqlite:///{database_path}"
        port = free_local_port()
        base_url = f"http://127.0.0.1:{port}"

        env = os.environ.copy()
        env.update({
            "DATABASE_URL": database_url,
            "APP_ENV": "development",
            "SECRET_KEY": "local-screenshot-only-secret-7f4d9c3b",
            "ADMIN_BOOTSTRAP_TOKEN": BOOTSTRAP,
            "ALLOW_REGISTRATION": "true",
        })
        env.pop("TELEGRAM_BOT_TOKEN", None)
        env.pop("TELEGRAM_CHAT_ID", None)
        env.pop("TEST_DATABASE_URL", None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"

        seed_demo_data(database_url)
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=ROOT,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        try:
            wait_until_ready(f"{base_url}/healthz", process)
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                context = browser.new_context(viewport={"width": 1366, "height": 768}, device_scale_factor=1)
                page = context.new_page()
                page.goto(base_url, wait_until="networkidle")
                page.screenshot(path=str(SCREENSHOTS / "home.png"), full_page=True)

                page.goto(f"{base_url}/catalog", wait_until="networkidle")
                page.locator(".brand-item").first.click()
                page.locator("#modelsContainer .tool-card").first.wait_for()
                page.screenshot(path=str(SCREENSHOTS / "catalog.png"), full_page=True)
                page.locator("#modelsContainer .btn-details").first.click()
                page.locator("#detailsModal.show").wait_for()
                page.screenshot(path=str(SCREENSHOTS / "equipment.png"), full_page=True)

                # Sign in through the actual HTML form. Credentials are never rendered
                # in the page after submission and are not included in saved images.
                page.goto(f"{base_url}/admin/login", wait_until="networkidle")
                page.locator("#username").fill(USERNAME)
                page.locator("#password").fill(PASSWORD)
                page.locator("form button[type=submit]").click()
                page.wait_for_url(f"{base_url}/admin")
                page.screenshot(path=str(SCREENSHOTS / "admin.png"), full_page=True)
                # There is no separate rentals page; /admin is the order/rental UI.
                browser.close()
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

    print(f"Screenshots saved under {SCREENSHOTS}")
    print("Captured: home.png, catalog.png, equipment.png, admin.png")
    print("No separate rental or payment page exists in the current UI.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

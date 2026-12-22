import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import crud, models


TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is not configured"),
]


@pytest.fixture(scope="module")
def postgres_session_factory():
    engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    yield factory
    engine.dispose()


def test_parallel_conflict_and_adjacent_postgres_reservations(postgres_session_factory):
    db = postgres_session_factory()
    suffix = uuid4().hex[:12]
    tool = models.Tool(name=f"Concurrency tool {suffix}", brand="QA", price_per_day=100, is_available=True)
    client = models.Client(full_name=f"Concurrency client {suffix}", phone=f"+380{suffix[:9]}")
    db.add_all([tool, client])
    db.commit()
    tool_id, client_id = tool.id, client.id
    db.close()

    start = datetime.utcnow() + timedelta(days=30)
    end = start + timedelta(days=2)
    barrier = Barrier(2)

    def reserve_conflict():
        session = postgres_session_factory()
        try:
            barrier.wait(timeout=10)
            order = crud.reserve_order(
                session,
                tool_id=tool_id,
                client_id=client_id,
                rental_start=start,
                rental_end=end,
            )
            return "success", order.id
        except Exception as exc:
            session.rollback()
            return "conflict", str(exc)
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: reserve_conflict(), range(2)))
    assert [result[0] for result in results].count("success") == 1
    assert [result[0] for result in results].count("conflict") == 1

    session = postgres_session_factory()
    try:
        adjacent = crud.reserve_order(
            session,
            tool_id=tool_id,
            client_id=client_id,
            rental_start=end,
            rental_end=end + timedelta(days=1),
        )
        assert adjacent.days == 1
    finally:
        session.close()

    cleanup = postgres_session_factory()
    try:
        cleanup.query(models.Order).filter(models.Order.tool_id == tool_id).delete(synchronize_session=False)
        cleanup.delete(cleanup.get(models.Client, client_id))
        cleanup.delete(cleanup.get(models.Tool, tool_id))
        cleanup.commit()
    finally:
        cleanup.close()

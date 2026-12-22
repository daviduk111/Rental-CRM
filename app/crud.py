import math
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import models, schemas


def _data(model):
    return model.model_dump() if hasattr(model, "model_dump") else model.dict()


def get_tools(db: Session, skip: int = 0, limit: int = 100):
    tools = db.query(models.Tool).offset(skip).limit(limit).all()
    refresh_tools_availability(db, tools)
    return tools


def refresh_tools_availability(db: Session, tools):
    now = datetime.utcnow()
    active_ids = {
        row[0]
        for row in db.query(models.Order.tool_id)
        .filter(
            models.Order.is_closed.is_(False),
            models.Order.rental_start <= now,
            models.Order.rental_end > now,
        )
        .all()
    }
    for tool in tools:
        tool.is_available = tool.id not in active_ids


def create_tool(db: Session, tool: schemas.ToolCreate):
    db_tool = models.Tool(**_data(tool))
    db.add(db_tool)
    db.commit()
    db.refresh(db_tool)
    return db_tool


def get_clients(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Client).offset(skip).limit(limit).all()


def create_client(db: Session, client: schemas.ClientCreate):
    db_client = models.Client(**_data(client))
    db.add(db_client)
    db.commit()
    db.refresh(db_client)
    return db_client


def get_orders(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Order).order_by(models.Order.id.desc()).offset(skip).limit(limit).all()


def create_order(db: Session, order: schemas.OrderCreate):
    return reserve_order(
        db,
        tool_id=order.tool_id,
        client_id=order.client_id,
        rental_start=order.rental_start,
        rental_end=order.rental_end,
    )


def reserve_order(db: Session, *, tool_id: int, client_id: int, rental_start: datetime, rental_end: datetime):
    if rental_end <= rental_start:
        raise ValueError("Дата завершення має бути пізніше дати початку")
    tool = db.query(models.Tool).filter(models.Tool.id == tool_id).with_for_update().first()
    if tool is None:
        raise ValueError("Інструмент не знайдено")
    conflict = (
        db.query(models.Order.id)
        .filter(
            models.Order.tool_id == tool_id,
            models.Order.is_closed.is_(False),
            models.Order.rental_start < rental_end,
            models.Order.rental_end > rental_start,
        )
        .first()
    )
    if conflict is not None:
        raise ValueError("Інструмент уже заброньовано на цей період")
    client = db.query(models.Client).filter(models.Client.id == client_id).first()
    if client is None:
        raise ValueError("Клієнта не знайдено")
    duration = max(1, math.ceil((rental_end - rental_start).total_seconds() / 86400))
    db_order = models.Order(
        tool_id=tool.id,
        client_id=client.id,
        days=duration,
        rental_start=rental_start,
        rental_end=rental_end,
        total_cost=duration * tool.price_per_day,
        is_closed=False,
    )
    db.add(db_order)
    _refresh_tool_availability(db, tool)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ValueError("Інструмент уже заброньовано на цей період") from exc
    db.refresh(db_order)
    return db_order


def return_tool(db: Session, order_id: int):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if order is None:
        return None
    if not order.is_closed:
        order.is_closed = True
        tool = db.query(models.Tool).filter(models.Tool.id == order.tool_id).first()
        if tool is not None:
            _refresh_tool_availability(db, tool)
        db.commit()
        db.refresh(order)
    return order


def create_payment(db: Session, payment: schemas.PaymentCreate):
    order = db.query(models.Order).filter(models.Order.id == payment.order_id).with_for_update().first()
    if order is None:
        raise ValueError("Замовлення не знайдено")
    records = db.query(models.Payment).filter(models.Payment.order_id == order.id).with_for_update().all()
    paid_total = sum((Decimal(str(item.amount)) for item in records if item.status == "paid"), Decimal("0.00"))
    refunded_total = sum((Decimal(str(item.amount)) for item in records if item.status == "refunded"), Decimal("0.00"))
    amount = payment.amount.quantize(Decimal("0.01"))
    if payment.status == "paid":
        order_total = Decimal(str(order.total_cost)).quantize(Decimal("0.01"))
        if paid_total - refunded_total + amount > order_total:
            raise ValueError("Сума платежів перевищує вартість замовлення")
    elif payment.status == "refunded" and refunded_total + amount > paid_total:
        raise ValueError("Повернення перевищує суму сплачених платежів")
    paid_at = payment.paid_at
    if payment.status == "paid" and paid_at is None:
        paid_at = datetime.now(timezone.utc).replace(tzinfo=None)
    record = models.Payment(
        order_id=order.id,
        amount=amount,
        status=payment.status,
        method=payment.method.strip().lower(),
        reference=payment.reference.strip() if payment.reference else None,
        paid_at=paid_at,
    )
    db.add(record)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ValueError("Платіж не вдалося зберегти") from exc
    db.refresh(record)
    return record


def get_payments(db: Session, skip: int = 0, limit: int = 100):
    return (
        db.query(models.Payment)
        .order_by(models.Payment.id.desc())
        .offset(skip)
        .limit(min(max(limit, 1), 100))
        .all()
    )


def _refresh_tool_availability(db: Session, tool: models.Tool):
    now = datetime.utcnow()
    active = (
        db.query(models.Order.id)
        .filter(
            models.Order.tool_id == tool.id,
            models.Order.is_closed.is_(False),
            models.Order.rental_start <= now,
            models.Order.rental_end > now,
        )
        .first()
    )
    tool.is_available = active is None


def get_stats(db: Session):
    return {
        "total_revenue": db.query(func.sum(models.Order.total_cost)).scalar() or 0,
        "active_rentals": db.query(models.Order).filter(models.Order.is_closed.is_(False)).count(),
        "total_clients": db.query(models.Client).count(),
        "total_tools": db.query(models.Tool).count(),
    }


def get_most_popular_tool(db: Session):
    return (
        db.query(models.Tool.name, func.count(models.Order.id).label("count"))
        .join(models.Order)
        .group_by(models.Tool.id)
        .order_by(func.count(models.Order.id).desc())
        .first()
    )

import os
import secrets
from datetime import datetime, timedelta
from html import escape

import requests
from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from .. import auth, crud, database, models, schemas

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

router = APIRouter(prefix="/orders", tags=["Orders"])


def send_telegram_msg(text: str):
    if not (TELEGRAM_TOKEN and TELEGRAM_CHAT_ID):
        return
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(
            url,
            json={"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML"},
            timeout=5,
        ).raise_for_status()
    except requests.RequestException as exc:
        print(f"Помилка відправки Telegram: {exc}")


@router.post("/", response_model=None)
async def create_order(
    order_data: schemas.PublicOrderCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(database.get_db),
):
    full_name = order_data.full_name.strip()
    phone = order_data.phone.strip()
    start_date = datetime.now()
    end_date = start_date + timedelta(days=order_data.days)

    tool = db.query(models.Tool).filter(models.Tool.id == order_data.tool_id).first()
    if tool is None:
        raise HTTPException(status_code=404, detail="Інструмент не знайдено")
    client = db.query(models.Client).filter(models.Client.phone == phone).first()
    if client is None:
        client = models.Client(full_name=full_name, phone=phone)
        db.add(client)
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            client = db.query(models.Client).filter(models.Client.phone == phone).first()
            if client is None:
                raise HTTPException(status_code=409, detail="Не вдалося створити клієнта") from None
    try:
        new_order = crud.reserve_order(
            db,
            tool_id=tool.id,
            client_id=client.id,
            rental_start=start_date,
            rental_end=end_date,
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        tg_text = (
            f"<b>🔔 НОВЕ ЗАМОВЛЕННЯ №{new_order.id}</b>\n"
            f"👤 <b>Клієнт:</b> {escape(full_name)}\n"
            f"📞 <b>Телефон:</b> <code>{escape(phone)}</code>\n"
            f"🛠 <b>Інструмент:</b> {escape(tool.brand or '')} {escape(tool.name or '')}\n"
            f"⏳ <b>Термін:</b> {new_order.days} дн.\n"
            f"💰 <b>До сплати:</b> {new_order.total_cost} ₴"
        )
        background_tasks.add_task(send_telegram_msg, tg_text)
    return {
        "status": "success",
        "message": f"Замовлення №{new_order.id} успішно створено",
        "order_id": new_order.id,
        "total_cost": new_order.total_cost,
    }


@router.post("/repair")
async def create_repair_request(request: schemas.RepairRequest, background_tasks: BackgroundTasks):
    if not (TELEGRAM_TOKEN and TELEGRAM_CHAT_ID):
        raise HTTPException(status_code=503, detail="Заявки на ремонт тимчасово недоступні")
    message = (
        "<b>Заявка на ремонт інструмента</b>\n"
        f"<b>Клієнт:</b> {escape(request.full_name.strip())}\n"
        f"<b>Телефон:</b> <code>{escape(request.phone.strip())}</code>\n"
        f"<b>Опис:</b> {escape(request.issue.strip())}"
    )
    background_tasks.add_task(send_telegram_msg, message)
    return {"status": "accepted", "message": "Заявку прийнято"}


@router.post("/{order_id}/close", response_model=None)
async def close_order(
    order_id: int,
    request: Request,
    csrf_token: str | None = Form(default=None),
    db: Session = Depends(database.get_db),
    _user=Depends(auth.require_roles("admin", "staff")),
):
    if request.cookies.get("access_token") and not request.headers.get("Authorization"):
        expected = request.cookies.get("csrf_token")
        if not expected or not csrf_token or not secrets.compare_digest(expected, csrf_token):
            raise HTTPException(status_code=403, detail="Недійсний CSRF-токен")
    order = crud.return_tool(db, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Замовлення не знайдено")
    return RedirectResponse(url="/admin", status_code=303)


@router.get("/", response_model=list[schemas.Order])
async def read_orders(
    db: Session = Depends(database.get_db),
    _user=Depends(auth.require_roles("admin", "staff")),
):
    return crud.get_orders(db)

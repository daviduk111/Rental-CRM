from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import auth, crud, database, models, schemas

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/", response_model=schemas.PaymentPublic, status_code=201)
async def create_payment(
    payment: schemas.PaymentCreate,
    db: Session = Depends(database.get_db),
    user: models.User = Depends(auth.require_roles("admin", "staff")),
):
    if payment.status == "refunded" and user.role != "admin":
        raise HTTPException(status_code=403, detail="Повернення платежу доступне лише адміністратору")
    try:
        return crud.create_payment(db, payment)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/", response_model=list[schemas.PaymentPublic])
async def read_payments(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(database.get_db),
    _user: models.User = Depends(auth.require_roles("admin", "staff")),
):
    return crud.get_payments(db, skip=skip, limit=limit)


@router.get("/order/{order_id}", response_model=list[schemas.PaymentPublic])
async def read_order_payments(
    order_id: int,
    db: Session = Depends(database.get_db),
    _user: models.User = Depends(auth.require_roles("admin", "staff")),
):
    if db.query(models.Order.id).filter(models.Order.id == order_id).first() is None:
        raise HTTPException(status_code=404, detail="Замовлення не знайдено")
    return db.query(models.Payment).filter(models.Payment.order_id == order_id).order_by(models.Payment.id.desc()).all()

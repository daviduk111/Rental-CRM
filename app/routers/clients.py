from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List
from .. import auth, crud, schemas, database, models

router = APIRouter(prefix="/clients", tags=["Clients"])

# --- СТВОРЕННЯ КЛІЄНТА ---
@router.post("/", response_model=schemas.Client)
async def create_client(client: schemas.ClientCreate, db: Session = Depends(database.get_db), _user=Depends(auth.require_roles("admin", "staff"))):
    # Перевіряємо, чи клієнт з таким номером телефону вже існує
    db_client = db.query(models.Client).filter(models.Client.phone == client.phone).first()
    if db_client:
        raise HTTPException(status_code=400, detail="Клієнт з таким номером телефону вже зареєстрований")
    try:
        return crud.create_client(db=db, client=client)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Клієнт з таким номером телефону вже зареєстрований") from None

# --- СПИСОК УСІХ КЛІЄНТІВ ---
@router.get("/", response_model=List[schemas.Client])
async def read_clients(skip: int = 0, limit: int = 100, db: Session = Depends(database.get_db), _user=Depends(auth.require_roles("admin", "staff"))):
    limit = min(max(limit, 1), 100)
    clients = crud.get_clients(db, skip=skip, limit=limit)
    return clients

# --- ПОШУК КОНКРЕТНОГО КЛІЄНТА ЗА ID ---
@router.get("/{client_id}", response_model=schemas.Client)
async def read_client(client_id: int, db: Session = Depends(database.get_db), _user=Depends(auth.require_roles("admin", "staff"))):
    db_client = db.query(models.Client).filter(models.Client.id == client_id).first()
    if db_client is None:
        raise HTTPException(status_code=404, detail="Клієнта не знайдено")
    return db_client

# --- ІСТОРІЯ ЗАМОВЛЕНЬ КЛІЄНТА ---
@router.get("/{client_id}/orders", response_model=List[schemas.Order])
async def read_client_orders(client_id: int, db: Session = Depends(database.get_db), _user=Depends(auth.require_roles("admin", "staff"))):
    orders = db.query(models.Order).filter(models.Order.client_id == client_id).all()
    if not orders:
        return []
    return orders

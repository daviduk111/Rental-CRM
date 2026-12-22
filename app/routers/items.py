from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
# Імпортуємо моделі, щоб працювати з базою даних напряму в delete
from .. import auth, crud, schemas, database, models

router = APIRouter(prefix="/items", tags=["Items"])

# Створення інструменту
@router.post("/", response_model=schemas.Tool)
async def create_item(item: schemas.ToolCreate, db: Session = Depends(database.get_db), _user=Depends(auth.require_roles("admin"))):
    return crud.create_tool(db=db, tool=item)

# Отримання списку інструментів
@router.get("/", response_model=list[schemas.Tool])
async def read_items(skip: int = 0, limit: int = 100, db: Session = Depends(database.get_db)):
    limit = min(max(limit, 1), 100)
    items = crud.get_tools(db, skip=skip, limit=limit)
    return items

# Видалення інструменту
@router.delete("/{item_id}")
async def delete_item(item_id: int, db: Session = Depends(database.get_db), _user=Depends(auth.require_roles("admin"))):
    # 1. Використовуємо database.get_db (а не просто get_db)
    # 2. Використовуємо models.Tool (імпортовано вище)
    item = db.query(models.Tool).filter(models.Tool.id == item_id).first()

    if item:
        if db.query(models.Order.id).filter(models.Order.tool_id == item_id).first():
            raise HTTPException(status_code=409, detail="Інструмент має історію оренд і не може бути видалений")
        db.delete(item)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=409, detail="Інструмент не може бути видалений") from None
        return {"message": "Видалено успішно"}

    raise HTTPException(status_code=404, detail="Інструмент не знайдено")

@router.put("/{item_id}", response_model=schemas.Tool)
async def update_item(item_id: int, item_update: schemas.ToolCreate, db: Session = Depends(database.get_db), _user=Depends(auth.require_roles("admin"))):
    db_item = db.query(models.Tool).filter(models.Tool.id == item_id).first()

    if not db_item:
        raise HTTPException(status_code=404, detail="Інструмент не знайдено")

    # Тепер ці атрибути існують у схемі ToolCreate
    db_item.name = item_update.name
    db_item.brand = item_update.brand
    db_item.price_per_day = item_update.price_per_day
    db_item.description = item_update.description
    db_item.specs = item_update.specs
    db_item.image_url = item_update.image_url
    db_item.is_available = item_update.is_available

    db.commit()
    db.refresh(db_item)
    return db_item

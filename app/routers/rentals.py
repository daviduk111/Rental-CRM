from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from .. import auth, crud, database, models, schemas
from ..utils import pdf_gen

router = APIRouter(prefix="/rentals", tags=["Rentals"])


@router.post("/", response_model=schemas.Order)
async def create_rental(order: schemas.OrderCreate, db: Session = Depends(database.get_db), _user=Depends(auth.require_roles("admin", "staff"))):
    try:
        return crud.create_order(db=db, order=order)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/", response_model=list[schemas.Order])
async def read_rentals(skip: int = 0, limit: int = 100, db: Session = Depends(database.get_db), _user=Depends(auth.require_roles("admin", "staff"))):
    return crud.get_orders(db, skip=skip, limit=min(max(limit, 1), 100))


@router.patch("/{order_id}/return", response_model=schemas.Order)
async def return_tool(order_id: int, db: Session = Depends(database.get_db), _user=Depends(auth.require_roles("admin", "staff"))):
    order = crud.return_tool(db, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Замовлення не знайдено")
    return order


@router.get("/{order_id}/pdf")
async def get_rental_contract(order_id: int, db: Session = Depends(database.get_db), _user=Depends(auth.require_roles("admin", "staff"))):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if order is None:
        raise HTTPException(status_code=404, detail="Замовлення не знайдено")
    pdf_file = pdf_gen.generate_rental_pdf(order, order.client, order.tool)
    return StreamingResponse(
        pdf_file,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=contract_{order_id}.pdf"},
    )

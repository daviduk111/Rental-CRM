from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app import models, database
from pydantic import BaseModel, Field

router = APIRouter(prefix="/reviews", tags=["reviews"])

# Схема для вхідних даних відгуку
class ReviewCreate(BaseModel):
    user_name: str = Field(min_length=2, max_length=100)
    comment: str = Field(min_length=3, max_length=2000)
    rating: int = Field(ge=1, le=5)
    tool_id: int | None = Field(default=None, gt=0)

@router.get("/")
async def get_reviews(db: Session = Depends(database.get_db)):
    # Повертаємо всі відгуки, нові спочатку
    return db.query(models.Review).order_by(models.Review.id.desc()).all()

@router.post("/")
async def create_review(review: ReviewCreate, db: Session = Depends(database.get_db)):
    if review.tool_id is not None and db.query(models.Tool.id).filter(models.Tool.id == review.tool_id).first() is None:
        raise HTTPException(status_code=404, detail="Інструмент не знайдено")
    db_review = models.Review(
        user_name=review.user_name,
        comment=review.comment,
        rating=review.rating,
        tool_id=review.tool_id
    )
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    return db_review

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from .. import auth, crud, database

router = APIRouter(prefix="/stats", tags=["Dashboard"])

@router.get("/")
async def read_stats(db: Session = Depends(database.get_db), _user=Depends(auth.require_roles("admin", "staff"))):
    return crud.get_stats(db)

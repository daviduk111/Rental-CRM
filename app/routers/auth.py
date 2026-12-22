from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from .. import auth, database, models, schemas, settings

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=schemas.UserPublic, status_code=status.HTTP_201_CREATED)
async def register(user_data: schemas.UserRegister, db: Session = Depends(database.get_db)):
    is_bootstrap = bool(settings.ADMIN_BOOTSTRAP_TOKEN and user_data.bootstrap_token == settings.ADMIN_BOOTSTRAP_TOKEN)
    if not settings.ALLOW_REGISTRATION and not is_bootstrap:
        raise HTTPException(status_code=403, detail="Реєстрація вимкнена")
    if is_bootstrap:
        # Serialize the one-time bootstrap check across concurrent workers.
        # PostgreSQL uses a transaction advisory lock; SQLite takes a write lock.
        dialect = db.get_bind().dialect.name
        if dialect == "postgresql":
            db.execute(text("SELECT pg_advisory_xact_lock(hashtext('rentalcrm:admin-bootstrap'))"))
        elif dialect == "sqlite":
            db.execute(text("BEGIN IMMEDIATE"))
        if db.query(models.User.id).filter(models.User.role == "admin").first() is not None:
            raise HTTPException(status_code=409, detail="Адміністратор уже створений")
    username = user_data.username.strip().lower()
    if db.query(models.User).filter(models.User.username == username).first():
        raise HTTPException(status_code=409, detail="Користувач уже існує")
    role = "admin" if is_bootstrap else "staff"
    user = models.User(username=username, password_hash=auth.hash_password(user_data.password), role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=schemas.Token)
async def login(credentials: schemas.LoginRequest, db: Session = Depends(database.get_db)):
    username = credentials.username.strip().lower()
    user = auth.authenticate_user(db, username, credentials.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неправильне ім’я користувача або пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return schemas.Token(access_token=auth.create_access_token(user))


@router.get("/me", response_model=schemas.UserPublic)
async def me(user: models.User = Depends(auth.get_current_user)):
    return user

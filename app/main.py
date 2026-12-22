import secrets

from fastapi import FastAPI, Request, Depends, Response, Form, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy import text
from sqlalchemy.orm import Session

# База даних
from app import auth, crud, models, settings
from app.rate_limit import limit_for_request, limiter
from app.database import get_db

# Роутери API
from app.routers import auth as auth_router, items, clients, orders, rentals, stats, reviews, payments

# ------------------------------------------------
# Створення FastAPI
# ------------------------------------------------

app = FastAPI(title="Rental CRM")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    rule = limit_for_request(request.url.path, request.method)
    if rule:
        bucket, limit, window = rule
        client_host = request.client.host if request.client else "unknown"
        allowed, retry_after = limiter.allow(f"{bucket}:{client_host}", limit, window)
        if not allowed:
            headers = {
                "Retry-After": str(retry_after),
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "strict-origin-when-cross-origin",
            }
            if settings.APP_ENV == "production":
                headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            return JSONResponse(
                status_code=429,
                content={"detail": "Забагато запитів. Спробуйте пізніше."},
                headers=headers,
            )
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if settings.APP_ENV == "production":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError):
    return JSONResponse(status_code=409, content={"detail": "Конфлікт даних"})

# ------------------------------------------------
# Статика та шаблони
# ------------------------------------------------

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/healthz", include_in_schema=False)
async def healthz(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}

# ------------------------------------------------
# ГОЛОВНА СТОРІНКА
# ------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def render_main_page(
    request: Request,
    db: Session = Depends(get_db)
):

    db_tools = db.query(models.Tool).all()
    crud.refresh_tools_availability(db, db_tools)

    tools_list = []

    for t in db_tools:

        tools_list.append({
            "id": t.id,
            "name": t.name,
            "brand": t.brand,
            "price_per_day": t.price_per_day,

            # ОПИС
            "description": (
                t.description
                if t.description
                else "Технічні характеристики уточнюйте"
            ),

            # ХАРАКТЕРИСТИКИ
            "specs": (
                t.specs
                if t.specs
                else ""
            ),

            # ФОТО
            "image_url": (
                t.image_url
                if t.image_url
                else "/static/img/tool-placeholder.svg"
            ),

            "is_available": t.is_available
        })

    fixed_brands = [
        "Bosch",
        "DeWalt",
        "Milwaukee",
        "Dnipro-M",
        "Makita"
    ]

    brands_in_data = [
        t["brand"]
        for t in tools_list
        if t.get("brand")
    ]

    all_brands = sorted(
        list(set(fixed_brands + brands_in_data))
    )

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "request": request,
            "tools": tools_list,
            "brands": all_brands
        }
    )

# ------------------------------------------------
# КАТАЛОГ
# ------------------------------------------------

@app.get("/catalog", response_class=HTMLResponse)
async def catalog_page(
    request: Request,
    db: Session = Depends(get_db)
):

    db_tools = db.query(models.Tool).all()
    crud.refresh_tools_availability(db, db_tools)

    brand_logos = {
        "Bosch": "bosch.png",
        "DeWalt": "dewalt.png",
        "Milwaukee": "milwaukee.png",
        "Dnipro-M": "dnipro-m.png",
        "Makita": "makita.png",
        "Intertool": "intertool.png",
        "Procraft": "procraft.png",
        "STIHL": "stihl.png"
    }

    tools_list = []

    for t in db_tools:

        tools_list.append({
            "id": t.id,
            "name": t.name,
            "brand": t.brand,
            "price_per_day": t.price_per_day,

            # ОПИС
            "description": (
                t.description
                if t.description
                else "Технічні характеристики уточнюйте"
            ),

            # ХАРАКТЕРИСТИКИ
            "specs": (
                t.specs
                if t.specs
                else ""
            ),

            # ФОТО
            "image_url": (
                t.image_url
                if t.image_url
                else "/static/img/tool-placeholder.svg"
            ),

            "is_available": t.is_available
        })

    fixed_brands = list(brand_logos.keys())

    brands_in_data = [
        t["brand"]
        for t in tools_list
        if t.get("brand")
    ]

    all_brands = sorted(
        list(set(fixed_brands + brands_in_data))
    )

    return templates.TemplateResponse(
        request,
        "catalog.html",
        {
            "request": request,
            "tools": tools_list,
            "brands": all_brands,
            "brand_logos": brand_logos
        }
    )

# ------------------------------------------------
# СТОРІНКА РЕМОНТУ
# ------------------------------------------------

@app.get("/repair", response_class=HTMLResponse)
async def repair_page(request: Request):

    return templates.TemplateResponse(
        request,
        "repair.html",
        {
            "request": request
        }
    )

# ------------------------------------------------
# АДМІНКА
# ------------------------------------------------

@app.get("/admin", response_class=HTMLResponse)
async def admin_page(
    request: Request,
    db: Session = Depends(get_db),
    _user=Depends(auth.require_roles("admin", "staff")),
):

    orders_list = db.query(models.Order)\
        .order_by(models.Order.id.desc())\
        .all()

    csrf_token = request.cookies.get("csrf_token") or secrets.token_urlsafe(32)
    response = templates.TemplateResponse(
        request,
        "admin.html",
        {
            "request": request,
            "orders": orders_list,
            "csrf_token": csrf_token,
        }
    )
    if not request.cookies.get("csrf_token"):
        response.set_cookie(
            "csrf_token",
            csrf_token,
            httponly=False,
            secure=settings.APP_ENV == "production",
            samesite="lax",
            max_age=settings.JWT_EXPIRE_MINUTES * 60,
        )
    return response


@app.get("/admin/login", response_class=HTMLResponse)
async def admin_login_page(request: Request):
    return templates.TemplateResponse(request, "admin_login.html", {"error": None})


@app.post("/admin/login", response_class=HTMLResponse)
async def admin_login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = auth.authenticate_user(db, username, password)
    if user is None or user.role not in {"admin", "staff"}:
        return templates.TemplateResponse(
            request,
            "admin_login.html",
            {"error": "Неправильні облікові дані"},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    response = RedirectResponse(url="/admin", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        "access_token",
        auth.create_access_token(user),
        httponly=True,
        secure=settings.APP_ENV == "production",
        samesite="lax",
        max_age=settings.JWT_EXPIRE_MINUTES * 60,
    )
    return response

# ------------------------------------------------
# favicon
# ------------------------------------------------

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(status_code=204)

# ------------------------------------------------
# API ROUTERS
# ------------------------------------------------

app.include_router(reviews.router, prefix="/api")
app.include_router(auth_router.router, prefix="/api")
app.include_router(items.router, prefix="/api")
app.include_router(clients.router, prefix="/api")
app.include_router(rentals.router, prefix="/api")
app.include_router(stats.router, prefix="/api")
app.include_router(orders.router, prefix="/api")
app.include_router(payments.router, prefix="/api")

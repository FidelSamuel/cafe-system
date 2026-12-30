import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_cors_origins
from app.db import get_connection
from app.ingredients import router as ingredients_router
from app.production import router as production_router
from app.stock import router as stock_router
from app.menu_items import router as menu_items_router
from app.orders import router as orders_router
from app.tables import router as tables_router
from app.waiter_calls import router as waiter_calls_router
from app.allergens import router as allergens_router
from app.public_menu import router as public_menu_router
from app.auth import router as auth_router
from app.users import router as users_router
from app.device import router as device_router
from app.events import router as events_router
from app.expenses import router as expenses_router
from app.finance import router as finance_router
from app.categories import router as categories_router
from app.availability import router as availability_router
from app.photos import router as photos_router
from app.report import router as report_router
from app.stock_history import router as stock_history_router
from app.translation import router as translation_router


app = FastAPI(title="Cafe System API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Device-Token"],
    expose_headers=["Retry-After"],
)
app.include_router(ingredients_router)
app.include_router(stock_router)
app.include_router(production_router)
app.include_router(menu_items_router)
app.include_router(orders_router)
app.include_router(tables_router)
app.include_router(waiter_calls_router)
app.include_router(allergens_router)
app.include_router(public_menu_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(device_router)
app.include_router(events_router)
app.include_router(expenses_router)
app.include_router(finance_router)
app.include_router(categories_router)
app.include_router(availability_router)
app.include_router(photos_router)
app.include_router(stock_history_router)
app.include_router(report_router)
app.include_router(translation_router)

@app.get("/")
def raiz():
    return {
        "nome": "Cafe System API",
        "documentacao": "/docs",
        "saude": "/health",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/db")
def health_db():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Banco de dados indisponível")
    return {"database": "ok"}
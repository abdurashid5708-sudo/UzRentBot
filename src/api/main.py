from fastapi import FastAPI
from src.api.routers import apartments, cities, search
from src.core.database import init_db

app = FastAPI(
    title="UzRentBot API",
    description="Telegram Rental Marketplace REST API",
    version="1.0.0",
)


@app.on_event("startup")
async def startup():
    await init_db()


app.include_router(apartments.router, prefix="/api/v1/apartments", tags=["Apartments"])
app.include_router(cities.router, prefix="/api/v1", tags=["Cities"])
app.include_router(search.router, prefix="/api/v1/search", tags=["Search"])


@app.get("/api/v1/health")
async def health():
    return {"status": "ok"}

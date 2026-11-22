from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers.auth import router as auth_router
from app.routers.entries import router as entries_router
from app.routers.films import router as films_router
from app.routers.library import router as library_router
from app.routers.social import router as social_router
from app.routers.users import router as users_router
from app.routers.year_card import router as year_card_router

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(films_router)
app.include_router(entries_router)
app.include_router(library_router)
app.include_router(users_router)
app.include_router(social_router)
app.include_router(year_card_router)

@app.get("/health", tags=["system"])
async def health() -> dict:
    """Сервер жив."""
    return {"status": "ok", "app": settings.APP_NAME}
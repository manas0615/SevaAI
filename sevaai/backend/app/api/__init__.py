from app.api.ask import router as ask_router
from app.api.auth import router as auth_router
from app.api.documents import router as documents_router
from app.api.health import router as health_router

__all__ = ["ask_router", "auth_router", "documents_router", "health_router"]

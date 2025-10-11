from .auth import router as auth_router
from .ai import router as ai_router

routers = [auth_router, ai_router]
